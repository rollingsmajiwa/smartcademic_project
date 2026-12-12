from datetime import timedelta
from io import BytesIO
import re

from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

try:
    import docx
    from docx.enum.section import WD_ORIENT
    from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Inches, Pt, RGBColor

    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

from admin_app.models import Classroom, StudentProfile
from .ai_service import generate_lesson_plan_draft
from .models import (
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
    LearnerProgressRecord,
    LessonPlan,
    RecordOfWorkEntry,
    ReferenceResource,
    SchemeOfWork,
    SchemeWeekEntry,
    SchoolCalendarEvent,
    Teacher,
)
from .serializers import (
    CurriculumAreaSerializer,
    LearnerProgressRecordSerializer,
    LessonPlanSerializer,
    RecordOfWorkEntrySerializer,
    SchemeOfWorkSerializer,
    SchemeWeekEntrySerializer,
    SchoolCalendarEventSerializer,
)

HALF_TERM_RE = re.compile(r"\b(?:half[\s-]*term|mid[\s-]*term)\b", re.IGNORECASE)

CBC_LEVEL_LABELS = {
    "EE": "Exceeding Expectations",
    "ME": "Meeting Expectations",
    "AE": "Approaching Expectations",
    "BE": "Below Expectations",
}

GRADE_PATTERNS = [
    "PP1",
    "PP2",
    "Grade 1",
    "Grade 2",
    "Grade 3",
    "Grade 4",
    "Grade 5",
    "Grade 6",
    "Grade 7",
    "Grade 8",
    "Grade 9",
]

TERM_ORDER = {
    "T1": 1,
    "TERM 1": 1,
    "TERM ONE": 1,
    "1": 1,
    "T2": 2,
    "TERM 2": 2,
    "TERM TWO": 2,
    "2": 2,
    "T3": 3,
    "TERM 3": 3,
    "TERM THREE": 3,
    "3": 3,
}

TERM_VARIANTS = {
    1: ["T1", "Term 1", "TERM 1", "Term One", "1"],
    2: ["T2", "Term 2", "TERM 2", "Term Two", "2"],
    3: ["T3", "Term 3", "TERM 3", "Term Three", "3"],
}


def _term_rank(term_code: str) -> int:
    key = str(term_code or "").strip().upper()
    return TERM_ORDER.get(key, 99)


def _canonical_term_code(term_value: str, default: str = "T1") -> str:
    clean = str(term_value or "").strip()
    if not clean:
        return default
    rank = _term_rank(clean)
    if rank in (1, 2, 3):
        return f"T{rank}"
    return clean


def _filter_term_queryset(qs, term_value: str, field_name: str = "term"):
    clean = str(term_value or "").strip()
    if not clean or clean.upper() == "ALL":
        return qs
    rank = _term_rank(clean)
    if rank in TERM_VARIANTS:
        q_obj = Q()
        for variant in TERM_VARIANTS[rank]:
            q_obj |= Q(**{f"{field_name}__iexact": variant})
        return qs.filter(q_obj)
    return qs.filter(**{f"{field_name}__iexact": clean})


def _is_half_term_item(item) -> bool:
    if item is None:
        return False
    event_type = str(getattr(item, "event_type", "") or "").strip().upper()
    if event_type == "HALF_TERM":
        return True
    combined = " ".join(
        str(getattr(item, attr, "") or "")
        for attr in ("break_label", "title", "event_type")
    )
    return bool(HALF_TERM_RE.search(combined))


def _is_term_three(term_code: str) -> bool:
    return _term_rank(term_code) == 3


def _infer_level_label(grade_label: str) -> str:
    g = (grade_label or "").strip()
    if g in ("PP1", "PP2"):
        return "Pre-Primary"
    if g in ("Grade 1", "Grade 2", "Grade 3"):
        return "Lower Primary"
    if g in ("Grade 4", "Grade 5", "Grade 6"):
        return "Upper Primary"
    if g in ("Grade 7", "Grade 8", "Grade 9"):
        return "Junior School"
    return ""


def _infer_grade_label(grade_label="", classroom=None) -> str:
    explicit = (grade_label or "").strip()
    if explicit:
        return explicit

    class_name = (getattr(classroom, "name", "") or "").strip()
    if class_name:
        for candidate in GRADE_PATTERNS:
            if re.search(rf"\b{re.escape(candidate)}\b", class_name, flags=re.I):
                return candidate
    return ""


def _format_roman_term(term_code: str) -> str:
    rank = _term_rank(term_code)
    return {1: "I", 2: "II", 3: "III"}.get(rank, str(term_code or ""))


def _format_term_word(term_code: str) -> str:
    rank = _term_rank(term_code)
    return {1: "One", 2: "Two", 3: "Three"}.get(
        rank, str(term_code or "One").strip() or "One"
    )


def _extract_grade_number(grade_label: str) -> str:
    raw = str(grade_label or "").strip()
    m = re.match(r"^(?:Grade|Grd|G)\s*([1-9])$", raw, flags=re.I)
    return m.group(1) if m else raw


def _format_date_dmy(date_val) -> str:
    if not date_val:
        return ""
    if hasattr(date_val, "strftime"):
        return date_val.strftime("%d/%m/%Y")
    s = str(date_val).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", s)
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else s


def _strip_curriculum_numbering(label: str) -> str:
    cleaned = re.sub(
        r"^(?:\d+(?:\.\d+)*\s+|\([A-Za-z0-9\s]+\)\s*)+",
        "",
        str(label or "").strip(),
    ).strip()
    return cleaned or str(label or "").strip()


def _split_learning_outcomes(raw_outcomes: str) -> list[str]:
    text = (raw_outcomes or "").strip()
    if not text:
        return []
    lines = []
    for raw_line in re.split(r"[\r\n]+", text):
        s = raw_line.strip()
        if not s:
            continue
        if re.match(
            r"^by the end of (?:the\s+)?(?:lesson|sub[\s-]*strand)s?\b.*$",
            s,
            flags=re.I,
        ):
            continue
        cleaned = re.sub(
            r"^(?:[•\-\*]|\(?\d+\)?[.)]|\(?[a-zA-Z]\)?[.)])\s*",
            "",
            s,
        ).strip()
        if cleaned:
            lines.append(cleaned)
    return lines


def _outcome_for_lesson(
    sub_strand, lesson_in_sub_strand: int, total_in_sub_strand: int
) -> str:
    raw = (getattr(sub_strand, "learning_outcomes", "") or "").strip()
    items = _split_learning_outcomes(raw)
    if not items:
        return raw
    if total_in_sub_strand <= 1:
        return "\n".join(f"• {x}" for x in items)
    idx = min(
        len(items) - 1,
        max(0, ((lesson_in_sub_strand - 1) * len(items)) // total_in_sub_strand),
    )
    return items[idx]


def _resolve_record_sub_strand_label(entry) -> str:
    entry_sub = getattr(entry, "sub_strand", None)
    if entry_sub and getattr(entry_sub, "title", ""):
        return _strip_curriculum_numbering(entry_sub.title)

    topic_raw = str(getattr(entry, "topic_or_work_done", "") or "").strip()
    if not topic_raw:
        return "-"

    entry_area = getattr(entry, "area", None)
    candidates = [topic_raw]
    if ":" in topic_raw:
        before_colon, after_colon = [p.strip() for p in topic_raw.split(":", 1)]
        if after_colon:
            candidates.insert(0, after_colon)
        if before_colon:
            candidates.append(before_colon)

    if entry_area:
        for cand in candidates:
            clean_cand = _strip_curriculum_numbering(cand)
            if not clean_cand:
                continue
            matched = (
                CurriculumSubStrand.objects.filter(
                    strand__area=entry_area, title__iexact=clean_cand
                ).first()
                or CurriculumSubStrand.objects.filter(
                    strand__area=entry_area, title__icontains=clean_cand
                ).first()
            )
            if matched and matched.title:
                return _strip_curriculum_numbering(matched.title)

    cleaned_topic = _strip_curriculum_numbering(topic_raw)
    return cleaned_topic or "-"


def _format_rating_label(rating_code: str) -> str:
    clean = str(rating_code or "").strip().upper()
    if not clean:
        return "-"
    full = CBC_LEVEL_LABELS.get(clean)
    return f"{clean} ({full})" if full else clean


def _format_learner_full_name(student) -> str:
    if not student:
        return "Unknown Learner"
    u = getattr(student, "user", None)
    parts = [
        getattr(u, "first_name", ""),
        getattr(student, "surname", ""),
        getattr(u, "last_name", ""),
    ]
    full = " ".join(p.strip() for p in parts if p and str(p).strip()).strip()
    return (
        full
        or (getattr(u, "get_full_name", lambda: "")() if u else "")
        or getattr(u, "username", "")
        or f"Learner #{getattr(student, 'id', '')}"
    )


def _extract_sub_strand_resource_titles(sub_strand) -> list[str]:
    if not sub_strand:
        return []
    titles = []
    seen = set()
    candidates = []

    raw_suggested = getattr(sub_strand, "suggested_resources", None)
    if isinstance(raw_suggested, (list, tuple)):
        candidates.extend(raw_suggested)
    elif isinstance(raw_suggested, str) and raw_suggested.strip():
        candidates.extend(
            part.strip(" •\t-–")
            for part in re.split(r"[\n;]+", raw_suggested)
            if part.strip(" •\t-–")
        )

    if hasattr(sub_strand, "resources"):
        for res in sub_strand.resources.all():
            title = str(getattr(res, "title", "") or "").strip()
            if title:
                candidates.append(title)

    for item in candidates:
        title = (
            item.get("title")
            if isinstance(item, dict)
            else getattr(item, "title", item)
        )
        clean = str(title or "").strip(" •\t-–").strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            titles.append(clean)

    return titles


def _format_sub_strand_assessments(sub_strand) -> str:
    if not sub_strand:
        return ""
    raw = getattr(sub_strand, "assessment_methods", None)
    items = []
    if isinstance(raw, (list, tuple)):
        items = [
            str(x).strip(" •\t-–").strip()
            for x in raw
            if str(x).strip(" •\t-–").strip()
        ]
    elif isinstance(raw, str) and raw.strip():
        items = [
            line.strip(" •\t-–").strip()
            for line in re.split(r"[\n;]+", raw)
            if line.strip(" •\t-–").strip()
        ]
    return "\n".join(f"• {x}" for x in items)


def _format_sub_strand_non_formal(sub_strand) -> str:
    if not sub_strand:
        return ""
    raw = getattr(sub_strand, "non_formal_activities", None)
    if isinstance(raw, (list, tuple)):
        parts = [
            str(x).strip(" •\t-–").strip()
            for x in raw
            if str(x).strip(" •\t-–").strip()
        ]
        return "\n".join(f"• {p}" for p in parts)
    if isinstance(raw, str):
        return raw.strip()
    return ""


def _format_curriculum_resources(raw_resources: list) -> str:
    items = []
    seen = set()
    for r in raw_resources or []:
        title = getattr(r, "title", None) or (
            r.get("title") if isinstance(r, dict) else str(r)
        )
        clean = str(title or "").strip(" •\t-–").strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            items.append(f"• {clean}")
    return "\n".join(items)


def _seed_kicd_area_if_empty(area: CurriculumArea):
    """Seeds only Grade 7 English or Grade 7 Mathematics when an area has zero strands."""
    if not area or CurriculumStrand.objects.filter(area=area).exists():
        return

    area_name = (area.name or "").strip().lower()
    grade_label = (area.grade_label or "").strip().lower()

    if grade_label == "grade 7" and area_name == "english":
        try:
            from .data.grade_7_english_kicd_seed_full import seed_grade_7_english
        except ImportError:
            from .seed_full import seed_grade_7_english

        seed_grade_7_english(
            subject_model=CurriculumArea,
            grade_model=None,
            strand_model=CurriculumStrand,
            sub_strand_model=CurriculumSubStrand,
            subject_name=area.name,
            grade_name=area.grade_label,
            clear_existing=False,
        )
    elif grade_label == "grade 7" and area_name in {
        "mathematics",
        "maths",
        "math",
    }:
        try:
            from .data.grade_7_mathematics_kicd_seed_full import (
                seed_grade_7_mathematics,
            )
        except ImportError:
            from .seed_full import seed_grade_7_mathematics

        seed_grade_7_mathematics(
            subject_model=CurriculumArea,
            grade_model=None,
            strand_model=CurriculumStrand,
            sub_strand_model=CurriculumSubStrand,
            resource_model=ReferenceResource,
            subject_name=area.name,
            grade_name=area.grade_label,
            clear_existing=False,
        )


def _resolve_area(
    area_id=None, area_name="", grade_label="", classroom=None, allow_create=False
):
    clean_grade = _infer_grade_label(grade_label=grade_label, classroom=classroom)

    if area_id not in (None, "", "null", "undefined"):
        try:
            pk = int(area_id)
        except (TypeError, ValueError):
            pk = None
        if pk is not None:
            existing = CurriculumArea.objects.filter(pk=pk).first()
            if existing:
                if (
                    clean_grade
                    and (existing.grade_label or "").strip().lower()
                    != clean_grade.lower()
                ):
                    return None
                _seed_kicd_area_if_empty(existing)
                return existing

    clean_name = (area_name or "").strip()
    if not clean_name:
        return None

    area_qs = CurriculumArea.objects.filter(name__iexact=clean_name)
    if clean_grade:
        area_qs = area_qs.filter(grade_label__iexact=clean_grade)
    matched = area_qs.order_by("id").first()
    if matched:
        _seed_kicd_area_if_empty(matched)
        return matched

    if not allow_create:
        return None

    level_label = _infer_level_label(clean_grade)
    defaults = {}
    field_names = {f.name for f in CurriculumArea._meta.get_fields()}
    if level_label and "level_label" in field_names:
        defaults["level_label"] = level_label
    if "order" in field_names:
        defaults["order"] = CurriculumArea.objects.count() + 1

    created, _ = CurriculumArea.objects.get_or_create(
        name=clean_name,
        grade_label=clean_grade,
        defaults=defaults,
    )
    _seed_kicd_area_if_empty(created)
    return created


def _resolve_sub_strand_from_curriculum(req_data, area, entry=None, serializer_sub=None):
    if serializer_sub is not None:
        return serializer_sub

    raw_sub_id = req_data.get("sub_strand")
    if raw_sub_id not in (None, "", "null", "undefined"):
        try:
            sub_pk = int(raw_sub_id)
            found = (
                CurriculumSubStrand.objects.select_related("strand__area")
                .prefetch_related("resources")
                .filter(pk=sub_pk)
                .first()
            )
            if found:
                return found
            matched_entry = (
                SchemeWeekEntry.objects.select_related("sub_strand__strand__area")
                .filter(pk=sub_pk)
                .first()
            )
            if matched_entry and matched_entry.sub_strand:
                return matched_entry.sub_strand
        except (TypeError, ValueError):
            pass

    if entry and getattr(entry, "sub_strand_id", None):
        return entry.sub_strand

    raw_entry_id = req_data.get("scheme_entry")
    if raw_entry_id not in (None, "", "null", "undefined"):
        try:
            found_entry = (
                SchemeWeekEntry.objects.select_related("sub_strand__strand__area")
                .filter(pk=int(raw_entry_id))
                .first()
            )
            if found_entry and found_entry.sub_strand:
                return found_entry.sub_strand
        except (TypeError, ValueError):
            pass

    sub_title = str(
        req_data.get("sub_strand_title") or req_data.get("topic") or ""
    ).strip()
    if sub_title and area:
        clean_sub = _strip_curriculum_numbering(sub_title)
        matched = (
            CurriculumSubStrand.objects.select_related("strand__area")
            .prefetch_related("resources")
            .filter(strand__area=area)
            .filter(
                Q(title__iexact=sub_title)
                | Q(title__iexact=clean_sub)
                | Q(title__icontains=clean_sub)
            )
            .order_by("strand__order", "strand__id", "order", "id")
            .first()
        )
        if matched:
            return matched

    return None


def _get_teacher(user):
    if not user or not user.is_authenticated:
        return None
    teacher = getattr(user, "teacher_profile", None)
    if isinstance(teacher, Teacher):
        return teacher
    return Teacher.objects.filter(user=user).first()


def _apply_record_of_work_filters(qs, query_params):
    classroom_id = query_params.get("classroom")
    if classroom_id not in (None, "", "null", "undefined"):
        try:
            qs = qs.filter(classroom_id=int(classroom_id))
        except (TypeError, ValueError):
            pass

    area_id = query_params.get("area")
    if area_id not in (None, "", "null", "undefined"):
        try:
            qs = qs.filter(area_id=int(area_id))
        except (TypeError, ValueError):
            pass

    academic_year = (
        query_params.get("academic_year") or query_params.get("year") or ""
    ).strip()
    if academic_year:
        try:
            year_int = int(academic_year)
            qs = qs.filter(
                Q(academic_year=year_int)
                | (Q(academic_year__isnull=True) & Q(date_taught__year=year_int))
            )
        except (TypeError, ValueError):
            pass

    term = (query_params.get("term") or "").strip()
    if term:
        qs = _filter_term_queryset(qs, term, field_name="term")

    return qs


def _find_blocking_event(target_date, events, term_code=""):
    is_term_three = _is_term_three(term_code)
    for ev in events or []:
        if not getattr(ev, "blocks_teaching", False):
            continue
        if is_term_three and _is_half_term_item(ev):
            continue
        if ev.start_date <= target_date <= ev.end_date:
            return ev
    return None


def _ordered_sub_strands_for_area(area):
    if not area:
        return []
    _seed_kicd_area_if_empty(area)
    return list(
        CurriculumSubStrand.objects.filter(strand__area=area)
        .select_related("strand")
        .prefetch_related("resources")
        .order_by("strand__order", "strand__id", "order", "id")
    )


def _expand_curriculum_units(sub_strands):
    units = []
    for sub in sub_strands or []:
        count = max(1, int(getattr(sub, "suggested_lessons", None) or 1))
        for lesson_idx in range(1, count + 1):
            units.append(
                {
                    "sub_strand": sub,
                    "lesson_in_sub_strand": lesson_idx,
                    "total_in_sub_strand": count,
                }
            )
    return units


def _prior_teaching_lesson_count(scheme, total_units: int) -> int:
    """Counts teaching lessons already covered in earlier terms/schemes for the same area."""
    if total_units <= 0 or not scheme or not getattr(scheme, "area_id", None):
        return 0

    prior_qs = SchemeOfWork.objects.filter(area_id=scheme.area_id)
    if getattr(scheme, "classroom_id", None):
        prior_qs = prior_qs.filter(
            Q(classroom_id=scheme.classroom_id) | Q(classroom__isnull=True)
        )
    if getattr(scheme, "pk", None):
        prior_qs = prior_qs.exclude(pk=scheme.pk)

    target_year = int(getattr(scheme, "academic_year", 0) or 0)
    target_rank = _term_rank(getattr(scheme, "term", ""))

    prior_schemes = list(
        prior_qs.prefetch_related("entries").order_by("academic_year", "id")
    )
    prior_schemes.sort(
        key=lambda s: (
            int(getattr(s, "academic_year", 0) or 0),
            _term_rank(getattr(s, "term", "")),
            int(getattr(s, "id", 0) or 0),
        )
    )

    preceding = [
        s
        for s in prior_schemes
        if (
            int(getattr(s, "academic_year", 0) or 0) < target_year
            or (
                int(getattr(s, "academic_year", 0) or 0) == target_year
                and _term_rank(getattr(s, "term", "")) < target_rank
            )
        )
    ]

    if preceding:
        covered = sum(
            1
            for s in preceding
            for e in s.entries.all()
            if not getattr(e, "is_holiday_or_break", False)
            and getattr(e, "sub_strand_id", None)
        )
        return min(covered, total_units)

    return 0


def _build_scheme_entries(scheme, events):
    sub_strands = _ordered_sub_strands_for_area(scheme.area)
    expanded_units = _expand_curriculum_units(sub_strands)
    total_units = len(expanded_units)
    if total_units == 0:
        return []

    unit_idx = _prior_teaching_lesson_count(scheme, total_units)
    if unit_idx >= total_units:
        return []

    weekdays = []
    cur = scheme.start_date
    while cur <= scheme.end_date:
        if cur.weekday() < 5:
            weekdays.append(cur)
        cur += timedelta(days=1)

    lessons_per_week = max(1, min(int(scheme.lessons_per_week or 5), 10))
    total_weeks = max(1, (len(weekdays) + lessons_per_week - 1) // lessons_per_week)
    is_term_three = _is_term_three(getattr(scheme, "term", ""))

    has_calendar_half_term = any(
        getattr(ev, "blocks_teaching", False) and _is_half_term_item(ev)
        for ev in (events or [])
    )
    fallback_half_term_week = None
    if not is_term_three and not has_calendar_half_term and total_weeks >= 5:
        fallback_half_term_week = max(2, min(total_weeks - 1, (total_weeks // 2) + 1))

    entries_to_create = []
    fallback_half_term_inserted = False
    current_week = 0
    next_week_after_break = None

    for idx, day in enumerate(weekdays):
        if unit_idx >= total_units:
            break

        base_week = (idx // lessons_per_week) + 1
        lesson_num = (idx % lessons_per_week) + 1

        if next_week_after_break is not None:
            current_week = max(base_week, next_week_after_break)
            next_week_after_break = None
        else:
            current_week = max(base_week, current_week) if current_week else base_week

        blocking_ev = _find_blocking_event(day, events, term_code=scheme.term)
        if blocking_ev:
            ev_title = (blocking_ev.title or "").strip()
            break_title = (
                "HALF TERM"
                if _is_half_term_item(blocking_ev)
                else (ev_title or "BREAK").upper()
            )
            entries_to_create.append(
                SchemeWeekEntry(
                    scheme=scheme,
                    week_number=current_week,
                    lesson_number=lesson_num,
                    planned_date=day,
                    is_holiday_or_break=True,
                    break_label=break_title,
                    sub_strand=None,
                    specific_learning_outcomes="",
                    learning_experiences="",
                    assessment_method="",
                )
            )
            next_week_after_break = current_week + 1
            continue

        if (
            not is_term_three
            and fallback_half_term_week is not None
            and current_week == fallback_half_term_week
            and lesson_num == 1
            and not fallback_half_term_inserted
        ):
            fallback_half_term_inserted = True
            entries_to_create.append(
                SchemeWeekEntry(
                    scheme=scheme,
                    week_number=current_week,
                    lesson_number=lesson_num,
                    planned_date=day,
                    is_holiday_or_break=True,
                    break_label="HALF TERM",
                    sub_strand=None,
                    specific_learning_outcomes="",
                    learning_experiences="",
                    assessment_method="",
                )
            )
            next_week_after_break = current_week + 1
            continue

        unit = expanded_units[unit_idx]
        unit_idx += 1
        sub = unit["sub_strand"]

        outcomes = _outcome_for_lesson(
            sub,
            unit["lesson_in_sub_strand"],
            unit["total_in_sub_strand"],
        )
        experiences = (getattr(sub, "suggested_activities", "") or "").strip()
        assessment_val = _format_sub_strand_assessments(sub)

        entries_to_create.append(
            SchemeWeekEntry(
                scheme=scheme,
                week_number=current_week,
                lesson_number=lesson_num,
                planned_date=day,
                is_holiday_or_break=False,
                break_label="",
                sub_strand=sub,
                specific_learning_outcomes=outcomes,
                learning_experiences=experiences,
                assessment_method=assessment_val,
            )
        )

    created = SchemeWeekEntry.objects.bulk_create(entries_to_create)
    resource_cache = {}
    for entry in created:
        if entry.is_holiday_or_break or not entry.sub_strand_id:
            continue
        sub = entry.sub_strand
        sub_titles = _extract_sub_strand_resource_titles(sub)
        if sub_titles:
            entry_res_objs = []
            for r_title in sub_titles:
                cache_key = (scheme.area_id, r_title.lower())
                if cache_key not in resource_cache:
                    res_obj = (
                        ReferenceResource.objects.filter(
                            area=scheme.area, title__iexact=r_title
                        ).first()
                        or ReferenceResource.objects.create(
                            area=scheme.area,
                            sub_strand=sub,
                            title=r_title,
                        )
                    )
                    resource_cache[cache_key] = res_obj
                entry_res_objs.append(resource_cache[cache_key])
            entry.reference_resources.set(entry_res_objs)
    return created


def _normalize_entries_for_export(raw_entries, term_code=""):
    is_term_three = _is_term_three(term_code)
    current_week = 0
    next_week_after_break = None
    normalized = []

    for entry in raw_entries or []:
        is_break = bool(getattr(entry, "is_holiday_or_break", False))
        if is_break and is_term_three and _is_half_term_item(entry):
            continue

        raw_week = getattr(entry, "week_number", None)
        has_explicit_week = isinstance(raw_week, int) and raw_week > 0

        if is_break:
            break_week = raw_week if has_explicit_week else max(1, current_week + 1)
            current_week = break_week
            next_week_after_break = break_week + 1
            normalized.append((entry, break_week))
            continue

        if next_week_after_break is not None:
            current_week = (
                max(raw_week, next_week_after_break)
                if has_explicit_week
                else next_week_after_break
            )
            next_week_after_break = None
        elif has_explicit_week:
            current_week = max(raw_week, current_week)
        elif current_week == 0:
            current_week = 1

        normalized.append((entry, current_week))

    return normalized


def _set_cell_bg(cell, hex_color):
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shd)


def _set_cell_margins(cell, top=70, bottom=70, left=60, right=60):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [
        ("top", top),
        ("bottom", bottom),
        ("left", left),
        ("right", right),
    ]:
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def _set_table_borders(table, color="000000", sz="6"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def _prevent_row_split(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def _repeat_header(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def _build_learner_progress_docx_bytes(
    records,
    classroom=None,
    area=None,
    sub_strand=None,
    school_name="",
    custom_title="",
    teacher_name="",
    tsc_number="",
    academic_year="",
    term_code="",
    area_name="",
    grade_label="",
):
    document = docx.Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Inches(11.69)
    section.page_height = Inches(8.27)
    section.top_margin = Inches(0.45)
    section.bottom_margin = Inches(0.45)
    section.left_margin = Inches(0.45)
    section.right_margin = Inches(0.45)

    first_rec = records[0] if records else None
    resolved_classroom = classroom or getattr(first_rec, "classroom", None)
    resolved_area = area or getattr(first_rec, "area", None)
    resolved_sub = sub_strand or getattr(first_rec, "sub_strand", None)

    resolved_area_name = (
        (area_name or "").strip()
        or (getattr(resolved_area, "name", "") or "").strip()
        or "All Learning Areas"
    )
    resolved_grade = (
        (grade_label or "").strip()
        or (getattr(resolved_area, "grade_label", "") or "").strip()
        or (getattr(resolved_classroom, "name", "") or "").strip()
        or "................................."
    )
    resolved_sub_label = (
        _strip_curriculum_numbering(getattr(resolved_sub, "title", "") or "")
        if resolved_sub
        else "All Sub-Strands / Overall"
    )
    resolved_year = (
        str(academic_year or "").strip()
        or str(getattr(first_rec, "academic_year", "") or "")
        or str(timezone.localdate().year)
    )
    resolved_term = (
        (term_code or "").strip()
        or (getattr(first_rec, "term", "") or "").strip()
        or "T1"
    )
    term_roman = _format_roman_term(resolved_term)
    school_val = (school_name or "").strip() or "................................."
    teacher_val = (teacher_name or "").strip() or "................................."
    tsc_val = (tsc_number or "").strip() or "......................"
    heading_text = (custom_title or "").strip() or "LEARNER PROGRESS RECORD"

    tp = document.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(0)
    tp.paragraph_format.space_after = Pt(4)
    tr = tp.add_run(heading_text)
    tr.bold = True
    tr.font.size = Pt(12)
    tr.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    meta_rows = [
        ("Administrative Details", ""),
        ("School", school_val),
        ("Year", resolved_year),
        ("Term", f"Term {term_roman}"),
        ("Subject/Learning Area", resolved_area_name),
        ("Grade / Class", resolved_grade),
        ("Sub-Strand / Scope", resolved_sub_label),
        (
            "Teacher's Details",
            f"Name: {teacher_val}          TSC: {tsc_val}          Signature: ......................",
        ),
    ]
    meta_tbl = document.add_table(rows=len(meta_rows), cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(meta_tbl)
    meta_widths = [Inches(2.10), Inches(8.69)]
    for m_idx, (label_txt, val_txt) in enumerate(meta_rows):
        mrow = meta_tbl.rows[m_idx]
        _prevent_row_split(mrow)
        is_section_hdr = m_idx in (0, len(meta_rows) - 1)
        c0 = mrow.cells[0]
        c1 = mrow.cells[1]
        c0.width = meta_widths[0]
        c1.width = meta_widths[1]
        _set_cell_bg(c0, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_bg(c1, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_margins(c0, top=45, bottom=45, left=60, right=60)
        _set_cell_margins(c1, top=45, bottom=45, left=60, right=60)

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(label_txt)
        r0.bold = True
        r0.font.size = Pt(7.8)
        r0.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(val_txt)
        r1.bold = is_section_hdr
        r1.font.size = Pt(7.8)
        r1.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    sp = document.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)

    col_widths = [
        Inches(0.50),
        Inches(1.15),
        Inches(2.35),
        Inches(1.75),
        Inches(0.95),
        Inches(1.05),
        Inches(3.34),
    ]
    headers = [
        "No.",
        "Adm. No.",
        "Learner Name",
        "Performance Level",
        "Score (%)",
        "Assessed On",
        "Teacher's Comment",
    ]

    tbl = document.add_table(rows=1 + max(len(records), 1), cols=7)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)

    hdr_row = tbl.rows[0]
    _repeat_header(hdr_row)
    _prevent_row_split(hdr_row)
    for idx, text in enumerate(headers):
        cell = hdr_row.cells[idx]
        cell.width = col_widths[idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
        _set_cell_bg(cell, "FFFFFF")
        _set_cell_margins(cell, top=65, bottom=65, left=50, right=50)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(7.8)
        run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    if not records:
        empty_row = tbl.rows[1]
        _prevent_row_split(empty_row)
        merged = empty_row.cells[0].merge(empty_row.cells[6])
        _set_cell_bg(merged, "FFFFFF")
        _set_cell_margins(merged, top=80, bottom=80, left=70, right=70)
        pm = merged.paragraphs[0]
        pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rm = pm.add_run("No Learner Progress records found for the selected filters.")
        rm.font.size = Pt(8)
        rm.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    else:
        for row_idx, rec in enumerate(records, start=1):
            row = tbl.rows[row_idx]
            _prevent_row_split(row)

            student = getattr(rec, "student", None)
            adm_no = str(getattr(student, "admission_number", "") or "-")
            learner_name = _format_learner_full_name(student)
            rating_disp = _format_rating_label(getattr(rec, "rating_or_level", ""))
            score_raw = getattr(rec, "score_percent", None)
            score_disp = (
                f"{score_raw:g}"
                if isinstance(score_raw, (int, float))
                else (str(score_raw).strip() if score_raw not in (None, "") else "-")
            )
            assessed_disp = _format_date_dmy(getattr(rec, "assessed_on", "")) or "-"
            comment_disp = str(getattr(rec, "teacher_comment", "") or "").strip() or "-"

            values = [
                str(row_idx),
                adm_no,
                learner_name,
                rating_disp,
                score_disp,
                assessed_disp,
                comment_disp,
            ]

            for c_i, val in enumerate(values):
                cell = row.cells[c_i]
                cell.width = col_widths[c_i]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                _set_cell_bg(cell, "FFFFFF")
                _set_cell_margins(cell, top=60, bottom=60, left=50, right=50)

                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.08

                r = p.add_run(val)
                r.bold = c_i == 0
                r.font.size = Pt(7.6)
                r.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    buf = BytesIO()
    document.save(buf)
    buf.seek(0)
    return buf.getvalue()


def _build_records_of_work_docx_bytes(
    entries,
    school_name="",
    custom_title="",
    teacher_name="",
    tsc_number="",
    academic_year="",
    term_code="",
    area_name="",
    grade_label="",
):
    document = docx.Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Inches(11.69)
    section.page_height = Inches(8.27)
    section.top_margin = Inches(0.45)
    section.bottom_margin = Inches(0.45)
    section.left_margin = Inches(0.45)
    section.right_margin = Inches(0.45)

    first_entry = entries[0] if entries else None
    first_area = getattr(first_entry, "area", None) if first_entry else None
    first_classroom = getattr(first_entry, "classroom", None) if first_entry else None
    first_teacher = getattr(first_entry, "teacher", None) if first_entry else None
    first_user = getattr(first_teacher, "user", None) if first_teacher else None

    resolved_area_name = (
        (area_name or "").strip()
        or (getattr(first_area, "name", "") or "").strip()
        or "All Learning Areas"
    )
    resolved_grade = (
        (grade_label or "").strip()
        or (getattr(first_area, "grade_label", "") or "").strip()
        or (getattr(first_classroom, "name", "") or "").strip()
        or "................................."
    )
    resolved_year = (
        str(academic_year or "").strip()
        or str(getattr(first_entry, "academic_year", "") or "")
        or str(
            getattr(getattr(first_entry, "date_taught", None), "year", "")
            or timezone.localdate().year
        )
    )
    resolved_term = (
        (term_code or "").strip()
        or (getattr(first_entry, "term", "") or "").strip()
        or "T1"
    )
    term_roman = _format_roman_term(resolved_term)
    school_val = (school_name or "").strip() or "................................."
    teacher_val = (
        (teacher_name or "").strip()
        or (getattr(first_teacher, "name", "") or "").strip()
        or (getattr(first_user, "get_full_name", lambda: "")() if first_user else "")
        or "................................."
    )
    tsc_val = (
        (tsc_number or "").strip()
        or (getattr(first_teacher, "tsc_number", "") or "").strip()
        or "......................"
    )
    heading_text = (custom_title or "").strip() or "RECORD OF WORK COVERED"

    tp = document.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(0)
    tp.paragraph_format.space_after = Pt(4)
    tr = tp.add_run(heading_text)
    tr.bold = True
    tr.font.size = Pt(12)
    tr.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    meta_rows = [
        ("Administrative Details", ""),
        ("School", school_val),
        ("Year", resolved_year),
        ("Term", f"Term {term_roman}"),
        ("Subject/Learning Area", resolved_area_name),
        ("Grade / Class", resolved_grade),
        (
            "Teacher's Details",
            f"Name: {teacher_val}          TSC: {tsc_val}          Signature: ......................",
        ),
    ]
    meta_tbl = document.add_table(rows=len(meta_rows), cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(meta_tbl)
    meta_widths = [Inches(2.10), Inches(8.69)]
    for m_idx, (label_txt, val_txt) in enumerate(meta_rows):
        mrow = meta_tbl.rows[m_idx]
        _prevent_row_split(mrow)
        is_section_hdr = m_idx in (0, 6)
        c0 = mrow.cells[0]
        c1 = mrow.cells[1]
        c0.width = meta_widths[0]
        c1.width = meta_widths[1]
        _set_cell_bg(c0, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_bg(c1, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_margins(c0, top=45, bottom=45, left=60, right=60)
        _set_cell_margins(c1, top=45, bottom=45, left=60, right=60)

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(label_txt)
        r0.bold = True
        r0.font.size = Pt(7.8)
        r0.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(val_txt)
        r1.bold = is_section_hdr
        r1.font.size = Pt(7.8)
        r1.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    sp = document.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)

    col_widths = [
        Inches(0.55),
        Inches(0.95),
        Inches(1.30),
        Inches(1.50),
        Inches(2.45),
        Inches(1.25),
        Inches(1.79),
        Inches(1.00),
    ]
    headers = [
        "No.",
        "Date Taught",
        "Learning Area",
        "Sub-Strand",
        "Work Covered / Topic",
        "Status",
        "Remarks / Reflection",
        "Verification",
    ]

    tbl = document.add_table(rows=1 + max(len(entries), 1), cols=8)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)

    hdr_row = tbl.rows[0]
    _repeat_header(hdr_row)
    _prevent_row_split(hdr_row)
    for idx, text in enumerate(headers):
        cell = hdr_row.cells[idx]
        cell.width = col_widths[idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
        _set_cell_bg(cell, "FFFFFF")
        _set_cell_margins(cell, top=65, bottom=65, left=50, right=50)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(7.8)
        run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    if not entries:
        empty_row = tbl.rows[1]
        _prevent_row_split(empty_row)
        merged = empty_row.cells[0].merge(empty_row.cells[7])
        _set_cell_bg(merged, "FFFFFF")
        _set_cell_margins(merged, top=80, bottom=80, left=70, right=70)
        pm = merged.paragraphs[0]
        pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rm = pm.add_run("No Record of Work entries found for the selected filters.")
        rm.font.size = Pt(8)
        rm.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    else:
        for row_idx, entry in enumerate(entries, start=1):
            row = tbl.rows[row_idx]
            _prevent_row_split(row)

            entry_area = getattr(entry, "area", None)
            sub_title = _resolve_record_sub_strand_label(entry)
            status_label = (
                entry.get_status_display()
                if hasattr(entry, "get_status_display")
                else (getattr(entry, "status", "") or "")
            )
            verified_label = (
                "Verified"
                if (
                    getattr(entry, "approved_at", None)
                    or getattr(entry, "approved_by_id", None)
                )
                else "Pending"
            )

            values = [
                str(row_idx),
                _format_date_dmy(getattr(entry, "date_taught", "")),
                getattr(entry_area, "name", "") or resolved_area_name,
                sub_title,
                getattr(entry, "topic_or_work_done", "") or "",
                status_label,
                getattr(entry, "remarks", "") or "",
                verified_label,
            ]

            for c_i, val in enumerate(values):
                cell = row.cells[c_i]
                cell.width = col_widths[c_i]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                _set_cell_bg(cell, "FFFFFF")
                _set_cell_margins(cell, top=60, bottom=60, left=50, right=50)

                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.08

                r = p.add_run(val)
                r.bold = c_i == 0
                r.font.size = Pt(7.6)
                r.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    buf = BytesIO()
    document.save(buf)
    buf.seek(0)
    return buf.getvalue()


def _build_scheme_docx_bytes(scheme, school_name="", custom_title="", teacher_name=""):
    document = docx.Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Inches(11.69)
    section.page_height = Inches(8.27)
    section.top_margin = Inches(0.45)
    section.bottom_margin = Inches(0.45)
    section.left_margin = Inches(0.45)
    section.right_margin = Inches(0.45)

    area = scheme.area
    grade_label = getattr(area, "grade_label", "") or ""
    area_name = getattr(area, "name", "Learning Area") or "Learning Area"
    school_val = (school_name or "").strip() or "................................."
    teacher_val = (
        (teacher_name or "").strip()
        or (
            getattr(
                getattr(getattr(scheme, "teacher", None), "user", None),
                "get_full_name",
                lambda: "",
            )()
            if getattr(scheme, "teacher", None)
            else ""
        )
        or "................................."
    )
    term_roman = _format_roman_term(scheme.term)
    heading_text = (custom_title or "").strip() or "SCHEME OF WORK TEMPLATE"

    tp = document.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(0)
    tp.paragraph_format.space_after = Pt(4)
    tr = tp.add_run(heading_text)
    tr.bold = True
    tr.font.size = Pt(12)
    tr.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    meta_rows = [
        ("Administrative Details", ""),
        ("School", school_val),
        ("Year", str(scheme.academic_year)),
        ("Term", f"Term {term_roman}"),
        ("Subject/Learning Area", area_name),
        ("Grade", grade_label),
        (
            "Teacher's Details",
            f"Name: {teacher_val}          TSC: ......................          Gender: ......................",
        ),
    ]
    meta_tbl = document.add_table(rows=len(meta_rows), cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(meta_tbl)
    meta_widths = [Inches(2.10), Inches(8.69)]
    for m_idx, (label_txt, val_txt) in enumerate(meta_rows):
        mrow = meta_tbl.rows[m_idx]
        _prevent_row_split(mrow)
        is_section_hdr = m_idx in (0, 6)
        c0 = mrow.cells[0]
        c1 = mrow.cells[1]
        c0.width = meta_widths[0]
        c1.width = meta_widths[1]
        _set_cell_bg(c0, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_bg(c1, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_margins(c0, top=45, bottom=45, left=60, right=60)
        _set_cell_margins(c1, top=45, bottom=45, left=60, right=60)

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(label_txt)
        r0.bold = True
        r0.font.size = Pt(7.8)
        r0.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(val_txt)
        r1.bold = is_section_hdr
        r1.font.size = Pt(7.8)
        r1.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    sp = document.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)

    col_widths = [
        Inches(0.45),
        Inches(0.50),
        Inches(1.05),
        Inches(1.05),
        Inches(2.10),
        Inches(1.60),
        Inches(1.10),
        Inches(1.15),
        Inches(0.94),
        Inches(0.75),
    ]
    headers = [
        "Week",
        "Lesson",
        "Strand",
        "Sub Strand",
        "Lesson Learning Outcomes",
        "Learning Experiences",
        "Key Inquiry Questions(KIQ)",
        "Learning Resources",
        "Assessment",
        "Reflection",
    ]

    raw_entries = list(
        scheme.entries.select_related("sub_strand__strand")
        .prefetch_related("reference_resources", "sub_strand__resources")
        .order_by("week_number", "lesson_number", "id")
    )
    normalized_entries = _normalize_entries_for_export(
        raw_entries, term_code=scheme.term
    )

    tbl = document.add_table(rows=1 + len(normalized_entries), cols=10)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)

    hdr_row = tbl.rows[0]
    _repeat_header(hdr_row)
    _prevent_row_split(hdr_row)
    for idx, text in enumerate(headers):
        cell = hdr_row.cells[idx]
        cell.width = col_widths[idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
        _set_cell_bg(cell, "FFFFFF")
        _set_cell_margins(cell, top=65, bottom=65, left=50, right=50)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(7.8)
        run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    last_strand_title = ""
    for row_idx, (entry, week_num) in enumerate(normalized_entries, start=1):
        row = tbl.rows[row_idx]
        _prevent_row_split(row)

        if entry.is_holiday_or_break:
            first_cell = row.cells[0]
            first_cell.width = col_widths[0]
            _set_cell_bg(first_cell, "FEF9C3")
            _set_cell_margins(first_cell, top=80, bottom=80, left=50, right=50)
            p0 = first_cell.paragraphs[0]
            p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r0 = p0.add_run(str(week_num))
            r0.bold = True
            r0.font.size = Pt(8)
            r0.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

            merged = row.cells[1].merge(row.cells[9])
            _set_cell_bg(merged, "FEF9C3")
            _set_cell_margins(merged, top=80, bottom=80, left=70, right=70)
            pm = merged.paragraphs[0]
            pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
            rm = pm.add_run((entry.break_label or "HALF TERM").upper())
            rm.bold = True
            rm.font.size = Pt(8.5)
            rm.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
            continue

        sub = entry.sub_strand
        raw_strand = _strip_curriculum_numbering(
            getattr(getattr(sub, "strand", None), "title", "") or ""
        )
        strand_display = ""
        if raw_strand and raw_strand.lower() != last_strand_title.lower():
            strand_display = raw_strand.upper()
            last_strand_title = raw_strand

        sub_title = _strip_curriculum_numbering(getattr(sub, "title", "") or "")
        outcomes_text = (
            entry.specific_learning_outcomes
            or (getattr(sub, "learning_outcomes", "") if sub else "")
            or ""
        ).strip()
        exp_text = (
            entry.learning_experiences
            or (getattr(sub, "suggested_activities", "") if sub else "")
            or ""
        ).strip()
        kiq_text = (
            getattr(sub, "key_inquiry_questions", "") if sub else ""
        ).strip()
        res_list = (
            list(entry.reference_resources.all())
            if hasattr(entry, "reference_resources")
            else []
        )
        effective_resources = res_list or _extract_sub_strand_resource_titles(sub)
        res_text = _format_curriculum_resources(effective_resources)
        assess_text = (
            entry.assessment_method
            or _format_sub_strand_assessments(sub)
            or ""
        ).strip()
        refl_text = getattr(entry, "reflection", "") or ""

        values = [
            str(week_num),
            str(entry.lesson_number),
            strand_display,
            sub_title,
            outcomes_text,
            exp_text,
            kiq_text,
            res_text,
            assess_text,
            refl_text,
        ]

        for c_i, val in enumerate(values):
            cell = row.cells[c_i]
            cell.width = col_widths[c_i]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            _set_cell_bg(cell, "FFFFFF")
            _set_cell_margins(cell, top=60, bottom=60, left=50, right=50)

            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08

            r = p.add_run(val)
            r.bold = c_i in (0, 2)
            r.font.size = Pt(7.6)
            r.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    buf = BytesIO()
    document.save(buf)
    buf.seek(0)
    return buf.getvalue()


def _parse_lesson_steps(lesson_plan):
    s1 = (getattr(lesson_plan, "step_1", "") or "").strip()
    s2 = (getattr(lesson_plan, "step_2", "") or "").strip()
    s3 = (getattr(lesson_plan, "step_3", "") or "").strip()
    dev = (getattr(lesson_plan, "lesson_development", "") or "").strip()
    if not (s1 or s2 or s3) and dev:
        m1 = re.search(
            r"step\s*1\s*:\s*([\s\S]*?)(?=\n\s*step\s*2\s*:|$)", dev, re.I
        )
        m2 = re.search(
            r"step\s*2\s*:\s*([\s\S]*?)(?=\n\s*step\s*3\s*:|$)", dev, re.I
        )
        m3 = re.search(r"step\s*3\s*:\s*([\s\S]*?)$", dev, re.I)
        if m1 or m2 or m3:
            s1 = (m1.group(1) if m1 else "").strip()
            s2 = (m2.group(1) if m2 else "").strip()
            s3 = (m3.group(1) if m3 else "").strip()
        else:
            s1 = dev
    return s1, s2, s3


def _build_lesson_plan_docx_bytes(
    lesson_plan,
    school_name="",
    teacher_name="",
    tsc_number="",
    time_slot="",
):
    document = docx.Document()
    section = document.sections[0]
    section.top_margin = Inches(0.55)
    section.bottom_margin = Inches(0.55)
    section.left_margin = Inches(0.65)
    section.right_margin = Inches(0.65)

    classroom = getattr(lesson_plan, "classroom", None)
    sub_strand = getattr(lesson_plan, "sub_strand", None)
    strand = getattr(sub_strand, "strand", None) if sub_strand else None
    area = getattr(lesson_plan, "area", None) or getattr(strand, "area", None)

    teacher_obj = getattr(lesson_plan, "teacher", None)
    teacher_user = getattr(teacher_obj, "user", None) if teacher_obj else None

    school_val = (
        (school_name or "").strip()
        or (getattr(lesson_plan, "school_name", "") or "").strip()
        or "........................................"
    )
    date_val = _format_date_dmy(getattr(lesson_plan, "lesson_date", ""))
    learning_area_val = (getattr(area, "name", "") or "").strip() or "Learning Area"
    time_val = (
        (time_slot or "").strip()
        or (getattr(lesson_plan, "time_slot", "") or "").strip()
        or f"{getattr(lesson_plan, 'duration_minutes', 40)} mins"
    )
    year_val = str(
        getattr(lesson_plan, "academic_year", "")
        or getattr(getattr(lesson_plan, "lesson_date", None), "year", "")
        or timezone.localdate().year
    )
    grade_raw = (
        (getattr(lesson_plan, "grade_label", "") or "").strip()
        or (getattr(area, "grade_label", "") or "").strip()
        or (getattr(classroom, "name", "") or "").strip()
    )
    grade_val = _extract_grade_number(grade_raw)
    term_val = _format_term_word(getattr(lesson_plan, "term", "T1"))

    teacher_val = (
        (teacher_name or "").strip()
        or (getattr(lesson_plan, "teacher_name", "") or "").strip()
        or (getattr(teacher_obj, "name", "") or "").strip()
        or (
            getattr(teacher_user, "get_full_name", lambda: "")()
            if teacher_user
            else ""
        )
        or "........................................"
    )
    tsc_val = (
        (tsc_number or "").strip()
        or (getattr(lesson_plan, "tsc_number", "") or "").strip()
        or (getattr(teacher_obj, "tsc_number", "") or "").strip()
        or "...................."
    )

    boys = int(getattr(lesson_plan, "roll_boys", 0) or 0)
    girls = int(getattr(lesson_plan, "roll_girls", 0) or 0)
    if boys == 0 and girls == 0 and classroom:
        roster_qs = StudentProfile.objects.filter(classroom=classroom)
        if roster_qs.exists():
            boys = roster_qs.filter(gender__iexact="Male").count()
            girls = roster_qs.filter(gender__iexact="Female").count()
            if boys == 0 and girls == 0:
                boys = roster_qs.count()
    total_roll = boys + girls

    strand_val = (
        (getattr(lesson_plan, "strand_title", "") or "").strip()
        or _strip_curriculum_numbering(getattr(strand, "title", "") or "")
        or ""
    )
    sub_strand_val = (
        (getattr(lesson_plan, "sub_strand_title", "") or "").strip()
        or _strip_curriculum_numbering(getattr(sub_strand, "title", "") or "")
        or ""
    )
    outcomes_val = (
        (getattr(lesson_plan, "learning_objectives", "") or "").strip()
        or (getattr(sub_strand, "learning_outcomes", "") or "").strip()
    )
    kiq_val = (
        (getattr(lesson_plan, "key_inquiry_question", "") or "").strip()
        or (getattr(sub_strand, "key_inquiry_questions", "") or "").strip()
    )
    sub_res_titles = _extract_sub_strand_resource_titles(sub_strand)
    resources_val = (
        (getattr(lesson_plan, "learning_resources", "") or "").strip()
        or (getattr(lesson_plan, "resources_and_notes", "") or "").strip()
        or _format_curriculum_resources(sub_res_titles)
    )
    intro_val = (getattr(lesson_plan, "introduction", "") or "").strip()

    step1_val, step2_val, step3_val = _parse_lesson_steps(lesson_plan)

    conclusion_val = (getattr(lesson_plan, "conclusion", "") or "").strip()
    extended_val = (
        (getattr(lesson_plan, "extended_activity", "") or "").strip()
        or _format_sub_strand_non_formal(sub_strand)
    )
    reflection_val = (getattr(lesson_plan, "reflection", "") or "").strip()

    legacy_cr = (getattr(lesson_plan, "conclusion_and_reflection", "") or "").strip()
    if not conclusion_val and not extended_val and legacy_cr:
        ext_m = re.search(
            r"extended\s*activity\s*:\s*([\s\S]*?)$", legacy_cr, re.I
        )
        conc_m = re.search(
            r"conclusion\s*:\s*([\s\S]*?)(?=\n\s*extended\s*activity\s*:|$)",
            legacy_cr,
            re.I,
        )
        if conc_m or ext_m:
            conclusion_val = (conc_m.group(1) if conc_m else "").strip()
            extended_val = (ext_m.group(1) if ext_m else "").strip()
        else:
            conclusion_val = legacy_cr

    title_p = document.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(6)
    r_title = title_p.add_run("LESSON PLAN")
    r_title.bold = True
    r_title.font.size = Pt(13)
    r_title.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    tbl = document.add_table(rows=6, cols=4)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)
    col_widths = [Inches(1.80), Inches(1.80), Inches(1.80), Inches(1.80)]
    for row in tbl.rows:
        _prevent_row_split(row)
        for idx, w in enumerate(col_widths):
            row.cells[idx].width = w
            row.cells[idx].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_margins(row.cells[idx], top=55, bottom=55, left=90, right=90)

    def write_pair(p, lbl, val, bold_val=False, size=9.5):
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        rl = p.add_run(lbl)
        rl.bold = True
        rl.font.size = Pt(size)
        rl.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
        rv = p.add_run(val or "")
        rv.bold = bold_val
        rv.font.size = Pt(size)
        rv.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    r0 = tbl.cell(0, 0).merge(tbl.cell(0, 3))
    _set_cell_bg(r0, "E8EEF5")
    write_pair(r0.paragraphs[0], "Administrative Details", "")

    c1l = tbl.cell(1, 0).merge(tbl.cell(1, 1))
    c1r = tbl.cell(1, 2).merge(tbl.cell(1, 3))
    write_pair(c1l.paragraphs[0], "School: ", school_val)
    write_pair(c1r.paragraphs[0], "Date: ", date_val)

    c2l = tbl.cell(2, 0).merge(tbl.cell(2, 1))
    c2r = tbl.cell(2, 2).merge(tbl.cell(2, 3))
    write_pair(c2l.paragraphs[0], "Learning Area: ", learning_area_val)
    write_pair(c2r.paragraphs[0], "Time: ", time_val)

    c3l = tbl.cell(3, 0).merge(tbl.cell(3, 1))
    c3r = tbl.cell(3, 2).merge(tbl.cell(3, 3))
    write_pair(c3l.paragraphs[0], "Year: ", year_val)
    write_pair(c3r.paragraphs[0], "Grade: ", grade_val)

    c4 = tbl.cell(4, 0).merge(tbl.cell(4, 3))
    write_pair(c4.paragraphs[0], "Term: ", term_val)

    c5l = tbl.cell(5, 0).merge(tbl.cell(5, 1))
    c5r = tbl.cell(5, 2).merge(tbl.cell(5, 3))

    p_tl = c5l.paragraphs[0]
    write_pair(p_tl, "Teacher's Details", "")
    p_tn = c5l.add_paragraph()
    write_pair(p_tn, "Name: ", teacher_val)
    p_tt = c5l.add_paragraph()
    write_pair(p_tt, "TSC No: ", tsc_val)

    p_rl = c5r.paragraphs[0]
    write_pair(p_rl, "Roll", "")
    p_rb = c5r.add_paragraph()
    write_pair(p_rb, "Boys: ", str(boys))
    p_rg = c5r.add_paragraph()
    write_pair(p_rg, "Girls: ", str(girls))
    p_rt = c5r.add_paragraph()
    write_pair(p_rt, "Total: ", str(total_roll))

    def add_lp_section(heading, body, space_before=6):
        ph = document.add_paragraph()
        ph.paragraph_format.space_before = Pt(space_before)
        ph.paragraph_format.space_after = Pt(1)
        rh = ph.add_run(heading)
        rh.bold = True
        rh.font.size = Pt(10)
        rh.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

        pb = document.add_paragraph()
        pb.paragraph_format.space_before = Pt(0)
        pb.paragraph_format.space_after = Pt(2)
        rb = pb.add_run(body or "")
        rb.font.size = Pt(9.5)
        rb.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    add_lp_section("Strand:", strand_val, space_before=8)
    add_lp_section("Sub- strand:", sub_strand_val, space_before=4)
    add_lp_section("Lesson learning outcomes:", outcomes_val, space_before=4)
    add_lp_section("Key Inquiry Question:", kiq_val, space_before=4)
    add_lp_section("Learning Resources:", resources_val, space_before=4)
    add_lp_section("Introduction", intro_val, space_before=6)

    pdev = document.add_paragraph()
    pdev.paragraph_format.space_before = Pt(6)
    pdev.paragraph_format.space_after = Pt(2)
    rdev = pdev.add_run("Lesson Development:")
    rdev.bold = True
    rdev.font.size = Pt(10)
    rdev.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    for step_lbl, step_txt in [
        ("Step1:", step1_val),
        ("Step 2:", step2_val),
        ("Step 3:", step3_val),
    ]:
        psh = document.add_paragraph()
        psh.paragraph_format.space_before = Pt(2)
        psh.paragraph_format.space_after = Pt(1)
        rsh = psh.add_run(step_lbl)
        rsh.bold = True
        rsh.font.size = Pt(9.5)
        rsh.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

        psb = document.add_paragraph()
        psb.paragraph_format.space_before = Pt(0)
        psb.paragraph_format.space_after = Pt(2)
        rsb = psb.add_run(step_txt or "")
        rsb.font.size = Pt(9.5)
        rsb.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    add_lp_section("Conclusion", conclusion_val, space_before=6)
    add_lp_section("Extended Activity", extended_val, space_before=4)
    add_lp_section("Reflection", reflection_val, space_before=4)

    buf = BytesIO()
    document.save(buf)
    buf.seek(0)
    return buf.getvalue()


class LessonPlanDocxExportView(APIView):
    """Exports a saved Lesson Plan as a Word (.docx) document matching CBC layout."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        if not HAS_DOCX:
            return Response(
                {
                    "detail": "python-docx is not installed on the server. Install python-docx to export .docx files."
                },
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        lesson_plan = get_object_or_404(
            LessonPlan.objects.select_related(
                "teacher__user", "classroom", "area", "sub_strand__strand"
            ).prefetch_related("sub_strand__resources"),
            pk=pk,
        )
        qp = request.query_params
        docx_bytes = _build_lesson_plan_docx_bytes(
            lesson_plan,
            school_name=qp.get("school_name", ""),
            teacher_name=qp.get("teacher_name", ""),
            tsc_number=qp.get("tsc_number", ""),
            time_slot=qp.get("time_slot", ""),
        )

        topic_slug = re.sub(
            r"[^a-z0-9]+",
            "-",
            (
                lesson_plan.sub_strand_title
                or (lesson_plan.sub_strand.title if lesson_plan.sub_strand else "")
                or "lesson-plan"
            ).lower(),
        ).strip("-")
        filename = f"{topic_slug or 'lesson-plan'}.docx"

        response = HttpResponse(
            docx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class SchemeOfWorkDocxExportView(APIView):
    """Exports a generated Scheme of Work as a Word (.docx) document matching template layout."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        if not HAS_DOCX:
            return Response(
                {
                    "detail": "python-docx is not installed on the server. Install python-docx to export .docx files."
                },
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )
        scheme = get_object_or_404(
            SchemeOfWork.objects.select_related(
                "area", "classroom", "teacher__user"
            ).prefetch_related(
                "entries__sub_strand__strand",
                "entries__sub_strand__resources",
                "entries__reference_resources",
            ),
            pk=pk,
        )
        school_name = request.query_params.get("school_name", "")
        custom_title = request.query_params.get("title", "")
        teacher_name = request.query_params.get("teacher_name", "")

        docx_bytes = _build_scheme_docx_bytes(
            scheme,
            school_name=school_name,
            custom_title=custom_title,
            teacher_name=teacher_name,
        )
        safe_slug = re.sub(
            r"[^a-z0-9]+",
            "-",
            f"{scheme.area.grade_label}-{scheme.area.name}-{scheme.term}-{scheme.academic_year}".lower(),
        ).strip("-")
        filename = f"{safe_slug or 'scheme-of-work'}.docx"

        response = HttpResponse(
            docx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class RecordOfWorkDocxExportView(APIView):
    """Exports filtered Record of Work entries as a Word (.docx) document."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not HAS_DOCX:
            return Response(
                {
                    "detail": "python-docx is not installed on the server. Install python-docx to export .docx files."
                },
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        base_qs = RecordOfWorkEntry.objects.select_related(
            "teacher__user", "classroom", "area", "sub_strand"
        )
        teacher = _get_teacher(request.user)
        if teacher and not request.user.is_staff:
            base_qs = base_qs.filter(Q(teacher=teacher) | Q(teacher__isnull=True))

        qs = _apply_record_of_work_filters(base_qs, request.query_params)
        entries = list(qs.order_by("date_taught", "id"))

        qp = request.query_params
        academic_year = (qp.get("academic_year") or qp.get("year") or "").strip()
        term_code = (qp.get("term") or "").strip()

        docx_bytes = _build_records_of_work_docx_bytes(
            entries,
            school_name=qp.get("school_name", ""),
            custom_title=qp.get("title", "") or "RECORD OF WORK COVERED",
            teacher_name=qp.get("teacher_name", ""),
            tsc_number=qp.get("tsc_number", ""),
            academic_year=academic_year,
            term_code=term_code or "T1",
            area_name=qp.get("area_name", ""),
            grade_label=qp.get("grade_label", ""),
        )

        slug_parts = ["records-of-work"]
        area_id = qp.get("area")
        classroom_id = qp.get("classroom")
        if area_id:
            slug_parts.append(f"area-{area_id}")
        if classroom_id:
            slug_parts.append(f"class-{classroom_id}")
        if academic_year:
            slug_parts.append(str(academic_year))
        if term_code:
            slug_parts.append(term_code.lower())
        filename = f"{'-'.join(slug_parts)}.docx"

        response = HttpResponse(
            docx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class TeacherCurriculumCatalogView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        year = request.query_params.get("year")
        term = request.query_params.get("term")
        level = request.query_params.get("level")
        grade = request.query_params.get("grade")

        areas_qs = CurriculumArea.objects.prefetch_related(
            "strands__sub_strands__resources", "resources"
        )
        if level and level != "ALL":
            areas_qs = areas_qs.filter(level_label__iexact=level)
        if grade and grade != "ALL":
            areas_qs = areas_qs.filter(grade_label__iexact=grade)

        cal_qs = SchoolCalendarEvent.objects.all()
        if year:
            cal_qs = cal_qs.filter(academic_year=year)
        if term and term != "ALL":
            cal_qs = _filter_term_queryset(cal_qs, term, field_name="term")

        classrooms_qs = Classroom.objects.order_by("id")

        return Response(
            {
                "classrooms": [{"id": c.id, "name": c.name} for c in classrooms_qs],
                "curriculum_areas": CurriculumAreaSerializer(areas_qs, many=True).data,
                "calendar_events": SchoolCalendarEventSerializer(cal_qs, many=True).data,
            }
        )


class SchemeOfWorkListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SchemeOfWorkSerializer

    def get_queryset(self):
        qs = SchemeOfWork.objects.select_related(
            "teacher__user", "classroom", "area"
        ).prefetch_related(
            "entries__sub_strand__strand",
            "entries__sub_strand__resources",
            "entries__reference_resources",
        )
        teacher = _get_teacher(self.request.user)
        if teacher and not self.request.user.is_staff:
            qs = qs.filter(Q(teacher=teacher) | Q(teacher__isnull=True))
        classroom_id = self.request.query_params.get("classroom")
        if classroom_id not in (None, "", "null", "undefined"):
            try:
                qs = qs.filter(classroom_id=int(classroom_id))
            except (TypeError, ValueError):
                pass
        area_id = self.request.query_params.get("area")
        if area_id not in (None, "", "null", "undefined"):
            try:
                qs = qs.filter(area_id=int(area_id))
            except (TypeError, ValueError):
                pass
        academic_year = (
            self.request.query_params.get("academic_year")
            or self.request.query_params.get("year")
            or ""
        ).strip()
        if academic_year:
            try:
                qs = qs.filter(academic_year=int(academic_year))
            except (TypeError, ValueError):
                pass
        term = (self.request.query_params.get("term") or "").strip()
        if term:
            qs = _filter_term_queryset(qs, term, field_name="term")
        return qs.order_by("-id")

    def _prepare_payload_with_area(self, request):
        classroom_id = request.data.get("classroom")
        classroom = (
            Classroom.objects.filter(pk=classroom_id).first()
            if classroom_id not in (None, "", "null", "undefined")
            else None
        )
        resolved_area = _resolve_area(
            area_id=request.data.get("area"),
            area_name=request.data.get("area_name", ""),
            grade_label=request.data.get("grade_label", ""),
            classroom=classroom,
            allow_create=True,
        )
        data = (
            request.data.copy()
            if hasattr(request.data, "copy")
            else dict(request.data)
        )
        if resolved_area:
            data["area"] = resolved_area.id
        if "term" in data and data.get("term"):
            data["term"] = _canonical_term_code(data.get("term"))
        return data, resolved_area

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        teacher = _get_teacher(request.user)
        if not teacher and not request.user.is_staff:
            raise PermissionDenied(
                "Authenticated user does not have a Teacher profile."
            )

        prepared_data, resolved_area = self._prepare_payload_with_area(request)
        serializer = self.get_serializer(data=prepared_data)
        serializer.is_valid(raise_exception=True)

        area = serializer.validated_data.get("area") or resolved_area
        canonical_term = _canonical_term_code(
            serializer.validated_data.get("term") or prepared_data.get("term")
        )
        scheme = serializer.save(
            teacher=teacher,
            area=area,
            term=canonical_term,
        )
        scheme.entries.all().delete()

        events_qs = SchoolCalendarEvent.objects.filter(
            academic_year=scheme.academic_year
        )
        events_qs = _filter_term_queryset(events_qs, scheme.term, field_name="term")
        _build_scheme_entries(scheme, list(events_qs))

        scheme_refreshed = (
            SchemeOfWork.objects.select_related("teacher__user", "classroom", "area")
            .prefetch_related(
                "entries__sub_strand__strand",
                "entries__sub_strand__resources",
                "entries__reference_resources",
            )
            .get(pk=scheme.pk)
        )
        output_serializer = self.get_serializer(scheme_refreshed)
        headers = self.get_success_headers(output_serializer.data)
        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )


class SchemeOfWorkDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SchemeOfWorkSerializer
    queryset = SchemeOfWork.objects.prefetch_related(
        "entries__sub_strand__strand",
        "entries__sub_strand__resources",
        "entries__reference_resources",
    )


class SchemeWeekEntryUpdateView(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SchemeWeekEntrySerializer
    queryset = SchemeWeekEntry.objects.all()


class LessonPlanListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LessonPlanSerializer

    def get_queryset(self):
        qs = LessonPlan.objects.select_related(
            "teacher__user", "classroom", "area", "sub_strand__strand"
        ).prefetch_related("sub_strand__resources")
        teacher = _get_teacher(self.request.user)
        if teacher and not self.request.user.is_staff:
            qs = qs.filter(Q(teacher=teacher) | Q(teacher__isnull=True))
        classroom_id = self.request.query_params.get("classroom")
        if classroom_id not in (None, "", "null", "undefined"):
            try:
                qs = qs.filter(classroom_id=int(classroom_id))
            except (TypeError, ValueError):
                pass
        area_id = self.request.query_params.get("area")
        if area_id not in (None, "", "null", "undefined"):
            try:
                qs = qs.filter(area_id=int(area_id))
            except (TypeError, ValueError):
                pass
        return qs.order_by("-id")

    def create(self, request, *args, **kwargs):
        data = (
            request.data.copy()
            if hasattr(request.data, "copy")
            else dict(request.data)
        )
        raw_sub_id = data.get("sub_strand")
        if raw_sub_id not in (None, "", "null", "undefined"):
            try:
                if not CurriculumSubStrand.objects.filter(pk=int(raw_sub_id)).exists():
                    data.pop("sub_strand", None)
            except (TypeError, ValueError):
                data.pop("sub_strand", None)

        raw_entry_id = data.get("scheme_entry")
        if raw_entry_id not in (None, "", "null", "undefined"):
            try:
                if not SchemeWeekEntry.objects.filter(pk=int(raw_entry_id)).exists():
                    data.pop("scheme_entry", None)
            except (TypeError, ValueError):
                data.pop("scheme_entry", None)

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer, raw_request_data=data)

        output_serializer = self.get_serializer(serializer.instance)
        headers = self.get_success_headers(output_serializer.data)
        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )

    def perform_create(self, serializer, raw_request_data=None):
        req_data = raw_request_data if raw_request_data is not None else self.request.data
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied(
                "Authenticated user does not have a Teacher profile."
            )

        classroom = serializer.validated_data.get("classroom")
        entry = serializer.validated_data.get("scheme_entry")
        if (
            not entry
            and req_data.get("scheme_entry") not in (None, "", "null", "undefined")
        ):
            try:
                entry = SchemeWeekEntry.objects.filter(
                    pk=int(req_data.get("scheme_entry"))
                ).first()
            except (TypeError, ValueError):
                entry = None

        area = serializer.validated_data.get("area") or _resolve_area(
            area_id=req_data.get("area"),
            area_name=req_data.get("area_name", ""),
            grade_label=req_data.get("grade_label", ""),
            classroom=classroom,
            allow_create=False,
        )
        sub_strand = _resolve_sub_strand_from_curriculum(
            req_data,
            area,
            entry=entry,
            serializer_sub=serializer.validated_data.get("sub_strand"),
        )
        if not area and sub_strand and getattr(sub_strand, "strand", None):
            area = getattr(sub_strand.strand, "area", None)

        topic_title = (
            serializer.validated_data.get("sub_strand_title")
            or _strip_curriculum_numbering(getattr(sub_strand, "title", "") or "")
            or ""
        ).strip()
        strand_title = (
            serializer.validated_data.get("strand_title")
            or _strip_curriculum_numbering(
                getattr(getattr(sub_strand, "strand", None), "title", "") or ""
            )
            or ""
        ).strip()

        objectives_val = (
            serializer.validated_data.get("learning_objectives")
            or (entry.specific_learning_outcomes if entry else "")
            or (getattr(sub_strand, "learning_outcomes", "") if sub_strand else "")
            or ""
        ).strip()

        step_1 = (serializer.validated_data.get("step_1") or "").strip()
        step_2 = (serializer.validated_data.get("step_2") or "").strip()
        step_3 = (serializer.validated_data.get("step_3") or "").strip()
        dev_raw = (serializer.validated_data.get("lesson_development") or "").strip()
        if not dev_raw and (step_1 or step_2 or step_3):
            dev_raw = (
                f"Step 1:\n{step_1}\n\n"
                f"Step 2:\n{step_2}\n\n"
                f"Step 3:\n{step_3}"
            )

        conclusion = (serializer.validated_data.get("conclusion") or "").strip()
        extended_activity = (
            serializer.validated_data.get("extended_activity") or ""
        ).strip()
        if not extended_activity and sub_strand:
            extended_activity = _format_sub_strand_non_formal(sub_strand)

        combined_cr = (
            serializer.validated_data.get("conclusion_and_reflection") or ""
        ).strip()
        if not combined_cr and (conclusion or extended_activity):
            combined_cr = (
                f"Conclusion:\n{conclusion}\n\n"
                f"Extended Activity:\n{extended_activity}"
            )

        sub_res_titles = _extract_sub_strand_resource_titles(sub_strand)
        resources_val = (
            serializer.validated_data.get("learning_resources")
            or serializer.validated_data.get("resources_and_notes")
            or _format_curriculum_resources(sub_res_titles)
            or ""
        ).strip()

        instance = serializer.save(
            teacher=teacher,
            classroom=classroom,
            area=area,
            sub_strand=sub_strand,
            strand_title=strand_title,
            sub_strand_title=topic_title,
            learning_objectives=objectives_val,
            learning_resources=resources_val,
            resources_and_notes=resources_val,
            lesson_development=dev_raw,
            extended_activity=extended_activity,
            conclusion_and_reflection=combined_cr,
        )
        serializer.instance = instance


class LessonPlanDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LessonPlanSerializer
    queryset = LessonPlan.objects.select_related(
        "teacher__user", "classroom", "area", "sub_strand__strand"
    ).prefetch_related("sub_strand__resources")


class LessonPlanAIDraftView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        classroom_id = request.data.get("classroom")
        area_id = request.data.get("area")
        area_name_input = str(request.data.get("area_name") or "").strip()
        grade_label_input = str(request.data.get("grade_label") or "").strip()
        duration = int(request.data.get("duration_minutes") or 40)
        school_name = str(request.data.get("school_name") or "").strip()
        lesson_date = str(request.data.get("lesson_date") or "").strip()
        time_slot = str(request.data.get("time_slot") or "").strip()
        academic_year = request.data.get("academic_year") or timezone.localdate().year
        term = _canonical_term_code(str(request.data.get("term") or "T1").strip())
        teacher_name = str(request.data.get("teacher_name") or "").strip()
        tsc_number = str(request.data.get("tsc_number") or "").strip()
        roll_boys = int(request.data.get("roll_boys") or 0)
        roll_girls = int(request.data.get("roll_girls") or 0)

        classroom = (
            Classroom.objects.filter(pk=classroom_id).first()
            if classroom_id
            else None
        )
        area = _resolve_area(
            area_id=area_id,
            area_name=area_name_input,
            grade_label=grade_label_input,
            classroom=classroom,
            allow_create=False,
        )
        sub_strand = _resolve_sub_strand_from_curriculum(request.data, area)
        if not sub_strand and area:
            sub_strand = (
                CurriculumSubStrand.objects.select_related("strand", "strand__area")
                .prefetch_related("resources")
                .filter(strand__area=area)
                .order_by("strand__order", "strand__id", "order", "id")
                .first()
            )
        if not area and sub_strand and sub_strand.strand_id:
            area = sub_strand.strand.area

        effective_area_name = area.name if area else area_name_input
        effective_grade = area.grade_label if area else grade_label_input

        result = generate_lesson_plan_draft(
            sub_strand_title=sub_strand.title if sub_strand else "",
            strand_title=(
                sub_strand.strand.title
                if sub_strand and sub_strand.strand_id
                else ""
            ),
            area_name=effective_area_name,
            grade_label=effective_grade,
            class_name=classroom.name if classroom else "",
            learning_outcomes=sub_strand.learning_outcomes if sub_strand else "",
            key_inquiry_questions=(
                sub_strand.key_inquiry_questions if sub_strand else ""
            ),
            suggested_activities=(
                sub_strand.suggested_activities if sub_strand else ""
            ),
            duration_minutes=duration,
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

        if isinstance(result, dict) and sub_strand:
            draft = result.get("draft")
            if isinstance(draft, dict):
                sub_res_titles = _extract_sub_strand_resource_titles(sub_strand)
                if not draft.get("learning_resources") and sub_res_titles:
                    draft["learning_resources"] = _format_curriculum_resources(
                        sub_res_titles
                    )
                non_formal = _format_sub_strand_non_formal(sub_strand)
                if non_formal:
                    existing_ext = str(draft.get("extended_activity") or "").strip()
                    draft["extended_activity"] = (
                        f"{existing_ext}\nNon-formal activity:\n{non_formal}".strip()
                        if existing_ext
                        else f"Non-formal activity:\n{non_formal}"
                    )

        return Response(result, status=status.HTTP_200_OK)


class RecordOfWorkListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RecordOfWorkEntrySerializer

    def get_queryset(self):
        qs = RecordOfWorkEntry.objects.select_related(
            "teacher__user", "classroom", "area", "sub_strand"
        )
        teacher = _get_teacher(self.request.user)
        if teacher and not self.request.user.is_staff:
            qs = qs.filter(Q(teacher=teacher) | Q(teacher__isnull=True))
        qs = _apply_record_of_work_filters(qs, self.request.query_params)
        return qs.order_by("-id")

    def create(self, request, *args, **kwargs):
        data = (
            request.data.copy()
            if hasattr(request.data, "copy")
            else dict(request.data)
        )
        raw_sub_id = data.get("sub_strand")
        if raw_sub_id not in (None, "", "null", "undefined"):
            try:
                if not CurriculumSubStrand.objects.filter(pk=int(raw_sub_id)).exists():
                    data.pop("sub_strand", None)
            except (TypeError, ValueError):
                data.pop("sub_strand", None)

        raw_entry_id = data.get("scheme_entry")
        if raw_entry_id not in (None, "", "null", "undefined"):
            try:
                if not SchemeWeekEntry.objects.filter(pk=int(raw_entry_id)).exists():
                    data.pop("scheme_entry", None)
            except (TypeError, ValueError):
                data.pop("scheme_entry", None)

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer, raw_request_data=data)

        output_serializer = self.get_serializer(serializer.instance)
        headers = self.get_success_headers(output_serializer.data)
        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )

    def perform_create(self, serializer, raw_request_data=None):
        req_data = raw_request_data if raw_request_data is not None else self.request.data
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied(
                "Authenticated user does not have a Teacher profile."
            )

        classroom = serializer.validated_data.get("classroom")
        area = serializer.validated_data.get("area") or _resolve_area(
            area_id=req_data.get("area"),
            area_name=req_data.get("area_name", ""),
            grade_label=req_data.get("grade_label", ""),
            classroom=classroom,
            allow_create=False,
        )
        if area:
            _seed_kicd_area_if_empty(area)

        topic_val = (
            serializer.validated_data.get("topic_or_work_done")
            or req_data.get("topic")
            or req_data.get("sub_strand_title")
            or ""
        ).strip()

        sub_strand = _resolve_sub_strand_from_curriculum(
            req_data,
            area,
            serializer_sub=serializer.validated_data.get("sub_strand"),
        )
        if not sub_strand and area and topic_val:
            sub_strand = _resolve_sub_strand_from_curriculum(
                {"sub_strand_title": topic_val},
                area,
            )
        if not area and sub_strand and getattr(sub_strand, "strand", None):
            area = getattr(sub_strand.strand, "area", None)

        resolved_topic = (
            topic_val
            or (sub_strand.title if sub_strand else "")
            or ""
        ).strip()

        date_taught = serializer.validated_data.get("date_taught") or timezone.localdate()
        year_val = int(
            req_data.get("academic_year")
            or serializer.validated_data.get("academic_year")
            or date_taught.year
        )
        term_val = _canonical_term_code(
            str(
                req_data.get("term")
                or serializer.validated_data.get("term")
                or "T1"
            ).strip()
        )

        instance = serializer.save(
            teacher=teacher,
            area=area,
            sub_strand=sub_strand,
            academic_year=year_val,
            term=term_val,
            topic_or_work_done=resolved_topic,
        )
        serializer.instance = instance


class RecordOfWorkDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RecordOfWorkEntrySerializer
    queryset = RecordOfWorkEntry.objects.select_related(
        "teacher__user", "classroom", "area", "sub_strand"
    )


class LearnerProgressBulkView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        classroom_id = request.query_params.get("classroom")
        area_id = request.query_params.get("area")
        sub_strand_id = request.query_params.get("sub_strand")
        term = request.query_params.get("term", "T1")
        year = request.query_params.get("year", timezone.localdate().year)

        students = (
            StudentProfile.objects.select_related("user", "classroom")
            .filter(classroom_id=classroom_id)
            .order_by("admission_number")
            if classroom_id
            else StudentProfile.objects.none()
        )

        existing_qs = LearnerProgressRecord.objects.filter(
            classroom_id=classroom_id,
            academic_year=year,
        )
        existing_qs = _filter_term_queryset(existing_qs, term, field_name="term")
        if area_id:
            existing_qs = existing_qs.filter(area_id=area_id)
        if sub_strand_id:
            existing_qs = existing_qs.filter(sub_strand_id=sub_strand_id)
        else:
            existing_qs = existing_qs.filter(sub_strand__isnull=True)

        existing_map = {rec.student_id: rec for rec in existing_qs}

        roster = []
        for st in students:
            rec = existing_map.get(st.id)
            roster.append(
                {
                    "student_id": st.id,
                    "student_name": _format_learner_full_name(st),
                    "admission_number": st.admission_number,
                    "gender": getattr(st, "gender", "") or "",
                    "rating_or_level": rec.rating_or_level if rec else "ME",
                    "score_percent": (
                        str(rec.score_percent)
                        if rec and rec.score_percent is not None
                        else ""
                    ),
                    "teacher_comment": rec.teacher_comment if rec else "",
                }
            )

        return Response({"roster": roster})

    @transaction.atomic
    def post(self, request):
        teacher = _get_teacher(request.user)
        if not teacher and not request.user.is_staff:
            raise PermissionDenied(
                "Authenticated user does not have a Teacher profile."
            )

        classroom_id = request.data.get("classroom")
        area_id = request.data.get("area")
        area_name = request.data.get("area_name", "")
        grade_label = request.data.get("grade_label", "")
        sub_strand_id = request.data.get("sub_strand") or None
        term = _canonical_term_code(request.data.get("term", "T1"))
        academic_year = int(
            request.data.get("academic_year") or timezone.localdate().year
        )
        records = request.data.get("records", [])

        if not classroom_id or (not area_id and not area_name):
            return Response(
                {"detail": "classroom and area (or area_name) are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        classroom = get_object_or_404(Classroom, pk=classroom_id)
        area = _resolve_area(
            area_id=area_id,
            area_name=area_name,
            grade_label=grade_label,
            classroom=classroom,
            allow_create=False,
        )
        if not area:
            return Response(
                {"detail": "Could not resolve learning area."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        sub_strand = (
            get_object_or_404(CurriculumSubStrand, pk=sub_strand_id)
            if sub_strand_id
            else None
        )

        saved = []
        for item in records:
            student = get_object_or_404(StudentProfile, pk=item["student_id"])
            score_raw = item.get("score_percent")
            score_val = (
                None if score_raw in (None, "") else round(float(score_raw), 2)
            )
            defaults = {
                "rating_or_level": (item.get("rating_or_level") or "ME").strip(),
                "score_percent": score_val,
                "teacher_comment": (item.get("teacher_comment") or "").strip(),
                "assessed_on": timezone.localdate(),
            }

            obj, _ = LearnerProgressRecord.objects.update_or_create(
                student=student,
                classroom=classroom,
                area=area,
                sub_strand=sub_strand,
                term=term,
                academic_year=academic_year,
                defaults=defaults,
            )
            saved.append(obj)

        return Response(
            {
                "saved_count": len(saved),
                "records": LearnerProgressRecordSerializer(saved, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LearnerProgressDocxExportView(APIView):
    """Exports filtered Learner Progress records as a Word (.docx) document."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not HAS_DOCX:
            return Response(
                {
                    "detail": "python-docx is not installed on the server. Install python-docx to export .docx files."
                },
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        qp = request.query_params
        classroom_id = qp.get("classroom")
        area_id = qp.get("area")
        sub_strand_id = qp.get("sub_strand")
        term = _canonical_term_code((qp.get("term") or "T1").strip())
        year_raw = (qp.get("academic_year") or qp.get("year") or "").strip()

        classroom = (
            Classroom.objects.filter(pk=int(classroom_id)).first()
            if classroom_id not in (None, "", "null", "undefined")
            else None
        )
        area = (
            CurriculumArea.objects.filter(pk=int(area_id)).first()
            if area_id not in (None, "", "null", "undefined")
            else None
        )
        sub_strand = (
            CurriculumSubStrand.objects.select_related("strand__area")
            .filter(pk=int(sub_strand_id))
            .first()
            if sub_strand_id not in (None, "", "null", "undefined")
            else None
        )

        qs = LearnerProgressRecord.objects.select_related(
            "student__user", "classroom", "area", "sub_strand__strand"
        )
        if classroom_id not in (None, "", "null", "undefined"):
            try:
                qs = qs.filter(classroom_id=int(classroom_id))
            except (TypeError, ValueError):
                pass
        if area_id not in (None, "", "null", "undefined"):
            try:
                qs = qs.filter(area_id=int(area_id))
            except (TypeError, ValueError):
                pass
        if sub_strand_id not in (None, "", "null", "undefined"):
            try:
                qs = qs.filter(sub_strand_id=int(sub_strand_id))
            except (TypeError, ValueError):
                pass
        elif sub_strand_id == "":
            qs = qs.filter(sub_strand__isnull=True)

        if term:
            qs = _filter_term_queryset(qs, term, field_name="term")
        if year_raw:
            try:
                qs = qs.filter(academic_year=int(year_raw))
            except (TypeError, ValueError):
                pass

        records = list(
            qs.order_by("student__admission_number", "student_id", "id")
        )

        docx_bytes = _build_learner_progress_docx_bytes(
            records,
            classroom=classroom,
            area=area,
            sub_strand=sub_strand,
            school_name=qp.get("school_name", ""),
            custom_title=qp.get("title", "") or "LEARNER PROGRESS RECORD",
            teacher_name=qp.get("teacher_name", ""),
            tsc_number=qp.get("tsc_number", ""),
            academic_year=year_raw or str(timezone.localdate().year),
            term_code=term,
            area_name=qp.get("area_name", ""),
            grade_label=qp.get("grade_label", ""),
        )

        slug_parts = ["learner-progress"]
        if area_id:
            slug_parts.append(f"area-{area_id}")
        if classroom_id:
            slug_parts.append(f"class-{classroom_id}")
        if year_raw:
            slug_parts.append(year_raw)
        if term:
            slug_parts.append(term.lower())
        filename = f"{'-'.join(slug_parts)}.docx"

        response = HttpResponse(
            docx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response