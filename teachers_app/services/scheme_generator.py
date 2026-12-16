from datetime import date, timedelta
from typing import Iterable

from django.db import transaction

from teachers_app.models import (
    CurriculumSubStrand,
    ReferenceResource,
    SchemeOfWork,
    SchemeWeekEntry,
    SchoolCalendarEvent,
)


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


def _default_resources_for(sub_strand: CurriculumSubStrand) -> list[ReferenceResource]:
    qs = ReferenceResource.objects.filter(area=sub_strand.strand.area).filter(
        sub_strand=sub_strand
    )
    if not qs.exists():
        qs = ReferenceResource.objects.filter(
            area=sub_strand.strand.area, sub_strand__isnull=True
        )
    return list(qs[:5])


@transaction.atomic
def generate_scheme_entries(
    scheme: SchemeOfWork, *, replace_existing: bool = False
) -> list[SchemeWeekEntry]:
    """
    Populate SchemeWeekEntry rows across teaching weeks between scheme.start_date
    and scheme.end_date using CurriculumSubStrand items under scheme.area.
    """
    scheme.full_clean()

    if replace_existing:
        scheme.week_entries.all().delete()
    elif scheme.week_entries.exists():
        return list(scheme.week_entries.all())

    blocked = _blocked_dates(scheme.start_date, scheme.end_date)
    teaching_days = list(_iter_teaching_days(scheme.start_date, scheme.end_date, blocked))

    # Group available teaching days by ISO week / week start Monday
    days_by_week: dict[date, list[date]] = {}
    for d in teaching_days:
        days_by_week.setdefault(_week_monday(d), []).append(d)

    ordered_weeks = sorted(days_by_week.keys())
    lesson_slots: list[tuple[int, int, date]] = []
    for week_idx, wk_monday in enumerate(ordered_weeks, start=1):
        available_in_week = days_by_week[wk_monday]
        slot_count = min(scheme.lessons_per_week, len(available_in_week))
        for lesson_idx in range(1, slot_count + 1):
            lesson_slots.append((week_idx, lesson_idx, wk_monday))

    sub_strands = list(
        CurriculumSubStrand.objects.filter(strand__area=scheme.area)
        .select_related("strand", "strand__area")
        .order_by("strand__order", "strand__id", "order", "id")
    )

    # Expand each sub-strand by its suggested_lessons count
    expanded_subs: list[CurriculumSubStrand] = []
    for sub in sub_strands:
        repeats = max(1, int(sub.suggested_lessons or 1))
        expanded_subs.extend([sub] * repeats)

    created_entries: list[SchemeWeekEntry] = []
    for (week_num, lesson_num, wk_monday), sub in zip(lesson_slots, expanded_subs):
        entry = SchemeWeekEntry.objects.create(
            scheme=scheme,
            week_number=week_num,
            lesson_number=lesson_num,
            week_start_date=wk_monday,
            sub_strand=sub,
            specific_learning_outcomes=sub.learning_outcomes,
            learning_experiences=sub.suggested_activities,
            key_inquiry_questions=sub.key_inquiry_questions,
            assessment_methods=sub.assessment_methods,
            remarks="",
        )
        resources = _default_resources_for(sub)
        if resources:
            entry.reference_resources.set(resources)
        created_entries.append(entry)

    return created_entries
def build_three_ksa_outcomes(sub_strand) -> tuple[str, str, str]:
    title = (sub_strand.title or "the sub-strand").strip()
    raw_lines = [
        line.lstrip("•-*0123456789.) ").strip()
        for line in (sub_strand.learning_outcomes or "").splitlines()
        if line.strip()
        and not line.strip().lower().startswith("by the end of the lesson")
    ]

    knowledge = (
        raw_lines[0]
        if len(raw_lines) >= 1
        else f"explain key concepts on {title}"
    )
    skill = (
        raw_lines[1]
        if len(raw_lines) >= 2
        else f"apply skills and carry out activities on {title}"
    )
    attitude = (
        raw_lines[2]
        if len(raw_lines) >= 3
        else f"appreciate the importance of {title} in daily life"
    )
    return knowledge, skill, attitude