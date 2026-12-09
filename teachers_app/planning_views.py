from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from admin_app.models import Classroom, StudentProfile
from .ai_service import generate_lesson_plan_draft
from .models import (
    CurriculumArea,
    CurriculumSubStrand,
    LearnerProgressRecord,
    LessonPlan,
    RecordOfWorkEntry,
    ReferenceResource,
    SchemeOfWork,
    SchemeWeekEntry,
    SchoolCalendarEvent,
    Teacher,
)
from .serializers import (
    CurriculumAreaSerializer,
    LearnerProgressRecordSerializer,
    LessonPlanSerializer,
    RecordOfWorkEntrySerializer,
    SchemeOfWorkSerializer,
    SchemeWeekEntrySerializer,
    SchoolCalendarEventSerializer,
)


def _get_teacher(user):
    if not user or not user.is_authenticated:
        return None
    teacher = getattr(user, "teacher_profile", None)
    if isinstance(teacher, Teacher):
        return teacher
    return Teacher.objects.filter(user=user).first()


def _find_blocking_event(target_date, events):
    for ev in events:
        if ev.blocks_teaching and ev.start_date <= target_date <= ev.end_date:
            return ev
    return None


def _build_scheme_entries(scheme, events):
    sub_strands = list(
        CurriculumSubStrand.objects.filter(strand__area=scheme.area)
        .select_related("strand")
        .order_by("strand__order", "strand__id", "order", "id")
    )
    default_resources = list(
        ReferenceResource.objects.filter(area=scheme.area).order_by("id")[:2]
    )

    expanded_units = []
    for sub in sub_strands:
        count = max(1, int(sub.suggested_lessons or 1))
        for _ in range(count):
            expanded_units.append(sub)

    weekdays = []
    cur = scheme.start_date
    while cur <= scheme.end_date:
        if cur.weekday() < 5:
            weekdays.append(cur)
        cur += timedelta(days=1)

    lessons_per_week = max(1, min(int(scheme.lessons_per_week or 5), 10))
    entries_to_create = []
    unit_idx = 0

    for idx, day in enumerate(weekdays):
        week_num = (idx // lessons_per_week) + 1
        lesson_num = (idx % lessons_per_week) + 1
        blocking_ev = _find_blocking_event(day, events)

        if blocking_ev:
            entries_to_create.append(
                SchemeWeekEntry(
                    scheme=scheme,
                    week_number=week_num,
                    lesson_number=lesson_num,
                    planned_date=day,
                    is_holiday_or_break=True,
                    break_label=f"{blocking_ev.title} ({blocking_ev.get_event_type_display()})",
                    sub_strand=None,
                    specific_learning_outcomes="",
                    learning_experiences="",
                    assessment_method="",
                )
            )
            continue

        sub = expanded_units[unit_idx] if unit_idx < len(expanded_units) else None
        if sub is not None:
            unit_idx += 1

        entries_to_create.append(
            SchemeWeekEntry(
                scheme=scheme,
                week_number=week_num,
                lesson_number=lesson_num,
                planned_date=day,
                is_holiday_or_break=False,
                break_label="",
                sub_strand=sub,
                specific_learning_outcomes=sub.learning_outcomes if sub else "",
                learning_experiences=sub.suggested_activities if sub else "",
                assessment_method="Observation, Oral Questions & Learner Checklist",
            )
        )

    created = SchemeWeekEntry.objects.bulk_create(entries_to_create)
    if default_resources:
        for entry in created:
            if not entry.is_holiday_or_break and entry.sub_strand_id:
                entry.reference_resources.set(default_resources)
    return created


class TeacherCurriculumCatalogView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        year = request.query_params.get("year")
        term = request.query_params.get("term")
        level = request.query_params.get("level")
        grade = request.query_params.get("grade")

        areas_qs = CurriculumArea.objects.prefetch_related(
            "strands__sub_strands__resources", "resources"
        )
        if level and level != "ALL":
            areas_qs = areas_qs.filter(level_label__iexact=level)
        if grade and grade != "ALL":
            areas_qs = areas_qs.filter(grade_label__iexact=grade)

        cal_qs = SchoolCalendarEvent.objects.all()
        if year:
            cal_qs = cal_qs.filter(academic_year=year)
        if term and term != "ALL":
            cal_qs = cal_qs.filter(term=term)

        classrooms_qs = Classroom.objects.order_by("id")

        return Response(
            {
                "classrooms": [{"id": c.id, "name": c.name} for c in classrooms_qs],
                "curriculum_areas": CurriculumAreaSerializer(areas_qs, many=True).data,
                "calendar_events": SchoolCalendarEventSerializer(cal_qs, many=True).data,
            }
        )


class SchemeOfWorkListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SchemeOfWorkSerializer

    def get_queryset(self):
        qs = SchemeOfWork.objects.select_related(
            "teacher__user", "classroom", "area"
        ).prefetch_related("entries__sub_strand__strand", "entries__reference_resources")
        teacher = _get_teacher(self.request.user)
        if teacher and not self.request.user.is_staff:
            qs = qs.filter(teacher=teacher)
        classroom_id = self.request.query_params.get("classroom")
        if classroom_id:
            qs = qs.filter(classroom_id=classroom_id)
        area_id = self.request.query_params.get("area")
        if area_id:
            qs = qs.filter(area_id=area_id)
        academic_year = self.request.query_params.get("academic_year")
        if academic_year:
            qs = qs.filter(academic_year=academic_year)
        term = self.request.query_params.get("term")
        if term:
            qs = qs.filter(term=term)
        return qs

    @transaction.atomic
    def perform_create(self, serializer):
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied("Authenticated user does not have a Teacher profile.")
        scheme = serializer.save(teacher=teacher)
        events = list(
            SchoolCalendarEvent.objects.filter(
                academic_year=scheme.academic_year,
                term=scheme.term,
            )
        )
        _build_scheme_entries(scheme, events)


class SchemeOfWorkDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SchemeOfWorkSerializer
    queryset = SchemeOfWork.objects.prefetch_related(
        "entries__sub_strand__strand", "entries__reference_resources"
    )


class SchemeWeekEntryUpdateView(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SchemeWeekEntrySerializer
    queryset = SchemeWeekEntry.objects.all()


class LessonPlanListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LessonPlanSerializer

    def get_queryset(self):
        qs = LessonPlan.objects.select_related("teacher__user", "classroom", "sub_strand")
        teacher = _get_teacher(self.request.user)
        if teacher and not self.request.user.is_staff:
            qs = qs.filter(teacher=teacher)
        classroom_id = self.request.query_params.get("classroom")
        if classroom_id:
            qs = qs.filter(classroom_id=classroom_id)
        return qs

    def perform_create(self, serializer):
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied("Authenticated user does not have a Teacher profile.")
        entry = serializer.validated_data.get("scheme_entry")
        sub_strand = serializer.validated_data.get("sub_strand") or (
            entry.sub_strand if entry else None
        )
        objectives = serializer.validated_data.get("learning_objectives") or (
            entry.specific_learning_outcomes if entry else ""
        )
        serializer.save(
            teacher=teacher,
            sub_strand=sub_strand,
            learning_objectives=objectives
            or "By the end of the lesson, learners should achieve the sub-strand outcomes.",
        )


class LessonPlanDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LessonPlanSerializer
    queryset = LessonPlan.objects.select_related("teacher__user", "classroom", "sub_strand")


class LessonPlanAIDraftView(APIView):
    """Drafts a CBC lesson plan using ai_service.generate_lesson_plan_draft."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        classroom_id = request.data.get("classroom")
        area_id = request.data.get("area")
        sub_strand_id = request.data.get("sub_strand")
        duration = int(request.data.get("duration_minutes") or 35)
        school_name = str(request.data.get("school_name") or "").strip()

        classroom = Classroom.objects.filter(pk=classroom_id).first() if classroom_id else None
        area = CurriculumArea.objects.filter(pk=area_id).first() if area_id else None
        sub_strand = (
            CurriculumSubStrand.objects.select_related("strand", "strand__area")
            .filter(pk=sub_strand_id)
            .first()
            if sub_strand_id
            else None
        )
        if not area and sub_strand and sub_strand.strand_id:
            area = sub_strand.strand.area

        result = generate_lesson_plan_draft(
            sub_strand_title=sub_strand.title if sub_strand else "",
            strand_title=sub_strand.strand.title if sub_strand and sub_strand.strand_id else "",
            area_name=area.name if area else "",
            grade_label=area.grade_label if area else "",
            class_name=classroom.name if classroom else "",
            learning_outcomes=sub_strand.learning_outcomes if sub_strand else "",
            key_inquiry_questions=sub_strand.key_inquiry_questions if sub_strand else "",
            suggested_activities=sub_strand.suggested_activities if sub_strand else "",
            duration_minutes=duration,
            school_name=school_name,
        )
        return Response(result, status=status.HTTP_200_OK)


class RecordOfWorkListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RecordOfWorkEntrySerializer

    def get_queryset(self):
        qs = RecordOfWorkEntry.objects.select_related(
            "teacher__user", "classroom", "area", "sub_strand"
        )
        teacher = _get_teacher(self.request.user)
        if teacher and not self.request.user.is_staff:
            qs = qs.filter(teacher=teacher)
        classroom_id = self.request.query_params.get("classroom")
        if classroom_id:
            qs = qs.filter(classroom_id=classroom_id)
        area_id = self.request.query_params.get("area")
        if area_id:
            qs = qs.filter(area_id=area_id)
        return qs

    def perform_create(self, serializer):
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied("Authenticated user does not have a Teacher profile.")
        serializer.save(teacher=teacher)


class RecordOfWorkDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RecordOfWorkEntrySerializer
    queryset = RecordOfWorkEntry.objects.select_related(
        "teacher__user", "classroom", "area", "sub_strand"
    )


class LearnerProgressBulkView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        classroom_id = request.query_params.get("classroom")
        area_id = request.query_params.get("area")
        sub_strand_id = request.query_params.get("sub_strand")
        term = request.query_params.get("term", "T1")
        year = request.query_params.get("year", timezone.localdate().year)

        students = (
            StudentProfile.objects.select_related("user", "classroom")
            .filter(classroom_id=classroom_id)
            .order_by("admission_number")
            if classroom_id
            else StudentProfile.objects.none()
        )

        existing_qs = LearnerProgressRecord.objects.filter(
            classroom_id=classroom_id,
            term=term,
            academic_year=year,
        )
        if area_id:
            existing_qs = existing_qs.filter(area_id=area_id)
        if sub_strand_id:
            existing_qs = existing_qs.filter(sub_strand_id=sub_strand_id)
        else:
            existing_qs = existing_qs.filter(sub_strand__isnull=True)

        existing_map = {rec.student_id: rec for rec in existing_qs}

        roster = []
        for st in students:
            rec = existing_map.get(st.id)
            u = st.user
            full_name = (
                " ".join(p for p in [u.first_name, st.surname, u.last_name] if p).strip()
                or u.username
            )
            roster.append(
                {
                    "student_id": st.id,
                    "student_name": full_name,
                    "admission_number": st.admission_number,
                    "rating_or_level": rec.rating_or_level if rec else "ME",
                    "score_percent": (
                        str(rec.score_percent)
                        if rec and rec.score_percent is not None
                        else ""
                    ),
                    "teacher_comment": rec.teacher_comment if rec else "",
                }
            )

        return Response({"roster": roster})

    @transaction.atomic
    def post(self, request):
        classroom_id = request.data.get("classroom")
        area_id = request.data.get("area")
        sub_strand_id = request.data.get("sub_strand") or None
        term = request.data.get("term", "T1")
        academic_year = int(request.data.get("academic_year", timezone.localdate().year))
        records = request.data.get("records", [])

        if not classroom_id or not area_id:
            return Response(
                {"detail": "classroom and area are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        classroom = get_object_or_404(Classroom, pk=classroom_id)
        area = get_object_or_404(CurriculumArea, pk=area_id)
        sub_strand = (
            get_object_or_404(CurriculumSubStrand, pk=sub_strand_id)
            if sub_strand_id
            else None
        )

        saved = []
        for item in records:
            student = get_object_or_404(StudentProfile, pk=item["student_id"])
            score_raw = item.get("score_percent")
            score_val = None if score_raw in (None, "") else round(float(score_raw), 2)
            obj, _ = LearnerProgressRecord.objects.update_or_create(
                student=student,
                area=area,
                sub_strand=sub_strand,
                term=term,
                academic_year=academic_year,
                defaults={
                    "classroom": classroom,
                    "rating_or_level": (item.get("rating_or_level") or "ME").strip(),
                    "score_percent": score_val,
                    "teacher_comment": (item.get("teacher_comment") or "").strip(),
                    "assessed_on": timezone.localdate(),
                },
            )
            saved.append(obj)

        return Response(
            {
                "saved_count": len(saved),
                "records": LearnerProgressRecordSerializer(saved, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )