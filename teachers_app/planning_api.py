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

from admin_app.models import Classroom, StudentProfile

from .models import (
    CurriculumArea,
    CurriculumSubStrand,
    LearnerProgress,
    LessonPlan,
    RecordOfWork,
    SchemeOfWork,
    SchemeWeekEntry,
    SchoolCalendarEvent,
    Teacher,
)
from .permissions import IsTeacherOrStaff
from .serializers import CurriculumAreaSerializer, SchoolCalendarEventSerializer
from .services.scheme_generator import generate_scheme_entries, half_term_breaks
from .views import SchemeOfWorkViewSet, _student_display_name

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


# ---- Lesson plans, records of work, learner progress -------------------------

# Panel status -> model status
ROW_STATUS = {"COVERED": "COVERED", "PARTIAL": "PARTIALLY_COVERED", "CARRIED_FORWARD": "DEFERRED"}
PANEL_STATUS = {model: panel for panel, model in ROW_STATUS.items()}


def number(value, label):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError({"error": f"{label} is missing or invalid."})


def scheme_filters(params, prefix):
    """Turn the panel's area/classroom/term/year into queryset filters."""
    found = {}
    for key, field in (("area", "area_id"), ("classroom", "classroom_id"), ("academic_year", "year")):
        if params.get(key):
            found[prefix + field] = number(params[key], key)
    if params.get("term"):
        found[prefix + "term"] = TERMS.get(params["term"], params["term"])
    return found


def free_entry(user, data, related, on_date):
    """The first scheme lesson for this sub-strand that has no plan/record yet."""
    entries = SchemeWeekEntry.objects.filter(
        scheme__in=own_schemes(user),
        sub_strand_id=number(data.get("sub_strand"), "Sub-strand"),
        **scheme_filters(data, "scheme__"),
    ).select_related("scheme").order_by(
        "scheme__year", "scheme__term", "week_number", "lesson_number"
    )
    free = list(entries.filter(**{f"{related}__isnull": True}))
    if not free:
        raise ValidationError({"error": (
            "Every lesson for this sub-strand already has one."
            if entries.exists()
            else "This sub-strand is not in your scheme for this selection. Generate the scheme first."
        )})
    in_dates = [e for e in free if on_date and e.scheme.start_date <= on_date <= e.scheme.end_date]
    return (in_dates or free)[0]


def save_checked(obj):
    try:
        obj.full_clean()
    except DjangoValidationError as exc:
        raise ValidationError({"error": " ".join(exc.messages)})
    obj.save()


def plan_data(p):
    teacher = p.teacher
    return {
        "id": p.id,
        "school_name": p.school_name,
        "lesson_date": str(p.lesson_date),
        "time_slot": p.time_slot,
        "academic_year": p.year,
        "term": TERM_CODES.get(p.term, p.term),
        "grade_label": p.scheme_entry.scheme.area.grade_label,
        "area_name": p.scheme_entry.scheme.area.name,
        "teacher_name": teacher.name or teacher.user.get_full_name(),
        "tsc_number": teacher.tsc_number,
        "sub_strand": p.sub_strand_id,
        "sub_strand_title": p.sub_strand.title,
        "strand_title": p.sub_strand.strand.title,
        "learning_objectives": p.lesson_learning_outcomes,
        "key_inquiry_question": p.key_inquiry_question,
        "learning_resources": p.learning_resources,
        "introduction": p.introduction,
        "lesson_development": p.lesson_development,
        "conclusion": p.conclusion,
        "extended_activity": p.extended_activity,
        "reflection": p.reflection,
        "roll_boys": p.boys_count,
        "roll_girls": p.girls_count,
    }


class LessonPlanListView(ToolsView):
    def get(self, request):
        plans = LessonPlan.objects.filter(
            scheme_entry__scheme__in=own_schemes(request.user),
            **scheme_filters(request.query_params, "scheme_entry__scheme__"),
        ).select_related(
            "teacher__user", "sub_strand__strand", "scheme_entry__scheme__area"
        )
        return Response([plan_data(p) for p in plans])

    def post(self, request):
        data = request.data
        lesson_date = parse_date(str(data.get("lesson_date")))
        entry = free_entry(request.user, data, "lesson_plan", lesson_date)
        scheme = entry.scheme
        text = lambda key: str(data.get(key) or "")
        plan = LessonPlan(
            scheme_entry=entry,
            teacher=scheme.teacher,
            classroom=scheme.classroom,
            sub_strand=entry.sub_strand,
            year=scheme.year,
            term=scheme.term,
            lesson_date=lesson_date,
            school_name=text("school_name") or scheme.school_name,
            time_slot=text("time_slot") or "12.00 - 12.40 pm",
            boys_count=number(data.get("roll_boys") or 0, "Boys"),
            girls_count=number(data.get("roll_girls") or 0, "Girls"),
            lesson_learning_outcomes=text("learning_objectives"),
            key_inquiry_question=text("key_inquiry_question"),
            learning_resources=text("learning_resources"),
            introduction=text("introduction"),
            lesson_development=text("lesson_development"),
            conclusion=text("conclusion"),
            extended_activity=text("extended_activity"),
            reflection=text("reflection"),
        )
        save_checked(plan)
        return Response(plan_data(plan), status=201)


class LessonPlanDetailView(ToolsView):
    def delete(self, request, pk):
        get_object_or_404(
            LessonPlan, pk=pk, scheme_entry__scheme__in=own_schemes(request.user)
        ).delete()
        return Response(status=204)


def record_data(r):
    return {
        "id": r.id,
        "date_taught": str(r.date_taught),
        "topic_or_work_done": r.work_covered,
        "status": PANEL_STATUS.get(r.status, r.status),
        "remarks": r.remarks,
    }


class RecordListView(ToolsView):
    def get(self, request):
        records = RecordOfWork.objects.filter(
            scheme__in=own_schemes(request.user),
            **scheme_filters(request.query_params, "scheme__"),
        )
        return Response([record_data(r) for r in records])

    def post(self, request):
        data = request.data
        date_taught = parse_date(str(data.get("date_taught")))
        entry = free_entry(request.user, data, "record_of_work", date_taught)
        scheme = entry.scheme
        record = RecordOfWork(
            scheme=scheme,
            scheme_entry=entry,
            lesson_plan=getattr(entry, "lesson_plan", None),
            teacher=scheme.teacher,
            classroom=scheme.classroom,
            sub_strand=entry.sub_strand,
            week_number=entry.week_number,
            lesson_number=entry.lesson_number,
            term=scheme.term,
            year=scheme.year,
            date_taught=date_taught,
            status=ROW_STATUS.get(data.get("status"), "COVERED"),
            work_covered=str(data.get("topic_or_work_done") or ""),
            remarks=str(data.get("remarks") or ""),
        )
        save_checked(record)
        return Response(record_data(record), status=201)


class RecordDetailView(ToolsView):
    def delete(self, request, pk):
        get_object_or_404(
            RecordOfWork, pk=pk, scheme__in=own_schemes(request.user)
        ).delete()
        return Response(status=204)


def progress_key(data):
    """The fields that identify one assessment, apart from the learner."""
    sub_id = data.get("sub_strand")
    return {
        "area": get_object_or_404(CurriculumArea, pk=number(data.get("area"), "Learning area")),
        "sub_strand": get_object_or_404(CurriculumSubStrand, pk=number(sub_id, "Sub-strand"))
        if sub_id else None,
        "term": TERMS.get(data.get("term"), data.get("term")),
        "year": number(data.get("academic_year") or data.get("year"), "Year"),
    }


class LearnerProgressView(ToolsView):
    def get(self, request):
        params = request.query_params
        students = StudentProfile.objects.filter(
            classroom_id=number(params.get("classroom"), "Class")
        ).select_related("user").order_by("admission_number")
        saved = {}
        if params.get("area"):
            saved = {
                p.student_id: p
                for p in LearnerProgress.objects.filter(student__in=students, **progress_key(params))
            }
        roster = []
        for s in students:
            p = saved.get(s.id)
            roster.append({
                "student_id": s.id,
                "student_name": _student_display_name(s),
                "admission_number": s.admission_number,
                "gender": getattr(s, "gender", "") or "",
                "rating_or_level": p.rating if p else "",
                "score_percent": float(p.score_percent) if p and p.score_percent is not None else None,
                "teacher_comment": p.teacher_comment if p else "",
            })
        return Response({"roster": roster})

    def post(self, request):
        key = progress_key(request.data)
        in_class = set(StudentProfile.objects.filter(
            classroom_id=number(request.data.get("classroom"), "Class")
        ).values_list("id", flat=True))
        saved = 0
        with transaction.atomic():
            for row in request.data.get("records") or []:
                student_id = number(row.get("student_id"), "Learner")
                if student_id not in in_class:
                    continue
                score = row.get("score_percent")
                if score in ("", None):
                    score = None
                else:
                    try:
                        score = round(float(score), 2)
                    except (TypeError, ValueError):
                        raise ValidationError({"error": "Scores must be numbers."})
                    if not 0 <= score <= 100:
                        raise ValidationError({"error": "Scores must be from 0 to 100."})
                LearnerProgress.objects.update_or_create(
                    student_id=student_id,
                    **key,
                    defaults={
                        "rating": str(row.get("rating_or_level") or "ME")[:2],
                        "score_percent": score,
                        "teacher_comment": str(row.get("teacher_comment") or ""),
                    },
                )
                saved += 1
        return Response({"saved": saved})


urlpatterns = [
    path("lesson-plans/", LessonPlanListView.as_view()),
    path("lesson-plans/<int:pk>/", LessonPlanDetailView.as_view()),
    path("records-of-work/", RecordListView.as_view()),
    path("records-of-work/<int:pk>/", RecordDetailView.as_view()),
    path("learner-progress/", LearnerProgressView.as_view()),
    path("catalog/", CatalogView.as_view()),
    path("schemes/", SchemeListView.as_view()),
    path("schemes/<int:pk>/", SchemeDetailView.as_view()),
    path("schemes/<int:pk>/export-pdf/", SchemeOfWorkViewSet.as_view({"get": "export_scheme"})),
    path("scheme-entries/<int:pk>/", SchemeEntryView.as_view()),
]