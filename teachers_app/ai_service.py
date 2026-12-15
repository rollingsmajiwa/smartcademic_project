import io
import json
import logging
import os
import re
import time
from functools import lru_cache
from typing import Any, Dict, List, Optional

from google import genai
from google.genai import types
from pptx import Presentation
from pydantic import BaseModel, Field
from pypdf import PdfReader

logger = logging.getLogger(__name__)

DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
FALLBACK_MODELS = [
    m.strip()
    for m in os.environ.get("GEMINI_FALLBACK_MODELS", "gemini-2.5-flash").split(",")
    if m.strip()
]
MAX_RETRIES = int(os.environ.get("GEMINI_MAX_RETRIES", "2"))
TIMEOUT_SECONDS = int(os.environ.get("GEMINI_TIMEOUT_SECONDS", "60"))

MAX_READ_BYTES = 25 * 1024 * 1024
MAX_INLINE_BYTES = 15 * 1024 * 1024

MIME_BY_EXT = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


class AIServiceError(Exception):
    """Raised for AI service errors with an HTTP-like status_code for view responses."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


class LessonPlanDraftPayload(BaseModel):
    learning_objectives: str = Field(
        default="",
        description="Numbered specific learning outcomes (1., 2., ...) starting with verbs.",
    )
    key_inquiry_question: str = Field(
        default="",
        description="Focused CBC key inquiry question guiding the lesson.",
    )
    learning_resources: str = Field(
        default="",
        description="Bulleted learning resources using '• ' per item.",
    )
    introduction: str = Field(
        default="",
        description="Brief lesson introduction engaging learners and connecting prior knowledge.",
    )
    step_1: str = Field(
        default="",
        description="Lesson development Step 1 teacher and learner activities.",
    )
    step_2: str = Field(
        default="",
        description="Lesson development Step 2 guided practice and exploration.",
    )
    step_3: str = Field(
        default="",
        description="Lesson development Step 3 independent or group application.",
    )
    conclusion: str = Field(
        default="",
        description="Lesson wrap-up, summary of key points, and formative check.",
    )
    extended_activity: str = Field(
        default="",
        description="Follow-up or home/non-formal activity for learners.",
    )
    reflection: str = Field(
        default="",
        description="Prompt or note for teacher post-lesson reflection.",
    )


@lru_cache(maxsize=1)
def get_gemini_client():
    api_key = (
        os.environ.get("GEMINI_API_KEY")
        or os.environ.get("GOOGLE_API_KEY")
        or ""
    ).strip()
    if not api_key:
        raise AIServiceError(
            "GEMINI_API_KEY is not configured on the server.",
            status_code=503,
        )
    try:
        return genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=TIMEOUT_SECONDS * 1000),
        )
    except Exception:
        return genai.Client(api_key=api_key)


def _get_genai_client():
    try:
        return get_gemini_client()
    except AIServiceError:
        return None


def _status_of(exc: Exception) -> Optional[int]:
    for attr in ("code", "status_code", "status"):
        value = getattr(exc, attr, None)
        if isinstance(value, int):
            return value
    return None


def _model_chain(model: Optional[str]) -> List[str]:
    chain = [model or DEFAULT_MODEL, *FALLBACK_MODELS]
    seen, ordered = set(), []
    for name in chain:
        if name and name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def _friendly(exc: Exception, model: str) -> AIServiceError:
    code = _status_of(exc)
    detail = str(getattr(exc, "message", "") or exc)[:300]
    if code == 400:
        return AIServiceError(f"The AI request was rejected (400): {detail}", 400)
    if code in (401, 403):
        return AIServiceError(
            "The Gemini API key was rejected. Check GEMINI_API_KEY and model access.",
            503,
        )
    if code == 404:
        return AIServiceError(
            f"The AI model '{model}' was not found. Set GEMINI_MODEL to an accessible model.",
            503,
        )
    if code == 429:
        return AIServiceError(
            "The AI service is busy or quota is exhausted. Try again shortly.",
            429,
        )
    return AIServiceError(f"The AI service failed ({code or 'network'}): {detail}", 502)


def _generate(
    contents: Any, config: "types.GenerateContentConfig", model: Optional[str]
) -> str:
    client = get_gemini_client()
    last_error: Optional[AIServiceError] = None

    for model_name in _model_chain(model):
        for attempt in range(MAX_RETRIES + 1):
            try:
                response = client.models.generate_content(
                    model=model_name, contents=contents, config=config
                )
                text = (getattr(response, "text", None) or "").strip()
                if not text:
                    raise AIServiceError(
                        "The AI returned an empty response.",
                        502,
                    )
                return text
            except AIServiceError:
                raise
            except Exception as exc:  # noqa: BLE001
                code = _status_of(exc)
                if code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                last_error = _friendly(exc, model_name)
                logger.warning("Gemini call failed on %s: %s", model_name, exc)
                if code == 404:
                    break
                raise last_error from exc

    raise last_error or AIServiceError("The AI service is unavailable.", 502)


def _build_contents(prompt: str, parts: Optional[list]) -> list:
    return [*(parts or []), prompt]


def generate_text_response(
    system_instruction: str,
    prompt: str,
    temperature: float = 0.4,
    model: Optional[str] = None,
    parts: Optional[list] = None,
) -> str:
    config = types.GenerateContentConfig(
        system_instruction=system_instruction, temperature=temperature
    )
    return _generate(_build_contents(prompt, parts), config, model)


def _parse_json(raw: str) -> dict:
    text = raw.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.S | re.I)
    if fenced:
        text = fenced.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                pass
    raise AIServiceError("The AI returned invalid JSON.", 502)


def generate_json_response(
    system_instruction: str,
    prompt: str,
    json_schema: dict,
    temperature: float = 0.2,
    model: Optional[str] = None,
    parts: Optional[list] = None,
) -> dict:
    base = dict(
        system_instruction=system_instruction,
        temperature=temperature,
        response_mime_type="application/json",
    )
    configs = []
    for key in ("response_json_schema", "response_schema"):
        try:
            configs.append(types.GenerateContentConfig(**base, **{key: json_schema}))
        except Exception:
            continue
    if not configs:
        configs.append(types.GenerateContentConfig(**base))

    contents = _build_contents(prompt, parts)
    for index, config in enumerate(configs):
        try:
            return _parse_json(_generate(contents, config, model))
        except AIServiceError as exc:
            if exc.status_code == 400 and index < len(configs) - 1:
                continue
            raise
    raise AIServiceError("The AI service is unavailable.", 502)


def _format_fallback_outcomes(raw_outcomes: str, sub_strand_title: str) -> str:
    lines = [
        line.strip(" •\t-–1234567890.)")
        for line in (raw_outcomes or "").splitlines()
        if line.strip(" •\t-–1234567890.)")
    ]
    if lines:
        return "\n".join(f"{idx + 1}. {item.rstrip('.')}." for idx, item in enumerate(lines))
    topic = (sub_strand_title or "the sub-strand").strip()
    return (
        f"1. Identify key concepts and terms in {topic}.\n"
        f"2. Demonstrate understanding of {topic} through guided activities."
    )


def _build_deterministic_draft(
    *,
    sub_strand_title: str,
    strand_title: str,
    area_name: str,
    grade_label: str,
    class_name: str,
    learning_outcomes: str,
    key_inquiry_questions: str,
    suggested_activities: str,
    duration_minutes: int,
) -> dict[str, Any]:
    topic = (sub_strand_title or strand_title or area_name or "Lesson Topic").strip()
    activities_clean = (suggested_activities or "").strip()
    kiq_clean = (key_inquiry_questions or "").strip()

    step_1_text = (
        activities_clean
        or f"Introduce {topic} ({area_name or 'Learning Area'}) and guide learners in observing key examples."
    )
    step_2_text = (
        f"Organize learners into small groups to practice tasks on {topic} and discuss findings."
    )
    step_3_text = (
        f"Have learners complete individual or paired tasks on {topic} to verify mastery."
    )

    return {
        "learning_objectives": _format_fallback_outcomes(learning_outcomes, topic),
        "key_inquiry_question": kiq_clean or f"How do we apply {topic} in everyday situations?",
        "learning_resources": "",
        "introduction": (
            f"Review prior learning and introduce {topic} for {grade_label or class_name or 'the class'} "
            f"({duration_minutes} minutes)."
        ).strip(),
        "step_1": step_1_text,
        "step_2": step_2_text,
        "step_3": step_3_text,
        "conclusion": f"Summarize the main takeaways of {topic} and check learner understanding.",
        "extended_activity": "",
        "reflection": "",
    }


def _build_prompt(
    *,
    sub_strand_title: str,
    strand_title: str,
    area_name: str,
    grade_label: str,
    class_name: str,
    learning_outcomes: str,
    key_inquiry_questions: str,
    suggested_activities: str,
    duration_minutes: int,
    school_name: str,
    lesson_date: str,
    time_slot: str,
    academic_year: Any,
    term: str,
    teacher_name: str,
    tsc_number: str,
    roll_boys: int,
    roll_girls: int,
) -> str:
    context_lines = [
        f"School: {school_name or 'Not specified'}",
        f"Date: {lesson_date or 'Not specified'}",
        f"Time Slot: {time_slot or 'Not specified'}",
        f"Academic Year: {academic_year or 'Not specified'}",
        f"Term: {term or 'Not specified'}",
        f"Grade: {grade_label or 'Not specified'}",
        f"Class: {class_name or 'Not specified'}",
        f"Learning Area: {area_name or 'Not specified'}",
        f"Strand: {strand_title or 'Not specified'}",
        f"Sub-Strand: {sub_strand_title or 'Not specified'}",
        f"Duration (minutes): {duration_minutes}",
        f"Teacher: {teacher_name or 'Not specified'} (TSC: {tsc_number or 'N/A'})",
        f"Learner Roll: Boys={roll_boys}, Girls={roll_girls}, Total={roll_boys + roll_girls}",
        f"Curriculum Learning Outcomes: {learning_outcomes or 'Not provided'}",
        f"Curriculum Key Inquiry Questions: {key_inquiry_questions or 'Not provided'}",
        f"Curriculum Suggested Activities: {suggested_activities or 'Not provided'}",
    ]
    return (
        "Generate a practical Competency-Based Curriculum (CBC) lesson plan draft "
        "grounded strictly in the provided curriculum metadata and classroom context. "
        "Do not invent curriculum strands or sub-strands beyond what is given.\n\n"
        + "\n".join(context_lines)
    )


def generate_lesson_plan_draft(
    *,
    sub_strand_title: str = "",
    strand_title: str = "",
    area_name: str = "",
    grade_label: str = "",
    class_name: str = "",
    learning_outcomes: str = "",
    key_inquiry_questions: str = "",
    suggested_activities: str = "",
    duration_minutes: int = 40,
    school_name: str = "",
    lesson_date: str = "",
    time_slot: str = "",
    academic_year: Any = "",
    term: str = "",
    teacher_name: str = "",
    tsc_number: str = "",
    roll_boys: int = 0,
    roll_girls: int = 0,
    model_name: str | None = None,
) -> dict[str, Any]:
    """Generate a structured CBC lesson plan draft without hardcoded curriculum fallbacks."""
    safe_duration = max(15, min(int(duration_minutes or 40), 180))
    safe_boys = max(0, int(roll_boys or 0))
    safe_girls = max(0, int(roll_girls or 0))

    fallback_draft = _build_deterministic_draft(
        sub_strand_title=sub_strand_title,
        strand_title=strand_title,
        area_name=area_name,
        grade_label=grade_label,
        class_name=class_name,
        learning_outcomes=learning_outcomes,
        key_inquiry_questions=key_inquiry_questions,
        suggested_activities=suggested_activities,
        duration_minutes=safe_duration,
    )

    client = _get_genai_client()
    if client is None:
        return {
            "source": "fallback",
            "model": None,
            "draft": fallback_draft,
        }

    target_model = (
        model_name
        or os.environ.get("GEMINI_LESSON_PLAN_MODEL")
        or DEFAULT_MODEL
    ).strip()

    prompt = _build_prompt(
        sub_strand_title=sub_strand_title,
        strand_title=strand_title,
        area_name=area_name,
        grade_label=grade_label,
        class_name=class_name,
        learning_outcomes=learning_outcomes,
        key_inquiry_questions=key_inquiry_questions,
        suggested_activities=suggested_activities,
        duration_minutes=safe_duration,
        school_name=school_name,
        lesson_date=lesson_date,
        time_slot=time_slot,
        academic_year=academic_year,
        term=term,
        teacher_name=teacher_name,
        tsc_number=tsc_number,
        roll_boys=safe_boys,
        roll_girls=safe_girls,
    )

    try:
        response = client.models.generate_content(
            model=target_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are an experienced CBC lesson planning assistant. "
                    "Produce clear, classroom-ready lesson plan sections matching the requested JSON schema."
                ),
                response_mime_type="application/json",
                response_json_schema=LessonPlanDraftPayload.model_json_schema(),
                temperature=0.3,
            ),
        )
        raw_text = (getattr(response, "text", "") or "").strip()
        parsed = LessonPlanDraftPayload.model_validate(json.loads(raw_text))
        merged = {
            "learning_objectives": parsed.learning_objectives.strip()
            or fallback_draft["learning_objectives"],
            "key_inquiry_question": parsed.key_inquiry_question.strip()
            or fallback_draft["key_inquiry_question"],
            "learning_resources": parsed.learning_resources.strip(),
            "introduction": parsed.introduction.strip() or fallback_draft["introduction"],
            "step_1": parsed.step_1.strip() or fallback_draft["step_1"],
            "step_2": parsed.step_2.strip() or fallback_draft["step_2"],
            "step_3": parsed.step_3.strip() or fallback_draft["step_3"],
            "conclusion": parsed.conclusion.strip() or fallback_draft["conclusion"],
            "extended_activity": parsed.extended_activity.strip(),
            "reflection": parsed.reflection.strip(),
        }
        return {
            "source": "gemini",
            "model": target_model,
            "draft": merged,
        }
    except Exception as exc:
        return {
            "source": "fallback",
            "model": target_model,
            "error": str(exc),
            "draft": fallback_draft,
        }


# ---------------------------------------------------------------------------
# File helpers (safe: never raise)
# ---------------------------------------------------------------------------
def _ext_of(file_field) -> str:
    return os.path.splitext(getattr(file_field, "name", "") or "")[1].lower()


def _read_bytes(file_field, max_bytes: int = MAX_READ_BYTES) -> Optional[bytes]:
    if not file_field:
        return None
    try:
        file_field.open("rb")
        try:
            data = file_field.read(max_bytes + 1)
        finally:
            try:
                file_field.close()
            except Exception:  # noqa: BLE001
                pass
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not read file %s: %s", getattr(file_field, "name", "?"), exc)
        return None
    if len(data) > max_bytes:
        return None
    return data


def extract_text_from_file_field(file_field, max_chars: int = 12000) -> str:
    """Extract text from .pdf, .pptx, .docx or .txt. Returns '' when nothing can be read."""
    if not file_field:
        return ""
    ext = _ext_of(file_field)
    if ext not in (".pdf", ".pptx", ".docx", ".txt"):
        return ""
    data = _read_bytes(file_field)
    if not data:
        return ""

    chunks: List[str] = []
    try:
        if ext == ".pdf":
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                try:
                    reader.decrypt("")
                except Exception:  # noqa: BLE001
                    return ""
            for page in reader.pages:
                try:
                    page_text = page.extract_text()
                except Exception:  # noqa: BLE001
                    page_text = ""
                if page_text:
                    chunks.append(page_text)
        elif ext == ".pptx":
            for slide in Presentation(io.BytesIO(data)).slides:
                for shape in slide.shapes:
                    if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
                        chunks.append(shape.text_frame.text)
                    if getattr(shape, "has_table", False) and shape.has_table:
                        for row in shape.table.rows:
                            chunks.append(" | ".join(cell.text for cell in row.cells))
        elif ext == ".docx":
            try:
                import docx

                document = docx.Document(io.BytesIO(data))
                chunks.extend(p.text for p in document.paragraphs if p.text)
            except ImportError:
                return ""
        elif ext == ".txt":
            chunks.append(data.decode("utf-8", errors="ignore"))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Text extraction failed for %s: %s", getattr(file_field, "name", "?"), exc)
        return ""

    return "\n".join(chunks).strip()[:max_chars]


def file_to_part(file_field, max_bytes: int = MAX_INLINE_BYTES):
    """Return a Gemini Part for a PDF or image, else None."""
    mime = MIME_BY_EXT.get(_ext_of(file_field))
    if not mime:
        return None
    data = _read_bytes(file_field, max_bytes)
    if not data:
        return None
    try:
        return types.Part.from_bytes(data=data, mime_type=mime)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not build file part: %s", exc)
        return None