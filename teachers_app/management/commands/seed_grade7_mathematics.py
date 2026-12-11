from django.core.management.base import BaseCommand
from teachers_app.data.grade_7_mathematics_kicd_seed_full import (
    seed_grade_7_mathematics,
)
from teachers_app.models import (
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
    ReferenceResource,
)


class Command(BaseCommand):
    help = "Seed KICD Grade 7 Mathematics curriculum (Strands 1.0–5.0, 19 sub-strands, 150 lessons)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing Grade 7 Mathematics strands and resources before seeding.",
        )

    def handle(self, *args, **options):
        stats = seed_grade_7_mathematics(
            subject_model=CurriculumArea,
            grade_model=CurriculumArea,
            strand_model=CurriculumStrand,
            sub_strand_model=CurriculumSubStrand,
            resource_model=ReferenceResource,
            clear_existing=options["clear"],
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Done. Total entries: {stats['total_entries']} | "
                f"New strands: {stats['created_strands']} | "
                f"New sub-strands: {stats['created_sub_strands']} | "
                f"Updated sub-strands: {stats['updated_sub_strands']} | "
                f"Resources: +{stats['created_resources']}/~{stats['updated_resources']}"
            )
        )