
from django.core.management.base import BaseCommand
from django.db import connection, transaction

from teachers_app.data.grade_7_mathematics_kicd_seed_full import seed_grade_7_mathematics
from teachers_app.models import (
    CurriculumArea, CurriculumStrand, CurriculumSubStrand,
    ReferenceResource, SchemeOfWork,
)


class Command(BaseCommand):
    @transaction.atomic
    def handle(self, *args, **options):
        print("DB:", connection.settings_dict["NAME"], connection.settings_dict.get("HOST"))

        SchemeOfWork.objects.filter(area__name__icontains="math").delete()
        CurriculumStrand.objects.filter(area__name__icontains="math").delete()

        print(seed_grade_7_mathematics(
            CurriculumArea, CurriculumArea, CurriculumStrand, CurriculumSubStrand,
            resource_model=ReferenceResource, clear_existing=True,
        ))

        for x in CurriculumSubStrand.objects.filter(
            strand__area__name__icontains="math"
        ).select_related("strand__area").order_by("strand__order", "order"):
            print(x.strand.area.grade_label, "|", x.title)
