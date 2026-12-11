from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from admin_app.models import Classroom, StudentProfile, TeacherProfile


class Teacher(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="teacher_profile"
    )
    tsc_number = models.CharField(max_length=50, unique=True)
    department = models.CharField(max_length=100)
    name = models.CharField(max_length=100, null=True, blank=True)

    def __str__(self):
        return f"Teacher: {self.user.get_full_name() or self.user.username}"


class TeacherRevisionMaterial(models.Model):
    title = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    file = models.FileField(upload_to="revisions/")
    class_name = models.CharField(max_length=50)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.class_name} - {self.title}"


class Assignment_post(models.Model):
    title = models.CharField(max_length=250)
    description = models.TextField()
    teacher = models.ForeignKey(
        Teacher, on_delete=models.CASCADE, related_name="assignment_post"
    )
    file = models.FileField(upload_to="assignment/")
    deadline = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    marking_scheme_file = models.FileField(
        upload_to="marking_schemes/", blank=True, null=True
    )
    marking_scheme_text = models.TextField(blank=True, default="")

    def __str__(self):
        return f"Assignment: {self.title} by {self.teacher.user.username}"


class Exam_post(models.Model):
    title = models.CharField(max_length=250)
    description = models.TextField(blank=True, null=True)
    teacher = models.ForeignKey(
        Teacher, on_delete=models.CASCADE, related_name="exam_post"
    )
    file = models.FileField(upload_to="exams/")
    duration_mins = models.IntegerField()
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    marking_scheme_file = models.FileField(
        upload_to="marking_schemes/", blank=True, null=True
    )
    marking_scheme_text = models.TextField(blank=True, default="")

    def __str__(self):
        return f"Exam: {self.title} ({self.duration_mins} mins)"


class TeacherAttendance(models.Model):
    """Stores daily check-in, check-out time, week, month, and status for teachers"""

    teacher = models.ForeignKey(
        TeacherProfile, on_delete=models.CASCADE, related_name="attendances"
    )
    date = models.DateField(default=timezone.now)
    check_in_time = models.DateTimeField(null=True, blank=True)
    check_out_time = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, default="Absent")
    week_number = models.IntegerField(null=True, blank=True)
    month = models.CharField(max_length=20, null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.date:
            self.week_number = self.date.isocalendar()[1]
            self.month = self.date.strftime("%B %Y")
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.teacher.surname} - {self.date} "
            f"[{self.status}] (Week {self.week_number})"
        )


class StudentMark(models.Model):
    TERM_CHOICES = [
        ("Term 1", "Term 1"),
        ("Term 2", "Term 2"),
        ("Term 3", "Term 3"),
    ]

    EXAM_CHOICES = [
        ("Opener", "Opener"),
        ("Mid Term", "Mid Term"),
        ("End Term", "End Term"),
    ]

    SUBJECT_CHOICES = [
        ("maths", "Maths"),
        ("kiswahili", "Kiswahili"),
        ("english", "English"),
        ("pretechnical_studies", "Pre-Technical Studies"),
        ("integrated_science", "Integrated Science"),
        ("social_studies", "Social Studies"),
        ("cre", "CRE"),
        ("arts", "Arts"),
        ("agriculture", "Agriculture"),
    ]

    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="marks"
    )
    subject = models.CharField(max_length=50, choices=SUBJECT_CHOICES)
    marks = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    term = models.CharField(max_length=20, choices=TERM_CHOICES, default="Term 1")
    year = models.IntegerField(default=2026)
    exam_type = models.CharField(
        max_length=30, choices=EXAM_CHOICES, default="End Term", db_index=True
    )
    class_name = models.CharField(max_length=100)
    teacher = models.ForeignKey(
        Teacher, on_delete=models.SET_NULL, null=True, blank=True
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = (
            "student",
            "subject",
            "term",
            "year",
            "exam_type",
            "class_name",
        )

    def __str__(self):
        return (
            f"{self.student} - {self.subject}: {self.marks} "
            f"({self.class_name}, {self.term} {self.year} - {self.exam_type})"
        )


class ReportFormTemplate(models.Model):
    """Stores a report form template; can use an uploaded file as the default template."""

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name="report_templates",
        null=True,
        blank=True,
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="report_form_templates",
    )
    title = models.CharField(max_length=200, default="Custom Assessment Report")
    template_file = models.FileField(
        upload_to="report_templates/", blank=True, null=True
    )
    custom_html_template = models.TextField(blank=True, default="")
    use_default_template = models.BooleanField(default=False)
    is_default_template = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        label = (
            "Default Uploaded"
            if self.is_default_template
            else ("Built-in Default" if self.use_default_template else "Custom")
        )
        return f"{self.title} ({label})"


# =====================================================================
# RATIONALIZED CURRICULUM, CALENDAR & TEACHER PLANNING TOOLS
# =====================================================================


class SchoolCalendarEvent(models.Model):
    EVENT_TYPES = [
        ("TERM_START", "Term Opening"),
        ("TERM_END", "Term Closing"),
        ("HALF_TERM", "Half-Term Break"),
        ("HOLIDAY", "Holiday / School Break"),
        ("EXAM_PERIOD", "Assessment / Exam Window"),
        ("SCHOOL_DAY_OFF", "Non-Teaching Day"),
    ]

    academic_year = models.PositiveIntegerField(default=2027, db_index=True)
    term = models.CharField(max_length=16, default="T1", db_index=True)
    title = models.CharField(max_length=140)
    event_type = models.CharField(
        max_length=24, choices=EVENT_TYPES, default="HOLIDAY"
    )
    start_date = models.DateField(db_index=True)
    end_date = models.DateField(db_index=True)
    blocks_teaching = models.BooleanField(default=True)
    notes = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["start_date", "id"]

    def __str__(self):
        return f"{self.title} ({self.start_date} to {self.end_date})"


class CurriculumArea(models.Model):
    level_label = models.CharField(max_length=60, db_index=True)
    grade_label = models.CharField(max_length=40, db_index=True)
    name = models.CharField(max_length=140, db_index=True)
    is_rationalized = models.BooleanField(default=True)
    curriculum_version = models.CharField(
        max_length=60, default="KICD Rationalized"
    )

    class Meta:
        ordering = ["grade_label", "name"]
        unique_together = ("grade_label", "name")

    def __str__(self):
        return f"{self.grade_label} - {self.name}"


class CurriculumStrand(models.Model):
    area = models.ForeignKey(
        CurriculumArea, on_delete=models.CASCADE, related_name="strands"
    )
    order = models.PositiveSmallIntegerField(default=1)
    title = models.CharField(max_length=180)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.area.name}: {self.title}"


class CurriculumSubStrand(models.Model):
    strand = models.ForeignKey(
        CurriculumStrand, on_delete=models.CASCADE, related_name="sub_strands"
    )
    order = models.PositiveSmallIntegerField(default=1)
    title = models.CharField(max_length=200)
    learning_outcomes = models.TextField(blank=True, default="")
    key_inquiry_questions = models.TextField(blank=True, default="")
    suggested_activities = models.TextField(blank=True, default="")
    assessment_methods = models.TextField(blank=True, default="")
    suggested_resources = models.TextField(blank=True, default="")
    non_formal_activities = models.TextField(blank=True, default="")
    suggested_lessons = models.PositiveSmallIntegerField(default=4)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title


class ReferenceResource(models.Model):
    RESOURCE_TYPES = [
        ("TEXTBOOK", "Rationalized Textbook"),
        ("TEACHER_GUIDE", "Teacher's Guide"),
        ("NOTES", "Lesson Notes / Summary"),
        ("WORKSHEET", "Worksheet / Activity"),
        ("LINK", "Reference Link / File"),
    ]

    area = models.ForeignKey(
        CurriculumArea, on_delete=models.CASCADE, related_name="resources"
    )
    sub_strand = models.ForeignKey(
        CurriculumSubStrand,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resources",
    )
    title = models.CharField(max_length=200)
    author_or_publisher = models.CharField(max_length=160, blank=True, default="")
    resource_type = models.CharField(
        max_length=20, choices=RESOURCE_TYPES, default="TEXTBOOK"
    )
    notes_content = models.TextField(blank=True, default="")
    url_or_reference = models.CharField(max_length=300, blank=True, default="")

    class Meta:
        ordering = ["resource_type", "title"]

    def __str__(self):
        return f"{self.title} ({self.get_resource_type_display()})"


class SchemeOfWork(models.Model):
    teacher = models.ForeignKey(
        Teacher, on_delete=models.CASCADE, related_name="schemes_of_work"
    )
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="schemes_of_work"
    )
    area = models.ForeignKey(
        CurriculumArea, on_delete=models.PROTECT, related_name="schemes_of_work"
    )
    academic_year = models.PositiveIntegerField(default=2027)
    term = models.CharField(max_length=16, default="T1")
    start_date = models.DateField()
    end_date = models.DateField()
    lessons_per_week = models.PositiveSmallIntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-academic_year", "-term", "-id"]

    def __str__(self):
        return (
            f"Scheme: {self.area} "
            f"({self.classroom.name}, {self.term} {self.academic_year})"
        )


class SchemeWeekEntry(models.Model):
    scheme = models.ForeignKey(
        SchemeOfWork, on_delete=models.CASCADE, related_name="entries"
    )
    week_number = models.PositiveSmallIntegerField()
    lesson_number = models.PositiveSmallIntegerField(default=1)
    planned_date = models.DateField(null=True, blank=True)
    is_holiday_or_break = models.BooleanField(default=False)
    break_label = models.CharField(max_length=120, blank=True, default="")
    sub_strand = models.ForeignKey(
        CurriculumSubStrand, on_delete=models.SET_NULL, null=True, blank=True
    )
    specific_learning_outcomes = models.TextField(blank=True, default="")
    learning_experiences = models.TextField(blank=True, default="")
    reference_resources = models.ManyToManyField(ReferenceResource, blank=True)
    assessment_method = models.TextField(blank=True, default="")
    reflection = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["week_number", "lesson_number", "id"]


class LessonPlan(models.Model):
    teacher = models.ForeignKey(
        Teacher, on_delete=models.CASCADE, related_name="lesson_plans"
    )
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="lesson_plans"
    )
    area = models.ForeignKey(
        CurriculumArea,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lesson_plans",
    )
    scheme_entry = models.ForeignKey(
        SchemeWeekEntry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lesson_plans",
    )
    sub_strand = models.ForeignKey(
        CurriculumSubStrand, on_delete=models.SET_NULL, null=True, blank=True
    )

    # Administrative & Teacher Details
    school_name = models.CharField(max_length=180, blank=True, default="")
    lesson_date = models.DateField(default=timezone.localdate)
    time_slot = models.CharField(max_length=60, blank=True, default="")
    duration_minutes = models.PositiveSmallIntegerField(default=40)
    academic_year = models.PositiveIntegerField(default=2026)
    grade_label = models.CharField(max_length=40, blank=True, default="")
    term = models.CharField(max_length=16, blank=True, default="T1")
    teacher_name = models.CharField(max_length=140, blank=True, default="")
    tsc_number = models.CharField(max_length=50, blank=True, default="")
    roll_boys = models.PositiveSmallIntegerField(default=0)
    roll_girls = models.PositiveSmallIntegerField(default=0)

    # Curriculum & Lesson Flow Sections
    strand_title = models.CharField(max_length=180, blank=True, default="")
    sub_strand_title = models.CharField(max_length=200, blank=True, default="")
    learning_objectives = models.TextField()
    key_inquiry_question = models.TextField(blank=True, default="")
    learning_resources = models.TextField(blank=True, default="")
    introduction = models.TextField(blank=True, default="")
    step_1 = models.TextField(blank=True, default="")
    step_2 = models.TextField(blank=True, default="")
    step_3 = models.TextField(blank=True, default="")
    lesson_development = models.TextField(blank=True, default="")
    conclusion = models.TextField(blank=True, default="")
    extended_activity = models.TextField(blank=True, default="")
    reflection = models.TextField(blank=True, default="")

    # Legacy combined fields retained for backward compatibility
    conclusion_and_reflection = models.TextField(blank=True, default="")
    resources_and_notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-lesson_date", "-id"]

    @property
    def roll_total(self) -> int:
        return int(self.roll_boys or 0) + int(self.roll_girls or 0)

    def __str__(self):
        label = (
            self.sub_strand_title
            or (self.sub_strand.title if self.sub_strand else self.classroom.name)
        )
        return f"Lesson Plan: {label} ({self.lesson_date})"


class RecordOfWorkEntry(models.Model):
    STATUS_CHOICES = [
        ("COVERED", "Covered as Planned"),
        ("PARTIAL", "Partially Covered"),
        ("CARRIED_FORWARD", "Carried Forward"),
    ]

    teacher = models.ForeignKey(
        Teacher, on_delete=models.CASCADE, related_name="records_of_work"
    )
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="records_of_work"
    )
    area = models.ForeignKey(
        CurriculumArea, on_delete=models.PROTECT, related_name="records_of_work"
    )
    scheme_entry = models.ForeignKey(
        SchemeWeekEntry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="work_records",
    )
    sub_strand = models.ForeignKey(
        CurriculumSubStrand, on_delete=models.SET_NULL, null=True, blank=True
    )
    academic_year = models.PositiveIntegerField(
        default=2027, null=True, blank=True, db_index=True
    )
    term = models.CharField(max_length=16, default="T1", blank=True, db_index=True)
    date_taught = models.DateField(default=timezone.localdate)
    topic_or_work_done = models.CharField(max_length=220)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="COVERED"
    )
    remarks = models.TextField(blank=True, default="")
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_records_of_work",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_taught", "-id"]

    def save(self, *args, **kwargs):
        if not self.academic_year and self.date_taught:
            self.academic_year = self.date_taught.year
        if not self.term:
            self.term = "T1"
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"ROW: {self.topic_or_work_done} "
            f"({self.date_taught} - {self.get_status_display()})"
        )


class LearnerProgressRecord(models.Model):
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="progress_records"
    )
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="progress_records"
    )
    area = models.ForeignKey(
        CurriculumArea, on_delete=models.PROTECT, related_name="progress_records"
    )
    sub_strand = models.ForeignKey(
        CurriculumSubStrand, on_delete=models.SET_NULL, null=True, blank=True
    )
    term = models.CharField(max_length=16, default="T1")
    academic_year = models.PositiveIntegerField(default=2027)
    rating_or_level = models.CharField(max_length=32)
    score_percent = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    teacher_comment = models.CharField(max_length=255, blank=True, default="")
    assessed_on = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ["-assessed_on", "-id"]
        unique_together = ("student", "area", "sub_strand", "term", "academic_year")

    def __str__(self):
        return (
            f"{self.student} - {self.area.name}: {self.rating_or_level} "
            f"({self.term} {self.academic_year})"
        )