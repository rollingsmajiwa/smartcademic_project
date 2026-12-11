import os

from django.apps import AppConfig
from django.db import transaction
from django.db.models import Q


class TeachersAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "teachers_app"

    def ready(self):
        if os.environ.get("CLEAN_KICD_MATH") != "1":
            return

        CurriculumStrand = self.get_model("CurriculumStrand")
        CurriculumSubStrand = self.get_model("CurriculumSubStrand")
        SchemeOfWork = self.get_model("SchemeOfWork")
        SchemeWeekEntry = self.get_model("SchemeWeekEntry")

        stale_q = (
            Q(title__icontains="Number Concepts")
            | Q(title__icontains="Grade 9")
            | Q(title__icontains="—")
        )

        with transaction.atomic():
            SchemeWeekEntry.objects.filter(
                Q(sub_strand__title__icontains="Number Concepts")
                | Q(sub_strand__title__icontains="Grade 9")
                | Q(sub_strand__strand__title__icontains="—")
            ).delete()

            CurriculumSubStrand.objects.filter(stale_q).delete()
            CurriculumStrand.objects.filter(stale_q).delete()

            SchemeOfWork.objects.filter(
                area__name__icontains="math",
                area__grade_label__iexact="Grade 7",
            ).delete()