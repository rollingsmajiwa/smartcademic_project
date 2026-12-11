from rest_framework import serializers
from student_app.models import AssignmentSubmission, ExamSubmission
from .models import (
    Assignment_post,
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
    Exam_post,
    LearnerProgressRecord,
    LessonPlan,
    RecordOfWorkEntry,
    ReferenceResource,
    SchemeOfWork,
    SchemeWeekEntry,
    SchoolCalendarEvent,
    StudentMark,
    Teacher,
    TeacherAttendance,
    TeacherRevisionMaterial,
)


class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = '__all__'


class TeacherRevisionMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherRevisionMaterial
        fields = ['id', 'title', 'description', 'class_name', 'file', 'uploaded_at']


class AssignmentSerializer(serializers.ModelSerializer):
    has_marking_scheme = serializers.SerializerMethodField()

    class Meta:
        model = Assignment_post
        fields = '__all__'
        read_only_fields = ['teacher']
        extra_kwargs = {
            'marking_scheme_file': {'write_only': True, 'required': False},
            'marking_scheme_text': {'write_only': True, 'required': False},
        }

    def get_has_marking_scheme(self, obj):
        return bool(obj.marking_scheme_file or obj.marking_scheme_text)


class ExamPostSerializer(serializers.ModelSerializer):
    has_marking_scheme = serializers.SerializerMethodField()

    class Meta:
        model = Exam_post
        fields = '__all__'
        read_only_fields = ['teacher']
        extra_kwargs = {
            'marking_scheme_file': {'write_only': True, 'required': False},
            'marking_scheme_text': {'write_only': True, 'required': False},
        }

    def get_has_marking_scheme(self, obj):
        return bool(obj.marking_scheme_file or obj.marking_scheme_text)


# --- UPDATED: Full visibility for grading assignments ---
class AssignmentGradeSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    student_username = serializers.CharField(source='student.username', read_only=True)
    assignment_title = serializers.CharField(source='assignment.title', read_only=True)
    assignment_description = serializers.CharField(source='assignment.description', read_only=True)
    learning_area = serializers.CharField(source='assignment.course_name', default='General', read_only=True)
    has_marking_scheme = serializers.SerializerMethodField()

    class Meta:
        model = AssignmentSubmission
        fields = [
            'id', 'assignment', 'assignment_title', 'assignment_description',
            'learning_area', 'student', 'student_name', 'student_username',
            'answer_text', 'file', 'submitted_at', 'grade', 'grade_description',
            'has_marking_scheme',
        ]
        read_only_fields = ['student', 'assignment', 'submitted_at']

    def get_has_marking_scheme(self, obj):
        t = obj.assignment
        return bool(t and (t.marking_scheme_file or t.marking_scheme_text))


# --- UPDATED: Full visibility for grading exams ---
class ExamGradeSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    student_username = serializers.CharField(source='student.username', read_only=True)
    exam_title = serializers.CharField(source='exam.title', read_only=True)
    exam_description = serializers.CharField(source='exam.description', read_only=True)
    learning_area = serializers.CharField(source='exam.course_name', default='General', read_only=True)
    has_marking_scheme = serializers.SerializerMethodField()

    class Meta:
        model = ExamSubmission
        fields = [
            'id', 'exam', 'exam_title', 'exam_description', 'learning_area',
            'student', 'student_name', 'student_username', 'answers_json',
            'file', 'submitted_at', 'score', 'grade_description',
            'has_marking_scheme',
        ]
        read_only_fields = ['student', 'exam', 'submitted_at']

    def get_has_marking_scheme(self, obj):
        t = obj.exam
        return bool(t and (t.marking_scheme_file or t.marking_scheme_text))


class TeacherAttendanceSerializer(serializers.ModelSerializer):
    teacher_name = serializers.SerializerMethodField()
    surname = serializers.CharField(source='teacher.surname', read_only=True)
    first_name = serializers.CharField(source='teacher.user.first_name', read_only=True)
    tsc_number = serializers.CharField(source='teacher.tsc_number', read_only=True)
    teacher_id = serializers.IntegerField(source='teacher.id', read_only=True)
    timestamp = serializers.DateTimeField(source='check_in_time', read_only=True)
    clock_out = serializers.DateTimeField(source='check_out_time', read_only=True)

    class Meta:
        model = TeacherAttendance
        fields = '__all__'

    def get_teacher_name(self, obj):
        if not obj.teacher or not getattr(obj.teacher, 'user', None):
            return "Unknown Teacher"
        parts = [
            obj.teacher.user.first_name,
            getattr(obj.teacher, 'surname', ''),
            obj.teacher.user.last_name,
        ]
        return " ".join(p for p in parts if p)


class StudentMarkSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentMark
        fields = '__all__'


# =====================================================================
# RATIONALIZED CURRICULUM, CALENDAR & TEACHER PLANNING SERIALIZERS
# =====================================================================

class SchoolCalendarEventSerializer(serializers.ModelSerializer):
    event_type_display = serializers.CharField(source='get_event_type_display', read_only=True)

    class Meta:
        model = SchoolCalendarEvent
        fields = [
            'id',
            'academic_year',
            'term',
            'title',
            'event_type',
            'event_type_display',
            'start_date',
            'end_date',
            'blocks_teaching',
            'notes',
        ]


class ReferenceResourceSerializer(serializers.ModelSerializer):
    resource_type_display = serializers.CharField(
        source='get_resource_type_display', read_only=True
    )

    class Meta:
        model = ReferenceResource
        fields = [
            'id',
            'area',
            'sub_strand',
            'title',
            'author_or_publisher',
            'resource_type',
            'resource_type_display',
            'notes_content',
            'url_or_reference',
        ]


class CurriculumSubStrandSerializer(serializers.ModelSerializer):
    strand_title = serializers.CharField(source='strand.title', read_only=True)
    resources = ReferenceResourceSerializer(many=True, read_only=True)

    class Meta:
        model = CurriculumSubStrand
        fields = [
            'id',
            'strand',
            'strand_title',
            'order',
            'title',
            'learning_outcomes',
            'key_inquiry_questions',
            'suggested_activities',
            'assessment_methods',
            'suggested_resources',
            'non_formal_activities',
            'suggested_lessons',
            'resources',
        ]


class CurriculumStrandSerializer(serializers.ModelSerializer):
    sub_strands = CurriculumSubStrandSerializer(many=True, read_only=True)

    class Meta:
        model = CurriculumStrand
        fields = ['id', 'area', 'order', 'title', 'sub_strands']


class CurriculumAreaSerializer(serializers.ModelSerializer):
    strands = CurriculumStrandSerializer(many=True, read_only=True)
    resources = ReferenceResourceSerializer(many=True, read_only=True)

    class Meta:
        model = CurriculumArea
        fields = [
            'id',
            'level_label',
            'grade_label',
            'name',
            'is_rationalized',
            'curriculum_version',
            'strands',
            'resources',
        ]


class SchemeWeekEntrySerializer(serializers.ModelSerializer):
    sub_strand_title = serializers.SerializerMethodField()
    strand_title = serializers.SerializerMethodField()
    key_inquiry_questions = serializers.SerializerMethodField()
    suggested_resources = serializers.SerializerMethodField()
    non_formal_activities = serializers.SerializerMethodField()
    reference_resource_ids = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=ReferenceResource.objects.all(),
        source='reference_resources',
        required=False,
    )
    reference_resource_titles = serializers.SerializerMethodField()

    class Meta:
        model = SchemeWeekEntry
        fields = [
            'id',
            'scheme',
            'week_number',
            'lesson_number',
            'planned_date',
            'is_holiday_or_break',
            'break_label',
            'sub_strand',
            'sub_strand_title',
            'strand_title',
            'specific_learning_outcomes',
            'key_inquiry_questions',
            'learning_experiences',
            'suggested_resources',
            'non_formal_activities',
            'reference_resource_ids',
            'reference_resource_titles',
            'assessment_method',
            'reflection',
        ]
        read_only_fields = ['scheme']

    def _is_opening_revision(self, obj):
        return (
            not obj.is_holiday_or_break
            and obj.week_number == 1
            and obj.lesson_number == 1
        )

    def get_strand_title(self, obj):
        if obj.is_holiday_or_break:
            return ""
        if self._is_opening_revision(obj):
            return "REVISION"
        strand = getattr(getattr(obj, 'sub_strand', None), 'strand', None)
        return getattr(strand, 'title', '') or ''

    def get_sub_strand_title(self, obj):
        if obj.is_holiday_or_break:
            return ""
        if self._is_opening_revision(obj):
            return "Revision of Previous Work"
        sub = getattr(obj, 'sub_strand', None)
        return getattr(sub, 'title', '') or ''

    def get_key_inquiry_questions(self, obj):
        if obj.is_holiday_or_break:
            return ""
        if self._is_opening_revision(obj):
            return "Which previous concepts and skills do we need to review to get ready for this term?"
        sub = getattr(obj, 'sub_strand', None)
        q = (getattr(sub, 'key_inquiry_questions', '') or '').strip()
        if q:
            return q
        topic = self.get_sub_strand_title(obj) or self.get_strand_title(obj) or "this topic"
        return f"How is {topic} applied in day-to-day life?"

    def get_suggested_resources(self, obj):
        if obj.is_holiday_or_break:
            return ""
        sub = getattr(obj, 'sub_strand', None)
        return (getattr(sub, 'suggested_resources', '') or '').strip()

    def get_non_formal_activities(self, obj):
        if obj.is_holiday_or_break:
            return ""
        sub = getattr(obj, 'sub_strand', None)
        return (getattr(sub, 'non_formal_activities', '') or '').strip()

    def get_reference_resource_titles(self, obj):
        return [r.title for r in obj.reference_resources.all()]


class SchemeOfWorkSerializer(serializers.ModelSerializer):
    classroom_name = serializers.CharField(source='classroom.name', read_only=True)
    area_name = serializers.CharField(source='area.name', read_only=True)
    grade_label = serializers.CharField(source='area.grade_label', read_only=True)
    level_label = serializers.CharField(source='area.level_label', read_only=True)
    entries = SchemeWeekEntrySerializer(many=True, read_only=True)

    class Meta:
        model = SchemeOfWork
        fields = [
            'id',
            'teacher',
            'classroom',
            'classroom_name',
            'area',
            'area_name',
            'grade_label',
            'level_label',
            'academic_year',
            'term',
            'start_date',
            'end_date',
            'lessons_per_week',
            'entries',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['teacher', 'created_at', 'updated_at']


class LessonPlanSerializer(serializers.ModelSerializer):
    classroom_name = serializers.CharField(source='classroom.name', read_only=True)
    area_name = serializers.SerializerMethodField()
    strand_display = serializers.SerializerMethodField()
    sub_strand_display = serializers.SerializerMethodField()
    roll_total = serializers.IntegerField(read_only=True)

    class Meta:
        model = LessonPlan
        fields = [
            'id',
            'teacher',
            'classroom',
            'classroom_name',
            'area',
            'area_name',
            'scheme_entry',
            'sub_strand',
            'strand_display',
            'sub_strand_display',
            'school_name',
            'lesson_date',
            'time_slot',
            'duration_minutes',
            'academic_year',
            'grade_label',
            'term',
            'teacher_name',
            'tsc_number',
            'roll_boys',
            'roll_girls',
            'roll_total',
            'strand_title',
            'sub_strand_title',
            'learning_objectives',
            'key_inquiry_question',
            'learning_resources',
            'introduction',
            'step_1',
            'step_2',
            'step_3',
            'lesson_development',
            'conclusion',
            'extended_activity',
            'reflection',
            'conclusion_and_reflection',
            'resources_and_notes',
            'created_at',
        ]
        read_only_fields = ['teacher', 'roll_total', 'created_at']
        extra_kwargs = {
            'learning_objectives': {'required': False, 'allow_blank': True},
            'area': {'required': False, 'allow_null': True},
        }

    def get_area_name(self, obj):
        if obj.area_id and getattr(obj.area, 'name', ''):
            return obj.area.name
        strand = getattr(getattr(obj, 'sub_strand', None), 'strand', None)
        area = getattr(strand, 'area', None)
        return getattr(area, 'name', '') or ''

    def get_strand_display(self, obj):
        if (obj.strand_title or '').strip():
            return obj.strand_title.strip()
        strand = getattr(getattr(obj, 'sub_strand', None), 'strand', None)
        return getattr(strand, 'title', '') or ''

    def get_sub_strand_display(self, obj):
        if (obj.sub_strand_title or '').strip():
            return obj.sub_strand_title.strip()
        return getattr(getattr(obj, 'sub_strand', None), 'title', '') or ''


class RecordOfWorkEntrySerializer(serializers.ModelSerializer):
    classroom_name = serializers.CharField(source='classroom.name', read_only=True)
    area_name = serializers.CharField(source='area.name', read_only=True)
    sub_strand_title = serializers.CharField(source='sub_strand.title', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_verified = serializers.SerializerMethodField()

    class Meta:
        model = RecordOfWorkEntry
        fields = [
            'id',
            'teacher',
            'classroom',
            'classroom_name',
            'area',
            'area_name',
            'scheme_entry',
            'sub_strand',
            'sub_strand_title',
            'date_taught',
            'topic_or_work_done',
            'status',
            'status_display',
            'remarks',
            'approved_by',
            'approved_at',
            'is_verified',
            'created_at',
        ]
        read_only_fields = ['teacher', 'approved_by', 'approved_at', 'created_at']
        extra_kwargs = {
            'area': {'required': False},
            'topic_or_work_done': {'required': False, 'allow_blank': True},
        }

    def get_is_verified(self, obj):
        return bool(obj.approved_at or obj.approved_by_id)


class LearnerProgressRecordSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    area_name = serializers.CharField(source='area.name', read_only=True)
    sub_strand_title = serializers.CharField(source='sub_strand.title', read_only=True)

    class Meta:
        model = LearnerProgressRecord
        fields = [
            'id',
            'student',
            'student_name',
            'admission_number',
            'classroom',
            'area',
            'area_name',
            'sub_strand',
            'sub_strand_title',
            'term',
            'academic_year',
            'rating_or_level',
            'score_percent',
            'teacher_comment',
            'assessed_on',
        ]

    def get_student_name(self, obj):
        u = getattr(obj.student, 'user', None)
        parts = [
            getattr(u, 'first_name', ''),
            getattr(obj.student, 'surname', ''),
            getattr(u, 'last_name', ''),
        ]
        return " ".join(p for p in parts if p).strip() or getattr(u, 'username', '') or f"Learner #{obj.student.id}"