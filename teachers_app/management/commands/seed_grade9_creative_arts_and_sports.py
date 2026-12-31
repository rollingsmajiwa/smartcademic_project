from django.core.management.base import BaseCommand
from django.db import transaction

from teachers_app.data.grade_9_creative_arts_and_sports_kicd_seed_full import (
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
    return updates


def _strip_code_prefix(title):
    parts = title.split(" ", 1)
    if len(parts) == 2 and parts[0].replace(".", "").isdigit():
        return parts[1].strip()
    return title


class Command(BaseCommand):
    help = "Seed KICD Rationalized Grade 9 Creative Arts and Sports curriculum (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview strand, sub-strand, and lesson totals without writing to the database.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        total_sub_strands = sum(len(s["sub_strands"]) for s in STRANDS)
        total_lessons = sum(
            ss["suggested_lessons"]
            for s in STRANDS
            for ss in s["sub_strands"]
        )

        if dry_run:
            self.stdout.write(
                f"[DRY RUN] Would seed {SUBJECT} Grade {GRADE} ({CURRICULUM}): "
                f"{len(STRANDS)} strands, {total_sub_strands} sub-strands, "
                f"{total_lessons} suggested lessons."
            )
            return

        area_fields = _field_names(CurriculumArea)
        strand_fields = _field_names(CurriculumStrand)
        sub_strand_fields = _field_names(CurriculumSubStrand)

        with transaction.atomic():
            area_lookup = {"name": SUBJECT}
            if "grade_label" in area_fields:
                area_lookup["grade_label"] = "Grade 9"
            area_defaults = {}
            if "grade" in area_fields:
                area_defaults["grade"] = GRADE
            if "curriculum" in area_fields:
                area_defaults["curriculum"] = CURRICULUM
            if "description" in area_fields:
                area_defaults["description"] = CURRICULUM

            area, _ = _get_or_create_safe(
                CurriculumArea,
                area_lookup,
                area_defaults,
                self.stdout,
                self.style,
                "CurriculumArea",
            )
            _sync_fields(area, area_defaults, area_fields)

            for strand_data in STRANDS:
                strand_title = strand_data["title"]
                strand_lookup = {"area": area, "order": strand_data["order"]}
                strand_defaults = {"title": strand_title}
                if "curriculum" in strand_fields:
                    strand_defaults["curriculum"] = CURRICULUM

                strand, _ = _get_or_create_safe(
                    CurriculumStrand,
                    strand_lookup,
                    strand_defaults,
                    self.stdout,
                    self.style,
                    "CurriculumStrand",
                )
                _sync_fields(strand, strand_defaults, strand_fields)

                strand_key = _strip_code_prefix(strand_title)
                appendix_strand = APPENDIX_II.get(strand_key, {})

                for ss_data in strand_data["sub_strands"]:
                    ss_title = ss_data["title"]
                    ss_key = _strip_code_prefix(ss_title)
                    appendix_meta = appendix_strand.get(ss_key, {})

                    ss_lookup = {"strand": strand, "order": ss_data["order"]}
                    ss_defaults = {
                        "title": ss_title,
                        "suggested_lessons": ss_data["suggested_lessons"],
                        "learning_outcomes": ss_data["learning_outcomes"],
                        "key_inquiry_questions": ss_data["key_inquiry_questions"],
                        "suggested_activities": ss_data["suggested_activities"],
                    }
                    if "assessment_methods" in sub_strand_fields:
                        ss_defaults["assessment_methods"] = appendix_meta.get(
                            "assessment_methods", []
                        )
                    if "learning_resources" in sub_strand_fields:
                        ss_defaults["learning_resources"] = appendix_meta.get(
                            "learning_resources", []
                        )
                    if "non_formal_activities" in sub_strand_fields:
                        ss_defaults["non_formal_activities"] = appendix_meta.get(
                            "non_formal_activities", []
                        )

                    sub_strand, _ = _get_or_create_safe(
                        CurriculumSubStrand,
                        ss_lookup,
                        ss_defaults,
                        self.stdout,
                        self.style,
                        "CurriculumSubStrand",
                    )
                    _sync_fields(sub_strand, ss_defaults, sub_strand_fields)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {SUBJECT} Grade {GRADE}: {len(STRANDS)} strands, "
                f"{total_sub_strands} sub-strands ({total_lessons} suggested lessons)."
            )
        )