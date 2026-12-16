from rest_framework import serializers

from student_app.models import AssignmentSubmission, ExamSubmission

from .models import (
    Assignment_post,
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
    Exam_post,
    LessonPlan,
    RecordOfWork,
    ReferenceResource,
    SchemeOfWork,
    SchemeWeekEntry,
    SchoolCalendarEvent,
    StudentMark,
    Teacher,
    TeacherAttendance,
    TeacherRevisionMaterial,
)
from .services.lesson_plan_builder import build_lesson_plan_from_entry
from .services.record_of_work_sync import sync_record_of_work_from_entry
from .services.scheme_generator import generate_scheme_entries


class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = "__all__"


class TeacherRevisionMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherRevisionMaterial
        fields = ["id", "title", "description", "class_name", "file", "uploaded_at"]


class AssignmentSerializer(serializers.ModelSerializer):
    has_marking_scheme = serializers.SerializerMethodField()

    class Meta:
        model = Assignment_post
        fields = "__all__"
        read_only_fields = ["teacher"]
        extra_kwargs = {
            "marking_scheme_file": {"write_only": True, "required": False},
            "marking_scheme_text": {"write_only": True, "required": False},
        }

    def get_has_marking_scheme(self, obj):
        return bool(obj.marking_scheme_file or obj.marking_scheme_text)


class ExamPostSerializer(serializers.ModelSerializer):
    has_marking_scheme = serializers.SerializerMethodField()

    class Meta:
        model = Exam_post
        fields = "__all__"
        read_only_fields = ["teacher"]
        extra_kwargs = {
            "marking_scheme_file": {"write_only": True, "required": False},
            "marking_scheme_text": {"write_only": True, "required": False},
        }

    def get_has_marking_scheme(self, obj):
        return bool(obj.marking_scheme_file or obj.marking_scheme_text)


# --- UPDATED: Full visibility for grading assignments ---
class AssignmentGradeSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)
    student_username = serializers.CharField(source="student.username", read_only=True)
    assignment_title = serializers.CharField(source="assignment.title", read_only=True)
    assignment_description = serializers.CharField(
        source="assignment.description", read_only=True
    )
    learning_area = serializers.CharField(
        source="assignment.course_name", default="General", read_only=True
    )
    has_marking_scheme = serializers.SerializerMethodField()

    class Meta:
        model = AssignmentSubmission
        fields = [
            "id",
            "assignment",
            "assignment_title",
            "assignment_description",
            "learning_area",
            "student",
            "student_name",
            "student_username",
            "answer_text",
            "file",
            "submitted_at",
            "grade",
            "grade_description",
            "has_marking_scheme",
        ]
        read_only_fields = ["student", "assignment", "submitted_at"]

    def get_has_marking_scheme(self, obj):
        t = obj.assignment
        return bool(t and (t.marking_scheme_file or t.marking_scheme_text))


# --- UPDATED: Full visibility for grading exams ---
class ExamGradeSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)
    student_username = serializers.CharField(source="student.username", read_only=True)
    exam_title = serializers.CharField(source="exam.title", read_only=True)
    exam_description = serializers.CharField(source="exam.description", read_only=True)
    learning_area = serializers.CharField(
        source="exam.course_name", default="General", read_only=True
    )
    has_marking_scheme = serializers.SerializerMethodField()

    class Meta:
        model = ExamSubmission
        fields = [
            "id",
            "exam",
            "exam_title",
            "exam_description",
            "learning_area",
            "student",
            "student_name",
            "student_username",
            "answers_json",
            "file",
            "submitted_at",
            "score",
            "grade_description",
            "has_marking_scheme",
        ]
        read_only_fields = ["student", "exam", "submitted_at"]

    def get_has_marking_scheme(self, obj):
        t = obj.exam
        return bool(t and (t.marking_scheme_file or t.marking_scheme_text))


class TeacherAttendanceSerializer(serializers.ModelSerializer):
    teacher_name = serializers.SerializerMethodField()
    surname = serializers.CharField(source="teacher.surname", read_only=True)
    first_name = serializers.CharField(source="teacher.user.first_name", read_only=True)
    tsc_number = serializers.CharField(source="teacher.tsc_number", read_only=True)
    teacher_id = serializers.IntegerField(source="teacher.id", read_only=True)
    timestamp = serializers.DateTimeField(source="check_in_time", read_only=True)
    clock_out = serializers.DateTimeField(source="check_out_time", read_only=True)

    class Meta:
        model = TeacherAttendance
        fields = "__all__"

    def get_teacher_name(self, obj):
        if not obj.teacher or not getattr(obj.teacher, "user", None):
            return "Unknown Teacher"
        parts = [
            obj.teacher.user.first_name,
            getattr(obj.teacher, "surname", ""),
            obj.teacher.user.last_name,
        ]
        return " ".join(p for p in parts if p)


class StudentMarkSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentMark
        fields = "__all__"


# =====================================================================
# RATIONALIZED CURRICULUM & CALENDAR SERIALIZERS
# =====================================================================


class SchoolCalendarEventSerializer(serializers.ModelSerializer):
    event_type_display = serializers.CharField(
        source="get_event_type_display", read_only=True
    )

    class Meta:
        model = SchoolCalendarEvent
        fields = [
            "id",
            "academic_year",
            "term",
            "title",
            "event_type",
            "event_type_display",
            "start_date",
            "end_date",
            "blocks_teaching",
            "notes",
        ]


class ReferenceResourceSerializer(serializers.ModelSerializer):
    resource_type_display = serializers.CharField(
        source="get_resource_type_display", read_only=True
    )

    class Meta:
        model = ReferenceResource
        fields = [
            "id",
            "area",
            "sub_strand",
            "title",
            "author_or_publisher",
            "resource_type",
            "resource_type_display",
            "notes_content",
            "url_or_reference",
        ]


class CurriculumSubStrandSerializer(serializers.ModelSerializer):
    strand_title = serializers.CharField(source="strand.title", read_only=True)
    resources = ReferenceResourceSerializer(many=True, read_only=True)

    class Meta:
        model = CurriculumSubStrand
        fields = [
            "id",
            "strand",
            "strand_title",
            "order",
            "title",
            "learning_outcomes",
            "key_inquiry_questions",
            "suggested_activities",
            "assessment_methods",
            "suggested_resources",
            "non_formal_activities",
            "suggested_lessons",
            "resources",
        ]


class CurriculumStrandSerializer(serializers.ModelSerializer):
    sub_strands = CurriculumSubStrandSerializer(many=True, read_only=True)

    class Meta:
        model = CurriculumStrand
        fields = ["id", "area", "order", "title", "sub_strands"]


class CurriculumAreaSerializer(serializers.ModelSerializer):
    strands = CurriculumStrandSerializer(many=True, read_only=True)
    resources = ReferenceResourceSerializer(many=True, read_only=True)

    class Meta:
        model = CurriculumArea
        fields = [
            "id",
            "level_label",
            "grade_label",
            "name",
            "is_rationalized",
            "curriculum_version",
            "strands",
            "resources",
        ]


# =====================================================================
# SCHEME OF WORK SERIALIZERS
# =====================================================================


class SchemeWeekEntrySerializer(serializers.ModelSerializer):
    sub_strand_title = serializers.CharField(source="sub_strand.title", read_only=True)
    strand_title = serializers.CharField(source="sub_strand.strand.title", read_only=True)

    class Meta:
        model = SchemeWeekEntry
        fields = [
            "id",
            "scheme",
            "week_number",
            "lesson_number",
            "week_start_date",
            "sub_strand",
            "sub_strand_title",
            "strand_title",
            "knowledge_outcome",
            "skill_outcome",
            "attitude_outcome",
            "specific_learning_outcomes",
            "learning_experiences",
            "key_inquiry_questions",
            "assessment_methods",
            "reflection",
            "remarks",
            "reference_resources",
        ]
        read_only_fields = ["scheme"]

    def validate(self, attrs):
        raw = (
            attrs.get(
                "specific_learning_outcomes",
                getattr(self.instance, "specific_learning_outcomes", ""),
            )
            or ""
        ).strip()
        if raw:
            item_markers = [
                line.strip()
                for line in raw.splitlines()
                if line.strip()[:2].lower() in {"a)", "b)", "c)", "d)", "e)"}
                or line.strip().startswith(("-", "•", "*"))
            ]
            if len(item_markers) > 3:
                raise serializers.ValidationError(
                    {
                        "specific_learning_outcomes": (
                            "Only three learning outcomes are allowed: "
                            "knowledge, skills, and attitude."
                        )
                    }
                )
        return attrs

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        if (instance.reflection or "").strip():
            sync_record_of_work_from_entry(instance)
        return instance


class SchemeOfWorkSerializer(serializers.ModelSerializer):
    area_name = serializers.CharField(source="area.name", read_only=True)
    grade_label = serializers.CharField(source="area.grade_label", read_only=True)
    classroom_name = serializers.CharField(source="classroom.name", read_only=True)
    teacher_name = serializers.SerializerMethodField()
    teacher_tsc = serializers.CharField(source="teacher.tsc_number", read_only=True)
    entries_count = serializers.IntegerField(source="week_entries.count", read_only=True)

    class Meta:
        model = SchemeOfWork
        fields = [
            "id",
            "teacher",
            "teacher_name",
            "teacher_tsc",
            "teacher_gender",
            "classroom",
            "classroom_name",
            "area",
            "area_name",
            "grade_label",
            "title",
            "school_name",
            "term",
            "year",
            "start_date",
            "end_date",
            "lessons_per_week",
            "entries_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def get_teacher_name(self, obj):
        if obj.teacher and obj.teacher.name:
            return obj.teacher.name
        user = getattr(obj.teacher, "user", None)
        if user:
            return user.get_full_name() or user.username
        return ""


class SchemeOfWorkDetailSerializer(SchemeOfWorkSerializer):
    week_entries = SchemeWeekEntrySerializer(many=True, read_only=True)
    auto_generate_entries = serializers.BooleanField(
        write_only=True, default=True, required=False
    )

    class Meta(SchemeOfWorkSerializer.Meta):
        fields = SchemeOfWorkSerializer.Meta.fields + [
            "week_entries",
            "auto_generate_entries",
        ]

    def validate(self, attrs):
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))
        lessons_per_week = attrs.get(
            "lessons_per_week", getattr(self.instance, "lessons_per_week", 5)
        )

        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError(
                {"end_date": "End date cannot be earlier than start date."}
            )
        if lessons_per_week < 1 or lessons_per_week > 15:
            raise serializers.ValidationError(
                {"lessons_per_week": "Lessons per week must be between 1 and 15."}
            )
        return attrs

    def create(self, validated_data):
        auto_generate = validated_data.pop("auto_generate_entries", True)
        scheme = SchemeOfWork.objects.create(**validated_data)
        if auto_generate:
            generate_scheme_entries(scheme)
        return scheme


# =====================================================================
# LESSON PLAN SERIALIZERS
# =====================================================================


class LessonPlanSerializer(serializers.ModelSerializer):
    total_learners = serializers.IntegerField(read_only=True)
    learning_area = serializers.CharField(
        source="scheme_entry.scheme.area.name", read_only=True
    )
    grade_label = serializers.CharField(
        source="scheme_entry.scheme.area.grade_label", read_only=True
    )
    strand_title = serializers.CharField(
        source="sub_strand.strand.title", read_only=True
    )
    sub_strand_title = serializers.CharField(
        source="sub_strand.title", read_only=True
    )
    week_number = serializers.IntegerField(
        source="scheme_entry.week_number", read_only=True
    )
    lesson_number = serializers.IntegerField(
        source="scheme_entry.lesson_number", read_only=True
    )
    teacher_name = serializers.SerializerMethodField()
    tsc_number = serializers.CharField(source="teacher.tsc_number", read_only=True)

    class Meta:
        model = LessonPlan
        fields = [
            "id",
            "scheme_entry",
            "week_number",
            "lesson_number",
            "teacher",
            "teacher_name",
            "tsc_number",
            "classroom",
            "learning_area",
            "grade_label",
            "strand_title",
            "sub_strand",
            "sub_strand_title",
            "school_name",
            "lesson_date",
            "time_slot",
            "year",
            "term",
            "boys_count",
            "girls_count",
            "total_learners",
            "lesson_learning_outcomes",
            "key_inquiry_question",
            "learning_resources",
            "introduction",
            "lesson_development",
            "conclusion",
            "extended_activity",
            "reflection",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "teacher",
            "classroom",
            "sub_strand",
            "year",
            "term",
            "created_at",
            "updated_at",
        ]

    def get_teacher_name(self, obj):
        if obj.teacher and obj.teacher.name:
            return obj.teacher.name
        user = getattr(obj.teacher, "user", None)
        if user:
            return user.get_full_name() or user.username
        return ""

    def create(self, validated_data):
        entry = validated_data.pop("scheme_entry")
        default_school = (
            getattr(entry.scheme, "school_name", "") or "Ngegu Primary & Junior School"
        )
        plan = build_lesson_plan_from_entry(
            entry,
            school_name=validated_data.get("school_name", default_school),
            time_slot=validated_data.get("time_slot", "12.00- 12.40 pm"),
            boys_count=validated_data.get("boys_count", 0),
            girls_count=validated_data.get("girls_count", 0),
            introduction=validated_data.get("introduction", ""),
            lesson_development=validated_data.get("lesson_development", ""),
            conclusion=validated_data.get("conclusion", ""),
            extended_activity=validated_data.get("extended_activity", ""),
            reflection=validated_data.get("reflection", ""),
        )
        changed = False
        if "lesson_date" in validated_data and validated_data["lesson_date"]:
            plan.lesson_date = validated_data["lesson_date"]
            changed = True
        for field in (
            "school_name",
            "lesson_learning_outcomes",
            "key_inquiry_question",
            "learning_resources",
            "introduction",
            "lesson_development",
            "conclusion",
            "extended_activity",
            "reflection",
        ):
            if field in validated_data and validated_data[field] != "":
                setattr(plan, field, validated_data[field])
                changed = True
        if changed:
            plan.full_clean()
            plan.save()
        return plan


# =====================================================================
# RECORD OF WORK SERIALIZERS
# =====================================================================


class RecordOfWorkSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    learning_area = serializers.CharField(source="scheme.area.name", read_only=True)
    grade_label = serializers.CharField(source="scheme.area.grade_label", read_only=True)
    classroom_name = serializers.CharField(source="classroom.name", read_only=True)
    strand_title = serializers.CharField(source="sub_strand.strand.title", read_only=True)
    sub_strand_title = serializers.CharField(source="sub_strand.title", read_only=True)
    teacher_name = serializers.SerializerMethodField()

    class Meta:
        model = RecordOfWork
        fields = [
            "id",
            "scheme",
            "scheme_entry",
            "lesson_plan",
            "teacher",
            "teacher_name",
            "classroom",
            "classroom_name",
            "learning_area",
            "grade_label",
            "strand_title",
            "sub_strand",
            "sub_strand_title",
            "week_number",
            "lesson_number",
            "term",
            "year",
            "date_taught",
            "status",
            "status_display",
            "work_covered",
            "reflection",
            "remarks",
            "auto_copied",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "scheme",
            "teacher",
            "classroom",
            "sub_strand",
            "week_number",
            "lesson_number",
            "term",
            "year",
            "auto_copied",
            "created_at",
            "updated_at",
        ]

    def get_teacher_name(self, obj):
        if obj.teacher and obj.teacher.name:
            return obj.teacher.name
        user = getattr(obj.teacher, "user", None)
        if user:
            return user.get_full_name() or user.username
        return ""

class SchemeOfWorkListSerializer(serializers.ModelSerializer):
    area_name = serializers.CharField(source="area.name", read_only=True)
    grade_label = serializers.CharField(source="area.grade_label", read_only=True)
    classroom_name = serializers.CharField(source="classroom.name", read_only=True)
    teacher_name = serializers.SerializerMethodField()
    entry_count = serializers.IntegerField(source="week_entries.count", read_only=True)

    class Meta:
        model = SchemeOfWork
        fields = [
            "id",
            "teacher",
            "teacher_name",
            "teacher_gender",
            "classroom",
            "classroom_name",
            "area",
            "area_name",
            "grade_label",
            "title",
            "school_name",
            "term",
            "year",
            "start_date",
            "end_date",
            "lessons_per_week",
            "entry_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def get_teacher_name(self, obj):
        if obj.teacher and obj.teacher.name:
            return obj.teacher.name
        user = getattr(obj.teacher, "user", None)
        if user:
            return user.get_full_name() or user.username
        return ""