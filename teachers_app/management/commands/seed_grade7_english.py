from django.core.management.base import BaseCommand
from teachers_app.data.grade_7_english_kicd_seed_full import seed_grade_7_english
from teachers_app.models import (
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
)


class Command(BaseCommand):
    help = "Seed KICD Grade 7 English curriculum (Themes 1.0–15.0)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing Grade 7 English strands before seeding.",
        )

    def handle(self, *args, **options):
        stats = seed_grade_7_english(
            subject_model=CurriculumArea,
            grade_model=CurriculumArea,
            strand_model=CurriculumStrand,
            sub_strand_model=CurriculumSubStrand,
            clear_existing=options["clear"],
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Done. Total entries: {stats['total_entries']} | "
                f"New strands: {stats['created_strands']} | "
                f"New sub-strands: {stats['created_sub_strands']} | "
                f"Updated sub-strands: {stats['updated_sub_strands']}"
            )
        )