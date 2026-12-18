from django.core.management.base import BaseCommand
from django.db import transaction

from teachers_app.data.grade_7_kiswahili_kicd_seed_full import (
    AREA_CONFIG,
    STRANDS,
)
from teachers_app.models import (
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
)

try:
    from teachers_app.data.grade_7_kiswahili_kicd_seed_full import (
        SUMMARY_BY_SKILL_AREA,
    )
except ImportError:
    SUMMARY_BY_SKILL_AREA = {}


SKILL_AREA_BY_SUB_ORDER = {
    1: "Kusikiliza na Kuzungumza",
    2: "Kusoma",
    3: "Kuandika",
    4: "Sarufi",
}


def _format_bullets(items):
    if not items:
        return ""
    if isinstance(items, str):
        return items
    return "\n".join(f"- {item}" for item in items)


class Command(BaseCommand):
    help = "Seed KICD Rationalized Grade 7 Kiswahili curriculum data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--grade",
            default=None,
            help="Override grade_label (defaults to AREA_CONFIG['grade_label']).",
        )
        parser.add_argument(
            "--level",
            default=None,
            help="Override level_label (defaults to AREA_CONFIG['level_label']).",
        )
        parser.add_argument(
            "--area-name",
            default=None,
            help="Override CurriculumArea name (defaults to AREA_CONFIG['name']).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview counts and roll back all database changes.",
        )

    def handle(self, *args, **options):
        grade_label = options["grade"] or AREA_CONFIG["grade_label"]
        level_label = options["level"] or AREA_CONFIG["level_label"]
        area_name = options["area_name"] or AREA_CONFIG["name"]
        dry_run = options["dry_run"]

        with transaction.atomic():
            area, _ = CurriculumArea.objects.update_or_create(
                grade_label=grade_label,
                name=area_name,
                defaults={
                    "level_label": level_label,
                    "is_rationalized": AREA_CONFIG["is_rationalized"],
                    "curriculum_version": AREA_CONFIG["curriculum_version"],
                },
            )

            strand_count = 0
            sub_strand_count = 0

            for strand_data in STRANDS:
                strand, _ = CurriculumStrand.objects.update_or_create(
                    area=area,
                    order=strand_data["order"],
                    defaults={"title": strand_data["title"]},
                )
                strand_count += 1

                for sub_data in strand_data["sub_strands"]:
                    skill_key = SKILL_AREA_BY_SUB_ORDER.get(sub_data["order"])
                    skill_summary = SUMMARY_BY_SKILL_AREA.get(skill_key, {})

                    assessment_methods = sub_data.get("assessment_methods")
                    if assessment_methods is None:
                        assessment_methods = _format_bullets(
                            skill_summary.get("assessment_methods")
                        )

                    suggested_resources = sub_data.get("suggested_resources")
                    if suggested_resources is None:
                        suggested_resources = _format_bullets(
                            skill_summary.get("teaching_resources")
                        )

                    non_formal_activities = sub_data.get("non_formal_activities")
                    if non_formal_activities is None:
                        non_formal_activities = _format_bullets(
                            skill_summary.get("organized_learning_activities")
                        )

                    CurriculumSubStrand.objects.update_or_create(
                        strand=strand,
                        order=sub_data["order"],
                        defaults={
                            "title": sub_data["title"],
                            "learning_outcomes": sub_data.get("learning_outcomes", ""),
                            "key_inquiry_questions": sub_data.get("key_inquiry_questions", ""),
                            "suggested_activities": sub_data.get("suggested_activities", ""),
                            "assessment_methods": assessment_methods,
                            "suggested_resources": suggested_resources,
                            "non_formal_activities": non_formal_activities,
                            "suggested_lessons": sub_data.get("suggested_lessons", 2),
                        },
                    )
                    sub_strand_count += 1

            if dry_run:
                transaction.set_rollback(True)
                self.stdout.write(
                    self.style.WARNING(
                        f"[DRY RUN] Would seed {area}: {strand_count} strands, {sub_strand_count} sub-strands."
                    )
                )
                return

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {area}: {strand_count} strands, {sub_strand_count} sub-strands."
            )
        )