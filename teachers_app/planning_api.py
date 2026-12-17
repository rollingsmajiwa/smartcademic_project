"""Serves the /tools/ URLs used by TeacherToolsPanel.jsx (schemes of work)."""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.urls import path
from django.utils.dateparse import parse_date
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from admin_app.models import Classroom

from .models import (
    CurriculumArea,
    SchemeOfWork,
    SchemeWeekEntry,
    SchoolCalendarEvent,
    Teacher,
)
from .permissions import IsTeacherOrStaff
from .serializers import CurriculumAreaSerializer, SchoolCalendarEventSerializer
from .services.scheme_generator import generate_scheme_entries, half_term_breaks
from .views import SchemeOfWorkViewSet

TERMS = {"T1": "Term 1", "T2": "Term 2", "T3": "Term 3"}
TERM_CODES = {name: code for code, name in TERMS.items()}


def entry_data(e):
    return {
        "id": e.id,
        "week_number": e.week_number,
        "lesson_number": e.lesson_number,
        "sub_strand": e.sub_strand_id,
        "sub_strand_title": e.sub_strand.title,
        "strand_title": e.sub_strand.strand.title,
        "specific_learning_outcomes": e.specific_learning_outcomes,
        "learning_experiences": e.learning_experiences,
        "key_inquiry_questions": e.key_inquiry_questions,
        "assessment_method": e.assessment_methods,
        "reflection": e.reflection,
        "reference_resources": [r.title for r in e.reference_resources.all()],
    }


def scheme_data(s):
    entries = s.week_entries.select_related("sub_strand__strand").prefetch_related(
        "reference_resources"
    )
    rows = [entry_data(e) for e in entries]
    for week, label in half_term_breaks(s):
        at = next((i for i, r in enumerate(rows) if r["week_number"] > week), len(rows))
        rows.insert(at, {
            "id": f"break-{week}",
            "is_holiday_or_break": True,
            "week_number": week,
            "break_label": label,
        })
    return {
        "id": s.id,
        "title": s.title,
        "area": s.area_id,
        "area_name": s.area.name,
        "classroom": s.classroom_id,
        "term": TERM_CODES.get(s.term, s.term),
        "academic_year": s.year,
        "entries": rows,
    }


def own_schemes(user):
    qs = SchemeOfWork.objects.select_related("area")
    if user.is_staff or user.is_superuser:
        return qs
    return qs.filter(teacher__user=user)


class ToolsView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherOrStaff]


class CatalogView(ToolsView):
    def get(self, request):
        areas = CurriculumArea.objects.prefetch_related(
            "strands__sub_strands__resources", "resources"
        )
        return Response({
            "curriculum_areas": CurriculumAreaSerializer(areas, many=True).data,
            "calendar_events": SchoolCalendarEventSerializer(
                SchoolCalendarEvent.objects.all(), many=True
            ).data,
            "classrooms": list(Classroom.objects.order_by("name").values("id", "name")),
        })


class SchemeListView(ToolsView):
    def get(self, request):
        p = request.query_params
        qs = own_schemes(request.user)
        try:
            if p.get("area"):
                qs = qs.filter(area_id=int(p["area"]))
            if p.get("classroom"):
                qs = qs.filter(classroom_id=int(p["classroom"]))
            if p.get("academic_year"):
                qs = qs.filter(year=int(p["academic_year"]))
        except ValueError:
            raise ValidationError({"error": "Invalid filter."})
        if p.get("term"):
            qs = qs.filter(term=TERMS.get(p["term"], p["term"]))
        return Response([scheme_data(s) for s in qs])

    def post(self, request):
        data = request.data
        teacher = Teacher.objects.filter(user=request.user).first()
        if teacher is None:
            raise ValidationError({"error": "This account has no Teacher record."})

        area = CurriculumArea.objects.filter(pk=data.get("area") or 0).first()
        if area is None or not area.strands.filter(sub_strands__isnull=False).exists():
            raise ValidationError({"error": (
                f"No curriculum loaded for {data.get('grade_label')} "
                f"{data.get('area_name')}. Seed it first."
            )})
        classroom = get_object_or_404(Classroom, pk=data.get("classroom"))

        try:
            year = int(data.get("academic_year"))
            lessons = int(data.get("lessons_per_week") or 5)
            start = parse_date(str(data.get("start_date")))
            end = parse_date(str(data.get("end_date")))
        except (TypeError, ValueError):
            raise ValidationError({"error": "Check the year, dates and lessons per week."})
        if not start or not end:
            raise ValidationError({"error": "Start and end dates are required."})
        term = TERMS.get(data.get("term"), data.get("term"))

        try:
            # A failure anywhere in this block saves nothing
            with transaction.atomic():
                scheme, _ = SchemeOfWork.objects.get_or_create(
                    classroom=classroom, area=area, term=term, year=year,
                    defaults={
                        "teacher": teacher,
                        "title": f"{area.grade_label} {area.name} - {term} {year}",
                        "school_name": data.get("school_name")
                        or "Ngegu Primary & Junior School",
                        "teacher_gender": data.get("teacher_gender") or "",
                        "start_date": start,
                        "end_date": end,
                        "lessons_per_week": lessons,
                    },
                )
                if scheme.teacher_id != teacher.id:
                    raise ValidationError(
                        {"error": "Another teacher already has this scheme."}
                    )
                if not generate_scheme_entries(scheme):
                    raise ValidationError(
                        {"error": "No teaching days between those dates."}
                    )
        except DjangoValidationError as exc:
            raise ValidationError({"error": " ".join(exc.messages)})
        return Response(scheme_data(scheme), status=201)


class SchemeDetailView(ToolsView):
    def get(self, request, pk):
        return Response(scheme_data(get_object_or_404(own_schemes(request.user), pk=pk)))


class SchemeEntryView(ToolsView):
    def patch(self, request, pk):
        entry = get_object_or_404(
            SchemeWeekEntry, pk=pk, scheme__in=own_schemes(request.user)
        )
        fields = {
            "specific_learning_outcomes": "specific_learning_outcomes",
            "learning_experiences": "learning_experiences",
            "assessment_method": "assessment_methods",
            "reflection": "reflection",
        }
        for sent, field in fields.items():
            if sent in request.data:
                setattr(entry, field, str(request.data[sent] or ""))
        entry.save()
        return Response(entry_data(entry))


urlpatterns = [
    path("catalog/", CatalogView.as_view()),
    path("schemes/", SchemeListView.as_view()),
    path("schemes/<int:pk>/", SchemeDetailView.as_view()),
    path("schemes/<int:pk>/export-pdf/", SchemeOfWorkViewSet.as_view({"get": "export_scheme"})),
    path("scheme-entries/<int:pk>/", SchemeEntryView.as_view()),
]