from datetime import timedelta

from django.db import transaction

from teachers_app.models import LessonPlan, SchemeWeekEntry


def _suggested_lesson_date(entry: SchemeWeekEntry):
    # Offset within the week (Mon–Fri) clamped to Friday (+4 days)
    day_offset = min(max(int(entry.lesson_number or 1) - 1, 0), 4)
    candidate = entry.week_start_date + timedelta(days=day_offset)
    if candidate > entry.scheme.end_date:
        return entry.scheme.end_date
    return candidate


def _format_resources(entry: SchemeWeekEntry) -> str:
    linked_titles = [
        res.title for res in entry.reference_resources.all() if getattr(res, "title", None)
    ]
    if linked_titles:
        return ", ".join(linked_titles)
    return (entry.sub_strand.suggested_resources or "").strip()


@transaction.atomic
def build_lesson_plan_from_entry(
    entry: SchemeWeekEntry,
    *,
    school_name: str = "Bidii Junior School",
    time_slot: str = "12.00- 12.40 pm",
    boys_count: int = 0,
    girls_count: int = 0,
    introduction: str = "",
    lesson_development: str = "",
    conclusion: str = "",
    extended_activity: str = "",
    reflection: str = "",
) -> LessonPlan:
    """Create or return a LessonPlan linked directly to a SchemeWeekEntry."""
    entry = (
        SchemeWeekEntry.objects.select_related(
            "scheme",
            "scheme__teacher",
            "scheme__classroom",
            "scheme__area",
            "sub_strand",
            "sub_strand__strand",
        )
        .prefetch_related("reference_resources")
        .get(pk=entry.pk)
    )

    if hasattr(entry, "lesson_plan"):
        return entry.lesson_plan

    scheme = entry.scheme
    sub = entry.sub_strand

    default_intro = (
        f"The learners respond to oral/inquiry prompts on {sub.title} "
        f"({sub.strand.title})."
    )
    default_dev = (
        (entry.learning_experiences or sub.suggested_activities or "").strip()
        or f"Step 1: Guide learners to explore {sub.title}.\n"
        f"Step 2: In pairs or groups, learners carry out activities on {sub.title}.\n"
        f"Step 3: Learners share observations and conclusions."
    )
    default_conclusion = (
        f"Learners are guided to summarize key points and give examples related to {sub.title}."
    )
    default_extended = (
        (sub.non_formal_activities or "").strip()
        or f"Learners practice identifying or applying {sub.title} at home or in school."
    )

    plan = LessonPlan(
        scheme_entry=entry,
        teacher=scheme.teacher,
        classroom=scheme.classroom,
        sub_strand=sub,
        school_name=school_name,
        lesson_date=_suggested_lesson_date(entry),
        time_slot=time_slot,
        year=scheme.year,
        term=scheme.term,
        boys_count=boys_count,
        girls_count=girls_count,
        lesson_learning_outcomes=(
            entry.specific_learning_outcomes or sub.learning_outcomes or ""
        ).strip(),
        key_inquiry_question=(
            entry.key_inquiry_questions or sub.key_inquiry_questions or ""
        ).strip(),
        learning_resources=_format_resources(entry),
        introduction=(introduction or default_intro).strip(),
        lesson_development=(lesson_development or default_dev).strip(),
        conclusion=(conclusion or default_conclusion).strip(),
        extended_activity=(extended_activity or default_extended).strip(),
        reflection=reflection.strip(),
    )
    plan.full_clean()
    plan.save()
    return plan