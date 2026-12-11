"""
Gemini helpers for SmartAcademic (assistive marking + report form editing + CBC lesson drafting).

What this module guarantees
- Every failure is raised as AIServiceError with a clear message and an HTTP-like
  status_code, so views can show the real reason instead of a generic 500.
- JSON output uses standard (lowercase) JSON Schema via `response_json_schema`,
  and automatically falls back to `response_schema` on older SDK versions.
- Transient errors (429 / 5xx) are retried; a missing model (404) falls back to
  the models listed in GEMINI_FALLBACK_MODELS.
- Files are read from storage safely: a missing or unreadable file gives "" / None
  instead of crashing the request.
- PDFs and images can be sent to Gemini natively (handles scanned / handwritten work).

Environment variables
  GEMINI_API_KEY            (required)
  GEMINI_MODEL              default: gemini-3.6-flash
  GEMINI_FALLBACK_MODELS    comma separated, default: gemini-2.5-flash
  GEMINI_MAX_RETRIES        default: 2
  GEMINI_TIMEOUT_SECONDS    default: 60
"""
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
from pypdf import PdfReader

logger = logging.getLogger(__name__)

DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.6-flash")
FALLBACK_MODELS = [
    m.strip()
    for m in os.environ.get("GEMINI_FALLBACK_MODELS", "gemini-2.5-flash").split(",")
    if m.strip()
]
MAX_RETRIES = int(os.environ.get("GEMINI_MAX_RETRIES", "2"))
TIMEOUT_SECONDS = int(os.environ.get("GEMINI_TIMEOUT_SECONDS", "60"))

MAX_READ_BYTES = 25 * 1024 * 1024      # never load files bigger than this into memory
MAX_INLINE_BYTES = 15 * 1024 * 1024    # Gemini inline data limit (keep well under 20 MB)

MIME_BY_EXT = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}

LESSON_DRAFT_SCHEMA = {
    "type": "object",
    "properties": {
        "strand": {"type": "string"},
        "sub_strand": {"type": "string"},
        "learning_objectives": {"type": "string"},
        "key_inquiry_question": {"type": "string"},
        "learning_resources": {"type": "string"},
        "introduction": {"type": "string"},
        "step_1": {"type": "string"},
        "step_2": {"type": "string"},
        "step_3": {"type": "string"},
        "lesson_development": {"type": "string"},
        "conclusion": {"type": "string"},
        "extended_activity": {"type": "string"},
        "reflection": {"type": "string"},
        "conclusion_and_reflection": {"type": "string"},
        "resources_and_notes": {"type": "string"},
    },
    "required": [
        "strand",
        "sub_strand",
        "learning_objectives",
        "key_inquiry_question",
        "learning_resources",
        "introduction",
        "step_1",
        "step_2",
        "step_3",
        "lesson_development",
        "conclusion",
        "extended_activity",
        "reflection",
        "conclusion_and_reflection",
        "resources_and_notes",
    ],
}


class AIServiceError(Exception):
    """Raised for any AI failure. `status_code` is the HTTP status the view should return."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def get_gemini_client():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise AIServiceError(
            "GEMINI_API_KEY is not configured on the server. Add it in the Render environment settings.",
            status_code=503,
        )
    try:
        return genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=TIMEOUT_SECONDS * 1000),
        )
    except Exception:
        # Older SDK without http_options.timeout
        return genai.Client(api_key=api_key)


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
            "The Gemini API key was rejected. Check GEMINI_API_KEY and that the key has access to the model.",
            503,
        )
    if code == 404:
        return AIServiceError(
            f"The AI model '{model}' was not found. Set GEMINI_MODEL to a model your key can use.", 503
        )
    if code == 429:
        return AIServiceError("The AI service is busy or the quota is used up. Try again in a minute.", 429)
    return AIServiceError(f"The AI service failed ({code or 'network'}): {detail}", 502)


def _generate(contents: Any, config: "types.GenerateContentConfig", model: Optional[str]) -> str:
    """Call Gemini with retries and model fallback. Returns the response text."""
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
                        "The AI returned an empty response (it may have been blocked). Try again or mark manually.",
                        502,
                    )
                return text
            except AIServiceError:
                raise
            except Exception as exc:  # noqa: BLE001 - classified below
                code = _status_of(exc)
                if code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                last_error = _friendly(exc, model_name)
                logger.warning("Gemini call failed on %s: %s", model_name, exc)
                if code == 404:
                    break  # try the next model in the chain
                raise last_error from exc

    raise last_error or AIServiceError("The AI service is unavailable.", 502)


# ---------------------------------------------------------------------------
# Text and JSON generation
# ---------------------------------------------------------------------------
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
    raise AIServiceError("The AI returned an invalid answer (not valid JSON). Please try again.", 502)


def generate_json_response(
    system_instruction: str,
    prompt: str,
    json_schema: dict,
    temperature: float = 0.2,
    model: Optional[str] = None,
    parts: Optional[list] = None,
) -> dict:
    """
    Structured output. `json_schema` must be standard JSON Schema with LOWERCASE types
    ("object", "string", "number", "boolean", "array", "integer").
    """
    base = dict(
        system_instruction=system_instruction,
        temperature=temperature,
        response_mime_type="application/json",
    )
    configs = []
    for key in ("response_json_schema", "response_schema"):
        try:
            configs.append(types.GenerateContentConfig(**base, **{key: json_schema}))
        except Exception:  # SDK version does not know this field
            continue
    if not configs:
        configs.append(types.GenerateContentConfig(**base))

    contents = _build_contents(prompt, parts)
    for index, config in enumerate(configs):
        try:
            return _parse_json(_generate(contents, config, model))
        except AIServiceError as exc:
            if exc.status_code == 400 and index < len(configs) - 1:
                continue  # schema field not accepted, try the other one
            raise
    raise AIServiceError("The AI service is unavailable.", 502)


def _format_numbered_lesson_outcomes(raw_outcomes: str, topic: str) -> str:
    """Format lesson learning outcomes as 1., 2., 3. matching the standard CBC lesson plan table."""
    lines = []
    for line in (raw_outcomes or "").splitlines():
        s = line.strip()
        if not s:
            continue
        if re.match(
            r"^by the end of (?:the\s+)?(?:lesson|sub[\s-]*strand)\b.*$",
            s,
            flags=re.I,
        ):
            continue
        m = re.match(r"^(?:[a-z]|[1-9])[.)]\s*(.+)$", s, flags=re.I)
        item = (m.group(1) if m else s).strip().rstrip(",;.")
        if item:
            lines.append(item[0].upper() + item[1:] + ".")

    items = lines[:3]
    while len(items) < 3:
        if len(items) == 0:
            items.append(f"Identify and explain key concepts of {topic}.")
        elif len(items) == 1:
            items.append(f"Demonstrate and classify skills related to {topic}.")
        else:
            items.append(f"Appreciate the application of {topic} in daily life.")

    return "\n".join(f"{idx}. {txt}" for idx, txt in enumerate(items[:3], start=1))


def _format_stepped_development(step_1: str, step_2: str, step_3: str) -> str:
    return (
        f"Step 1:\n{step_1.strip()}\n\n"
        f"Step 2:\n{step_2.strip()}\n\n"
        f"Step 3:\n{step_3.strip()}"
    )


def _format_term_word(term_code: str) -> str:
    mapping = {"T1": "One", "T2": "Two", "T3": "Three"}
    clean = str(term_code or "").strip()
    return mapping.get(clean.upper(), clean or "One")


def _extract_grade_number(grade_label: str) -> str:
    clean = str(grade_label or "").strip()
    m = re.match(r"^Grade\s*([1-9])$", clean, flags=re.I)
    return m.group(1) if m else clean


def build_fallback_lesson_draft(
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
    term: str = "T1",
    teacher_name: str = "",
    tsc_number: str = "",
    roll_boys: int = 0,
    roll_girls: int = 0,
) -> Dict[str, Any]:
    """Deterministic CBC lesson plan draft matching the standard Kenyan CBC Lesson Plan template."""
    area_title = (area_name or "Learning Area").strip()
    strand_label = (strand_title or area_title).strip()
    topic = (sub_strand_title or area_title).strip()
    is_revision = "revision" in topic.lower() or "revision" in strand_label.lower()

    kiq = (key_inquiry_questions or "").strip() or (
        f"What key concepts from previous {area_title} lessons apply to this term?"
        if is_revision
        else f"How do the properties and applications of {topic} relate to everyday life?"
    )

    if is_revision:
        objectives = _format_numbered_lesson_outcomes(
            learning_outcomes
            or (
                f"Recall key concepts and skills from previous {area_title} work.\n"
                "Complete guided revision tasks accurately.\n"
                "Show confidence and readiness for the term."
            ),
            topic,
        )
        learning_resources = (
            f"Revision worksheets, charts, approved {grade_label or ''} {area_title} Learner's Book, whiteboard."
        ).strip()
        introduction = (
            "The learner responds to the following question;\n"
            f"Which key concepts from our previous {area_title} lessons do you remember?"
        )
        step_1 = (
            f"Learners observe summary charts or digital slides reviewing core {area_title} concepts. "
            "This infuses digital literacy."
        )
        step_2 = (
            "In pairs, learners work through structured revision tasks and classify key examples. "
            "Learners are able to communicate and collaborate."
        )
        step_3 = (
            "In pairs, learners present their revision conclusions and verify answers with teacher guidance."
        )
        conclusion = (
            f"Learners are guided in summarizing key takeaways and giving additional examples in {area_title}."
        )
        extended_activity = (
            f"Learners to complete a short home review exercise on {area_title} with the help of a parent or guardian."
        )
    else:
        objectives = _format_numbered_lesson_outcomes(learning_outcomes, topic)
        learning_resources = (
            f"Charts, realia/models, approved {grade_label or ''} {area_title} Learner's Book, "
            f"laptop/projector displaying visuals on {topic}."
        ).strip()
        introduction = (
            "The learner responds to the following question;\n"
            f"What is the meaning of the term {topic.lower()}?"
        )
        activity_hint = (suggested_activities or "").strip()
        step_1 = (
            f"Learners observe a simulation, chart, or visual presentation displayed by the teacher on {topic}. "
            "This infuses digital literacy."
        )
        step_2 = (
            f"In pairs, learners carry out guided practical or classification activities on {topic}"
            + (f" ({activity_hint[:140]})" if activity_hint else "")
            + ". Learners are able to communicate and collaborate."
        )
        step_3 = (
            f"In pairs, learners make conclusions from the observations made in the activity on {topic} "
            "and share their findings with the class."
        )
        conclusion = (
            f"Learners are guided in giving more real-life examples related to {topic}."
        )
        extended_activity = (
            f"Learners to observe and classify examples of {topic} at home with the help of the guardian."
        )

    lesson_development = _format_stepped_development(step_1, step_2, step_3)
    total_roll = int(roll_boys or 0) + int(roll_girls or 0)

    return {
        "administrative_details": {
            "school": school_name.strip(),
            "date": lesson_date,
            "learning_area": area_title,
            "time": time_slot.strip(),
            "year": str(academic_year or ""),
            "grade": _extract_grade_number(grade_label),
            "term": _format_term_word(term),
            "teacher_name": teacher_name.strip(),
            "tsc_no": tsc_number.strip(),
            "roll": {
                "boys": int(roll_boys or 0),
                "girls": int(roll_girls or 0),
                "total": total_roll,
            },
        },
        "strand": strand_label,
        "sub_strand": topic,
        "learning_objectives": objectives,
        "key_inquiry_question": kiq,
        "learning_resources": learning_resources,
        "introduction": introduction,
        "step_1": step_1,
        "step_2": step_2,
        "step_3": step_3,
        "lesson_development": lesson_development,
        "conclusion": conclusion,
        "extended_activity": extended_activity,
        "reflection": "",
        "conclusion_and_reflection": f"Conclusion:\n{conclusion}\n\nExtended Activity:\n{extended_activity}",
        "resources_and_notes": learning_resources,
    }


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
    term: str = "T1",
    teacher_name: str = "",
    tsc_number: str = "",
    roll_boys: int = 0,
    roll_girls: int = 0,
) -> Dict[str, Any]:
    """
    Generate a CBC lesson plan draft following the standard Kenyan CBC Lesson Plan format.
    Returns {"draft": {...}, "ai_assisted": bool, "note": optional str}.
    """
    fallback = build_fallback_lesson_draft(
        sub_strand_title=sub_strand_title,
        strand_title=strand_title,
        area_name=area_name,
        grade_label=grade_label,
        class_name=class_name,
        learning_outcomes=learning_outcomes,
        key_inquiry_questions=key_inquiry_questions,
        suggested_activities=suggested_activities,
        duration_minutes=duration_minutes,
        school_name=school_name,
        lesson_date=lesson_date,
        time_slot=time_slot,
        academic_year=academic_year,
        term=term,
        teacher_name=teacher_name,
        tsc_number=tsc_number,
        roll_boys=roll_boys,
        roll_girls=roll_girls,
    )

    system_instruction = (
        "You are a Kenyan CBC lesson plan drafting assistant aligned with KICD curriculum designs. "
        "Format the lesson plan strictly following the official Kenyan CBC Lesson Plan structure:\n"
        "- strand: exact Strand name\n"
        "- sub_strand: exact Sub-strand name\n"
        "- learning_objectives: exactly 3 numbered outcomes (1., 2., 3.) covering knowledge, skill, and attitude\n"
        "- key_inquiry_question: a single clear inquiry question\n"
        "- learning_resources: concrete classroom materials, realia, approved books, and digital media\n"
        "- introduction: starts with 'The learner responds to the following question;' followed by an introductory question\n"
        "- step_1: observation/digital media or demonstration activity noting the infused core competency (e.g., digital literacy)\n"
        "- step_2: pair or group practical/classification activity noting communication and collaboration\n"
        "- step_3: pair or group conclusion/presentation from observations made in Step 2\n"
        "- lesson_development: combined 'Step 1:\\n...\\n\\nStep 2:\\n...\\n\\nStep 3:\\n...'\n"
        "- conclusion: learners guided in giving more examples or summarizing key concepts\n"
        "- extended_activity: home/community follow-up activity with the help of a parent or guardian\n"
        "- reflection: leave empty string '' for post-lesson teacher entry."
    )
    prompt = (
        f"School: {school_name or 'Not specified'}\n"
        f"Class: {class_name or 'Not specified'}\n"
        f"Grade & Learning Area: {(f'{grade_label} - {area_name}'.strip(' -')) if (grade_label or area_name) else 'Not specified'}\n"
        f"Strand: {strand_title or 'General'}\n"
        f"Sub-Strand: {sub_strand_title or 'General'}\n"
        f"Official Learning Outcomes: {learning_outcomes or fallback['learning_objectives']}\n"
        f"Key Inquiry Questions: {key_inquiry_questions or ''}\n"
        f"Suggested Activities: {suggested_activities or ''}\n"
        f"Duration (minutes): {duration_minutes}"
    )

    try:
        raw_draft = generate_json_response(
            system_instruction,
            prompt,
            LESSON_DRAFT_SCHEMA,
            temperature=0.3,
        )
        merged = dict(fallback)
        for key in (
            "strand",
            "sub_strand",
            "learning_objectives",
            "key_inquiry_question",
            "learning_resources",
            "introduction",
            "step_1",
            "step_2",
            "step_3",
            "conclusion",
            "extended_activity",
        ):
            val = str(raw_draft.get(key) or "").strip()
            if val:
                merged[key] = val

        merged["learning_objectives"] = _format_numbered_lesson_outcomes(
            merged["learning_objectives"], merged["sub_strand"]
        )
        merged["lesson_development"] = _format_stepped_development(
            merged["step_1"], merged["step_2"], merged["step_3"]
        )
        merged["reflection"] = ""
        merged["conclusion_and_reflection"] = (
            f"Conclusion:\n{merged['conclusion']}\n\nExtended Activity:\n{merged['extended_activity']}"
        )
        merged["resources_and_notes"] = merged["learning_resources"]

        return {"draft": merged, "ai_assisted": True}
    except AIServiceError as exc:
        logger.warning("AI lesson draft fallback used: %s", exc)
        return {"draft": fallback, "ai_assisted": False, "note": str(exc)}
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error during AI lesson draft")
        return {"draft": fallback, "ai_assisted": False, "note": str(exc)}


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
    except Exception as exc:  # noqa: BLE001 - file missing on disk / storage error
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
                import docx  # python-docx is optional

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
    """Return a Gemini Part for a PDF or image (so scanned/handwritten work can be read), else None."""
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