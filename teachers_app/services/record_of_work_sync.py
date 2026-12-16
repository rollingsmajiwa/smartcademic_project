from datetime import timedelta

from django.db import transaction

from teachers_app.models import LessonPlan, RecordOfWork, SchemeWeekEntry


def _infer_date_taught(entry: SchemeWeekEntry, lesson_plan: LessonPlan | None):
    if lesson_plan and lesson_plan.lesson_date:
        return lesson_plan.lesson_date
    day_offset = min(max(int(entry.lesson_number or 1) - 1, 0), 4)
    candidate = entry.week_start_date + timedelta(days=day_offset)
    return min(candidate, entry.scheme.end_date)


def _infer_work_covered(entry: SchemeWeekEntry, lesson_plan: LessonPlan | None) -> str:
    if lesson_plan and (lesson_plan.lesson_development or "").strip():
        return lesson_plan.lesson_development.strip()
    if (entry.learning_experiences or "").strip():
        return entry.learning_experiences.strip()
    if (entry.specific_learning_outcomes or "").strip():
        return entry.specific_learning_outcomes.strip()
    return f"Taught {entry.sub_strand.title} ({entry.sub_strand.strand.title})."


def _infer_status(reflection_text: str) -> str:
    normalized = " ".join(reflection_text.lower().split())
    if "covered well" in normalized or "well covered" in normalized:
        return "COVERED"
    if (
        "not covered" in normalized
        or "postponed" in normalized
        or "deferred" in normalized
    ):
        return "DEFERRED"
    return "PARTIALLY_COVERED"


@transaction.atomic
def sync_record_of_work_from_entry(entry: SchemeWeekEntry) -> RecordOfWork | None:
    """Create or update a RecordOfWork when a SchemeWeekEntry has a reflection."""
    reflection_text = (entry.reflection or "").strip()
    if not reflection_text:
        return None

    entry = (
        SchemeWeekEntry.objects.select_related(
            "scheme",
            "scheme__teacher",
            "scheme__classroom",
            "sub_strand",
            "sub_strand__strand",
        )
        .get(pk=entry.pk)
    )
    lesson_plan = LessonPlan.objects.filter(scheme_entry=entry).first()
    scheme = entry.scheme
    inferred_status = _infer_status(reflection_text)
    inferred_work = _infer_work_covered(entry, lesson_plan)
    inferred_date = _infer_date_taught(entry, lesson_plan)

    record, created = RecordOfWork.objects.get_or_create(
        scheme_entry=entry,
        defaults={
            "scheme": scheme,
            "lesson_plan": lesson_plan,
            "teacher": scheme.teacher,
            "classroom": scheme.classroom,
            "sub_strand": entry.sub_strand,
            "week_number": entry.week_number,
            "lesson_number": entry.lesson_number,
            "term": scheme.term,
            "year": scheme.year,
            "date_taught": inferred_date,
            "status": inferred_status,
            "work_covered": inferred_work,
            "reflection": reflection_text,
            "remarks": entry.remarks or "",
            "auto_copied": True,
        },
    )

    if not created:
        record.scheme = scheme
        record.lesson_plan = lesson_plan
        record.teacher = scheme.teacher
        record.classroom = scheme.classroom
        record.sub_strand = entry.sub_strand
        record.week_number = entry.week_number
        record.lesson_number = entry.lesson_number
        record.term = scheme.term
        record.year = scheme.year
        record.reflection = reflection_text
        if not (record.work_covered or "").strip() or record.auto_copied:
            record.work_covered = inferred_work
        if record.auto_copied:
            record.status = inferred_status
            record.date_taught = inferred_date
        if (entry.remarks or "").strip() and not (record.remarks or "").strip():
            record.remarks = entry.remarks.strip()
        record.auto_copied = True

    if lesson_plan and (lesson_plan.reflection or "").strip() != reflection_text:
        lesson_plan.reflection = reflection_text
        lesson_plan.save(update_fields=["reflection", "updated_at"])

    record.full_clean()
    record.save()
    return record