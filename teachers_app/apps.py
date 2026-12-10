import os
import sys

from django.apps import AppConfig
from django.db import OperationalError, ProgrammingError


class TeachersAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "teachers_app"

    def ready(self):
        # Skip during management commands that inspect or modify schema/static files
        blocked_commands = {
            "makemigrations",
            "migrate",
            "collectstatic",
            "check",
            "test",
            "createsuperuser",
        }
        if any(cmd in sys.argv[1:] for cmd in blocked_commands):
            return

        # In Django's dev autoreloader, only run in the main reloader process
        if os.environ.get("RUN_MAIN") not in (None, "true"):
            return

        try:
            from .data.grade_7_english_kicd_seed_full import seed_grade_7_english
            from .models import (
                CurriculumArea,
                CurriculumStrand,
                CurriculumSubStrand,
            )

            english_areas = list(
                CurriculumArea.objects.filter(
                    name__iexact="English",
                    grade_label__iexact="Grade 7",
                ).order_by("id")
            )

            needs_seed = (
                not english_areas
                or len(english_areas) > 1
                or not CurriculumStrand.objects.filter(area=english_areas[0]).exists()
            )

            if needs_seed:
                seed_grade_7_english(
                    subject_model=CurriculumArea,
                    grade_model=None,
                    strand_model=CurriculumStrand,
                    sub_strand_model=CurriculumSubStrand,
                    subject_name="English",
                    grade_name="Grade 7",
                    clear_existing=True,
                )
        except (OperationalError, ProgrammingError):
            # Database tables may not exist yet on a fresh database
            pass