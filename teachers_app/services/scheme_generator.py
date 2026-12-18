import re
from datetime import date, timedelta
from typing import Iterable

from django.core.exceptions import ValidationError
from django.db import transaction

from teachers_app.models import (
    CurriculumSubStrand,
    ReferenceResource,
    SchemeOfWork,
    SchemeWeekEntry,
    SchoolCalendarEvent,
    format_ksa_learning_outcomes,
)
from teachers_app.services.lesson_designer import DesignError, design_lessons

WEEKS_PER_TERM = {"Term 1": 13, "Term 2": 13, "Term 3": 9}
TERM_ORDER = ["Term 1", "Term 2", "Term 3"]


def _blocked_dates(start_date: date, end_date: date) -> set[date]:
    blocked: set[date] = set()
    events = SchoolCalendarEvent.objects.filter(
        blocks_teaching=True,
        start_date__lte=end_date,
        end_date__gte=start_date,
    )
    for ev in events:
        cur = max(start_date, ev.start_date)
        last = min(end_date, ev.end_date)
        while cur <= last:
            blocked.add(cur)
            cur += timedelta(days=1)
    return blocked


def _iter_teaching_days(
    start_date: date, end_date: date, blocked: set[date]
) -> Iterable[date]:
    cur = start_date
    while cur <= end_date:
        # Monday (0) through Friday (4)
        if cur.weekday() < 5 and cur not in blocked:
            yield cur
        cur += timedelta(days=1)


def _week_monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def half_term_breaks(scheme: SchemeOfWork) -> list[tuple[int, str]]:
    """(calendar week number, label) for each half term inside the scheme dates."""
    events = SchoolCalendarEvent.objects.filter(
        event_type="HALF_TERM",
        start_date__lte=scheme.end_date,
        end_date__gte=scheme.start_date,
    )
    first = _week_monday(scheme.start_date)
    breaks = []
    for ev in events:
        monday = _week_monday(ev.start_date)
        following = monday + timedelta(days=7)
        # A break starting mid-week belongs to the full week that follows it
        if ev.start_date.weekday() and following + timedelta(days=4) <= ev.end_date:
            monday = following
        label = f"HALF TERM ({ev.start_date:%d %b} - {ev.end_date:%d %b})"
        breaks.append(((monday - first).days // 7 + 1, label))
    return breaks


def _lessons_already_covered(scheme: SchemeOfWork) -> int:
    """Number of lessons scheduled in the earlier terms of the same year."""
    covered = 0
    for term in TERM_ORDER[: TERM_ORDER.index(scheme.term)]:
        count = _earlier_entries(scheme, [term]).count()
        if not count:
            raise ValidationError(f"Generate the {term} scheme first.")
        covered += count
    return covered


def _earlier_entries(scheme: SchemeOfWork, terms: list[str]):
    return SchemeWeekEntry.objects.filter(
        scheme__classroom=scheme.classroom,
        scheme__area=scheme.area,
        scheme__year=scheme.year,
        scheme__term__in=terms,
    )


def _lines(text: str) -> list[str]:
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def _normalize_outcome(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", (text or "").lower())).strip()


def _unique_outcomes(
    formatted: str,
    lesson: dict,
    seen: set[str],
    *,
    week_num: int,
    lesson_num: int,
    sub_title: str,
) -> str:
    key = _normalize_outcome(formatted)
    if key and key not in seen:
        seen.add(key)
        return formatted

    focus = next((x.strip() for x in lesson.get("experiences", []) if x.strip()), "")
    suffix = (
        f" (Lesson {week_num}.{lesson_num} focus: {focus[:90]})"
        if focus
        else f" (Lesson {week_num}.{lesson_num} on {sub_title})"
    )
    candidate = f"{formatted}{suffix}"
    cand_key = _normalize_outcome(candidate)
    if cand_key not in seen:
        seen.add(cand_key)
        return candidate

    n = 2
    while True:
        numbered = f"{candidate} [part {n}]"
        num_key = _normalize_outcome(numbered)
        if num_key not in seen:
            seen.add(num_key)
            return numbered
        n += 1


def _resource(scheme: SchemeOfWork, sub: CurriculumSubStrand, title: str):
    title = title.strip().lstrip("•-* ")[:200]
    found = ReferenceResource.objects.filter(
        area=scheme.area, sub_strand=sub, title=title
    ).first()
    return found or ReferenceResource.objects.create(
        area=scheme.area, sub_strand=sub, title=title, resource_type="WORKSHEET"
    )


@transaction.atomic
def generate_scheme_entries(
    scheme: SchemeOfWork, *, replace_existing: bool = False
) -> list[SchemeWeekEntry]:
    """
    Fill up to 13 teaching weeks, continuing from the previous term.
    Every lesson gets its own outcomes, activities, resources and assessment.
    """
    scheme.full_clean()

    if replace_existing:
        scheme.week_entries.all().delete()
    elif scheme.week_entries.exists():
        return list(scheme.week_entries.all())

    covered = _lessons_already_covered(scheme)

    blocked = _blocked_dates(scheme.start_date, scheme.end_date)
    days_by_week: dict[date, list[date]] = {}
    for d in _iter_teaching_days(scheme.start_date, scheme.end_date, blocked):
        days_by_week.setdefault(_week_monday(d), []).append(d)

    lesson_slots: list[tuple[int, int, date]] = []
    first_monday = _week_monday(scheme.start_date)
    for monday in sorted(days_by_week)[: WEEKS_PER_TERM[scheme.term]]:
        week_num = (monday - first_monday).days // 7 + 1  # calendar week of term
        count = min(scheme.lessons_per_week, len(days_by_week[monday]))
        lesson_slots.extend((week_num, n, monday) for n in range(1, count + 1))

    sub_strands = (
        CurriculumSubStrand.objects.filter(strand__area=scheme.area)
        .select_related("strand", "strand__area")
        .order_by("strand__order", "strand__id", "order", "id")
    )
    all_lessons = [
        sub for sub in sub_strands for _ in range(max(1, sub.suggested_lessons or 1))
    ]
    remaining = all_lessons[covered:]
    if all_lessons and not remaining:
        raise ValidationError("All lessons for this subject are already scheduled.")

    assigned = list(zip(lesson_slots, remaining))
    counts: dict[int, int] = {}
    subs: dict[int, CurriculumSubStrand] = {}
    for _, sub in assigned:
        counts[sub.id] = counts.get(sub.id, 0) + 1
        subs[sub.id] = sub

    earlier_terms = TERM_ORDER[: TERM_ORDER.index(scheme.term)]
    jobs = [
        {
            "key": sub_id,
            "title": sub.title,
            "count": counts[sub_id],
            "grade": scheme.area.grade_label,
            "area": scheme.area.name,
            "strand": sub.strand.title,
            "outcomes": sub.learning_outcomes,
            "activities": sub.suggested_activities,
            "resources": _lines(sub.suggested_resources),
            "assessment": _lines(sub.assessment_methods),
            "already_covered": list(
                _earlier_entries(scheme, earlier_terms)
                .filter(sub_strand=sub)
                .values_list("specific_learning_outcomes", flat=True)
            ),
        }
        for sub_id, sub in subs.items()
    ]
    try:
        designs = design_lessons(jobs)
    except DesignError as exc:
        raise ValidationError(f"{exc} Nothing was saved, so please try again.")

    seen_outcomes: set[str] = {
        _normalize_outcome(val)
        for val in _earlier_entries(scheme, earlier_terms).values_list(
            "specific_learning_outcomes", flat=True
        )
        if val
    }
    if not replace_existing:
        seen_outcomes.update(
            _normalize_outcome(val)
            for val in scheme.week_entries.values_list(
                "specific_learning_outcomes", flat=True
            )
            if val
        )

    used: dict[int, int] = {}
    created: list[SchemeWeekEntry] = []
    for (week_num, lesson_num, monday), sub in assigned:
        lesson = designs[sub.id][used.get(sub.id, 0)]
        used[sub.id] = used.get(sub.id, 0) + 1
        raw_outcomes = format_ksa_learning_outcomes(
            lesson["knowledge"], lesson["skill"], lesson["attitude"]
        )
        unique_outcomes = _unique_outcomes(
            raw_outcomes,
            lesson,
            seen_outcomes,
            week_num=week_num,
            lesson_num=lesson_num,
            sub_title=sub.title,
        )
        entry = SchemeWeekEntry.objects.create(
            scheme=scheme,
            week_number=week_num,
            lesson_number=lesson_num,
            week_start_date=monday,
            sub_strand=sub,
            specific_learning_outcomes=unique_outcomes,
            learning_experiences="The learner is guided to:\n"
            + "\n".join(
                f"- {item.strip()}" for item in lesson["experiences"] if item.strip()
            ),
            key_inquiry_questions=lesson["key_inquiry_question"].strip(),
            assessment_methods="\n".join(
                item.strip() for item in lesson["assessment"] if item.strip()
            ),
        )
        entry.reference_resources.set(
            [_resource(scheme, sub, t) for t in lesson["resources"] if t.strip()]
        )
        created.append(entry)

    return created


def build_three_ksa_outcomes(sub_strand) -> tuple[str, str, str]:
    title = (sub_strand.title or "the sub-strand").strip()
    raw_lines = [
        line.lstrip("•-*0123456789.) ").strip()
        for line in (sub_strand.learning_outcomes or "").splitlines()
        if line.strip() and not line.strip().lower().startswith("by the end")
    ]
    fallbacks = [
        f"explain key concepts on {title}",
        f"apply skills and carry out activities on {title}",
        f"appreciate the importance of {title} in daily life",
    ]
    return tuple((raw_lines + fallbacks[len(raw_lines) :])[:3])