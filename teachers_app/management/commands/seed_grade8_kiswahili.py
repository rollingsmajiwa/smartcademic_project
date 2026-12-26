from django.core.management.base import BaseCommand
from django.db import transaction

from teachers_app.data.grade_8_kiswahili_kicd_seed_full import (
    APPENDIX_II,
    CURRICULUM,
    GRADE,
    STRANDS,
    SUBJECT,
)
from teachers_app.models import (
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
)

AREA_CONFIG = {
    "name": SUBJECT,
    "grade_label": f"Grade {GRADE}",
    "level_label": "Junior Secondary",
    "is_rationalized": True,
    "curriculum_version": CURRICULUM,
}

STRAND_TO_APPENDIX_KEY = {
    "Kusikiliza na Kuzungumza": "Kusikiliza na Kuzungumza",
    "Kusoma": "Kusoma",
    "Kuandika": "Kuandika",
    "Sarufi": "Sarufi",
}


def _infer_skill_area(sub_data: dict) -> str:
    explicit = sub_data.get("skill_area")
    if explicit in STRAND_TO_APPENDIX_KEY:
        return explicit

    lowered = sub_data["title"].lower()
    if any(k in lowered for k in ("kusikiliza", "uzungumzaji", "hadithi", "mahojiano", "maagizo", "husishi")):
        return "Kusikiliza na Kuzungumza"
    if any(k in lowered for k in ("viakifishi", "barua", "insha", "baruapepe", "kuandika")):
        return "Kuandika"
    if any(k in lowered for k in ("viwakilishi", "nyakati", "vivumishi", "ngeli", "vinyume", "mnyambuliko", "sentensi", "ukanushaji", "udogo", "usemi", "sarufi")):
        return "Sarufi"
    return "Kusoma"


def _appendix_defaults(sub_data: dict) -> dict:
    appendix_key = STRAND_TO_APPENDIX_KEY[_infer_skill_area(sub_data)]
    appendix = APPENDIX_II.get(appendix_key, {})
    return {
        "assessment_methods": "; ".join(appendix.get("assessment_methods", [])),
        "suggested_resources": "; ".join(appendix.get("learning_resources", [])),
        "non_formal_activities": "; ".join(appendix.get("non_formal_activities", [])),
    }


class Command(BaseCommand):
    help = "Seed KICD Grade 8 Kiswahili curriculum data."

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
                    appendix = _appendix_defaults(sub_data)
                    CurriculumSubStrand.objects.update_or_create(
                        strand=strand,
                        order=sub_data["order"],
                        defaults={
                            "title": sub_data["title"],
                            "learning_outcomes": sub_data.get("learning_outcomes", ""),
                            "key_inquiry_questions": sub_data.get("key_inquiry_questions", ""),
                            "suggested_activities": sub_data.get("suggested_activities", ""),
                            "assessment_methods": sub_data.get("assessment_methods") or appendix["assessment_methods"],
                            "suggested_resources": sub_data.get("suggested_resources") or appendix["suggested_resources"],
                            "non_formal_activities": sub_data.get("non_formal_activities") or appendix["non_formal_activities"],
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