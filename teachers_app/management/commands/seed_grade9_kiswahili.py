from django.core.management.base import BaseCommand
from django.db import transaction

from teachers_app.data.grade_9_kiswahili_kicd_seed_full import (
    APPENDIX_II,
    CURRICULUM,
    GRADE,
    STRANDS,
    SUBJECT,
)
from teachers_app.models import CurriculumArea, CurriculumStrand, CurriculumSubStrand


def _field_names(model):
    return {f.name for f in model._meta.fields}


def _get_or_create_safe(model, lookup, defaults, stdout, style, label):
    qs = model.objects.filter(**lookup)
    count = qs.count()

    if count == 0:
        return model.objects.create(**lookup, **defaults), True

    obj = qs.order_by("pk").first()
    if count > 1:
        stdout.write(
            style.WARNING(
                f"Found {count} {label} rows matching {lookup}; using pk={obj.pk}."
            )
        )
    return obj, False


def _sync_fields(obj, values, allowed_fields):
    updates = []
    for field, value in values.items():
        if field in allowed_fields and getattr(obj, field) != value:
            setattr(obj, field, value)
            updates.append(field)
    if updates:
        obj.save(update_fields=updates)


class Command(BaseCommand):
    help = "Idempotently seed Grade 9 Kiswahili KICD curriculum areas, strands, and sub-strands."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview counts without writing changes to the database.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]

        total_strands = len(STRANDS)
        total_sub_strands = sum(len(s["sub_strands"]) for s in STRANDS)
        total_lessons = sum(
            ss["suggested_lessons"]
            for s in STRANDS
            for ss in s["sub_strands"]
        )

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f"[DRY RUN] Would seed {SUBJECT} Grade {GRADE} ({CURRICULUM}): "
                    f"{total_strands} strands, {total_sub_strands} sub-strands, "
                    f"{total_lessons} suggested lessons."
                )
            )
            return

        area_fields = _field_names(CurriculumArea)
        strand_fields = _field_names(CurriculumStrand)
        substrand_fields = _field_names(CurriculumSubStrand)

        with transaction.atomic():
            # 1. CurriculumArea lookup / upsert
            area_lookup = {}
            if "name" in area_fields:
                area_lookup["name"] = SUBJECT
            elif "title" in area_fields:
                area_lookup["title"] = SUBJECT
            elif "subject" in area_fields:
                area_lookup["subject"] = SUBJECT

            grade_label = (
                GRADE
                if isinstance(GRADE, str) and GRADE.strip().lower().startswith("grade ")
                else f"Grade {str(GRADE).strip()}"
            )
            if "grade_label" in area_fields:
                area_lookup["grade_label"] = grade_label
            elif "grade" in area_fields:
                area_lookup["grade"] = GRADE
            elif "grade_level" in area_fields:
                area_lookup["grade_level"] = GRADE

            if "curriculum" in area_fields:
                area_lookup["curriculum"] = CURRICULUM

            area_defaults = {}
            if "description" in area_fields:
                area_defaults["description"] = CURRICULUM
            if "appendix_ii" in area_fields:
                area_defaults["appendix_ii"] = APPENDIX_II

            area_obj, _ = _get_or_create_safe(
                CurriculumArea,
                area_lookup,
                area_defaults,
                self.stdout,
                self.style,
                "CurriculumArea",
            )
            _sync_fields(area_obj, area_defaults, area_fields)

            # 2. Strands & Sub-strands
            for strand_data in STRANDS:
                strand_lookup = {}
                if "area" in strand_fields:
                    strand_lookup["area"] = area_obj
                elif "curriculum_area" in strand_fields:
                    strand_lookup["curriculum_area"] = area_obj

                order_field = (
                    "order"
                    if "order" in strand_fields
                    else ("strand_number" if "strand_number" in strand_fields else None)
                )
                if order_field:
                    strand_lookup[order_field] = strand_data["order"]
                elif "title" in strand_fields:
                    strand_lookup["title"] = strand_data["title"]

                strand_defaults = {}
                if "title" in strand_fields:
                    strand_defaults["title"] = strand_data["title"]
                elif "name" in strand_fields:
                    strand_defaults["name"] = strand_data["title"]

                strand_obj, _ = _get_or_create_safe(
                    CurriculumStrand,
                    strand_lookup,
                    strand_defaults,
                    self.stdout,
                    self.style,
                    "CurriculumStrand",
                )
                _sync_fields(strand_obj, strand_defaults, strand_fields)

                for ss_data in strand_data["sub_strands"]:
                    ss_lookup = {}
                    if "strand" in substrand_fields:
                        ss_lookup["strand"] = strand_obj
                    elif "curriculum_strand" in substrand_fields:
                        ss_lookup["curriculum_strand"] = strand_obj

                    ss_order_field = (
                        "order"
                        if "order" in substrand_fields
                        else (
                            "sub_strand_number"
                            if "sub_strand_number" in substrand_fields
                            else None
                        )
                    )
                    if ss_order_field:
                        ss_lookup[ss_order_field] = ss_data["order"]
                    elif "title" in substrand_fields:
                        ss_lookup["title"] = ss_data["title"]

                    field_map = {
                        "title": ss_data["title"],
                        "name": ss_data["title"],
                        "suggested_lessons": ss_data["suggested_lessons"],
                        "lessons": ss_data["suggested_lessons"],
                        "learning_outcomes": ss_data["learning_outcomes"],
                        "specific_learning_outcomes": ss_data["learning_outcomes"],
                        "key_inquiry_questions": ss_data["key_inquiry_questions"],
                        "suggested_activities": ss_data["suggested_activities"],
                        "learning_experiences": ss_data["suggested_activities"],
                    }
                    ss_defaults = {
                        field_name: val
                        for field_name, val in field_map.items()
                        if field_name in substrand_fields and field_name not in ss_lookup
                    }

                    ss_obj, _ = _get_or_create_safe(
                        CurriculumSubStrand,
                        ss_lookup,
                        ss_defaults,
                        self.stdout,
                        self.style,
                        "CurriculumSubStrand",
                    )
                    _sync_fields(ss_obj, ss_defaults, substrand_fields)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {SUBJECT} Grade {GRADE}: {total_strands} strands, "
                f"{total_sub_strands} sub-strands ({total_lessons} suggested lessons)."
            )
        )