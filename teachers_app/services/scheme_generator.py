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


def _default_resources_for(sub_strand: CurriculumSubStrand) -> list[ReferenceResource]:
    qs = ReferenceResource.objects.filter(
        area=sub_strand.strand.area, sub_strand=sub_strand
    )
    if not qs.exists():
        qs = ReferenceResource.objects.filter(
            area=sub_strand.strand.area, sub_strand__isnull=True
        )
    return list(qs[:5])


def _three_outcomes(sub_strand: CurriculumSubStrand, lesson_index: int) -> str:
    """
    Two knowledge/skill outcomes plus the closing (attitude) outcome.
    The first two move along with each lesson, so longer lists get covered.
    """
    items = [
        m.group(1).strip().rstrip(",.;")
        for line in (sub_strand.learning_outcomes or "").splitlines()
        if (m := re.match(r"\s*[a-z]\)\s*(.+)", line))
    ]
    if len(items) > 3:
        core, attitude = items[:-1], items[-1]
        first = (lesson_index * 2) % len(core)
        items = [core[first], core[(first + 1) % len(core)], attitude]
    return format_ksa_learning_outcomes(*(items + ["", "", ""])[:3])


def _lessons_already_covered(scheme: SchemeOfWork) -> int:
    """Number of lessons scheduled in the earlier terms of the same year."""
    covered = 0
    for term in TERM_ORDER[: TERM_ORDER.index(scheme.term)]:
        count = SchemeWeekEntry.objects.filter(
            scheme__classroom=scheme.classroom,
            scheme__area=scheme.area,
            scheme__year=scheme.year,
            scheme__term=term,
        ).count()
        if not count:
            raise ValidationError(f"Generate the {term} scheme first.")
        covered += count
    return covered


@transaction.atomic
def generate_scheme_entries(
    scheme: SchemeOfWork, *, replace_existing: bool = False
) -> list[SchemeWeekEntry]:
    """Fill up to 13 teaching weeks, continuing from the previous term."""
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
    # One item per lesson for the whole year: (sub-strand, lesson index within it)
    all_lessons = [
        (sub, i)
        for sub in sub_strands
        for i in range(max(1, sub.suggested_lessons or 1))
    ]
    remaining = all_lessons[covered:]
    if all_lessons and not remaining:
        raise ValidationError("All lessons for this subject are already scheduled.")

    created: list[SchemeWeekEntry] = []
    for (week_num, lesson_num, monday), (sub, index) in zip(lesson_slots, remaining):
        entry = SchemeWeekEntry.objects.create(
            scheme=scheme,
            week_number=week_num,
            lesson_number=lesson_num,
            week_start_date=monday,
            sub_strand=sub,
            specific_learning_outcomes=_three_outcomes(sub, index),
            learning_experiences=sub.suggested_activities,
            key_inquiry_questions=sub.key_inquiry_questions,
            assessment_methods=sub.assessment_methods,
        )
        resources = _default_resources_for(sub)
        if resources:
            entry.reference_resources.set(resources)
        created.append(entry)

    return created


def build_three_ksa_outcomes(sub_strand) -> tuple[str, str, str]:
    title = (sub_strand.title or "the sub-strand").strip()
    raw_lines = [
        line.lstrip("•-*0123456789.) ").strip()
        for line in (sub_strand.learning_outcomes or "").splitlines()
        if line.strip()
        and not line.strip().lower().startswith("by the end")
    ]
    fallbacks = [
        f"explain key concepts on {title}",
        f"apply skills and carry out activities on {title}",
        f"appreciate the importance of {title} in daily life",
    ]
    return tuple((raw_lines + fallbacks[len(raw_lines):])[:3])