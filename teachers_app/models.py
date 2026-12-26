from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from admin_app.models import Classroom, StudentProfile, TeacherProfile


def format_ksa_learning_outcomes(
    knowledge: str, skill: str, attitude: str
) -> str:
    k = (knowledge or "").strip().rstrip(".")
    s = (skill or "").strip().rstrip(".")
    a = (attitude or "").strip().rstrip(".")
    lines = ["By the end of the lesson, the learner should be able to:"]
    if k:
        lines.append(f"a) {k}.")
    if s:
        lines.append(f"b) {s}.")
    if a:
        lines.append(f"c) {a}.")
    return "\n".join(lines) if len(lines) > 1 else ""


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
        settings.AUTH_USER_MODEL,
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
# RATIONALIZED CURRICULUM & CALENDAR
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


# =====================================================================
# SCHEME OF WORK MODULE
# =====================================================================


class SchemeOfWork(models.Model):
    TERM_CHOICES = [
        ("Term 1", "Term 1"),
        ("Term 2", "Term 2"),
        ("Term 3", "Term 3"),
    ]

    teacher = models.ForeignKey(
        Teacher, on_delete=models.CASCADE, related_name="schemes_of_work"
    )
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="schemes_of_work"
    )
    area = models.ForeignKey(
        CurriculumArea, on_delete=models.PROTECT, related_name="schemes_of_work"
    )
    title = models.CharField(max_length=200)
    school_name = models.CharField(
        max_length=180, default="Ngegu Primary & Junior School", blank=True
    )
    teacher_gender = models.CharField(max_length=30, blank=True, default="")
    term = models.CharField(max_length=20, choices=TERM_CHOICES, default="Term 1")
    year = models.PositiveIntegerField(default=2026)
    start_date = models.DateField()
    end_date = models.DateField()
    lessons_per_week = models.PositiveSmallIntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-year", "term", "title"]
        constraints = [
            models.UniqueConstraint(
                fields=["classroom", "area", "term", "year"],
                name="unique_scheme_classroom_area_term_year",
            )
        ]

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError(
                {"end_date": "End date cannot be earlier than start date."}
            )
        if self.lessons_per_week < 1 or self.lessons_per_week > 15:
            raise ValidationError(
                {"lessons_per_week": "Lessons per week must be between 1 and 15."}
            )

    def __str__(self):
        return f"{self.area} - {self.term} ({self.year})"


class SchemeWeekEntry(models.Model):
    scheme = models.ForeignKey(
        SchemeOfWork, on_delete=models.CASCADE, related_name="week_entries"
    )
    week_number = models.PositiveSmallIntegerField()
    lesson_number = models.PositiveSmallIntegerField(default=1)
    week_start_date = models.DateField()
    sub_strand = models.ForeignKey(
        CurriculumSubStrand,
        on_delete=models.PROTECT,
        related_name="scheme_week_entries",
    )

    # Strictly 3 learning outcomes: Knowledge (a), Skills (b), Attitude (c)
    knowledge_outcome = models.TextField(blank=True, default="")
    skill_outcome = models.TextField(blank=True, default="")
    attitude_outcome = models.TextField(blank=True, default="")
    specific_learning_outcomes = models.TextField(blank=True, default="")

    learning_experiences = models.TextField(blank=True, default="")
    key_inquiry_questions = models.TextField(blank=True, default="")
    assessment_methods = models.TextField(blank=True, default="")
    reflection = models.TextField(blank=True, default="")
    remarks = models.TextField(blank=True, default="")
    reference_resources = models.ManyToManyField(
        ReferenceResource, blank=True, related_name="scheme_week_entries"
    )

    class Meta:
        ordering = ["week_number", "lesson_number", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["scheme", "week_number", "lesson_number"],
                name="unique_scheme_week_lesson_entry",
            )
        ]

    def clean(self):
        raw = (self.specific_learning_outcomes or "").strip()
        if raw:
            item_markers = [
                line.strip()
                for line in raw.splitlines()
                if line.strip()[:2].lower() in {"a)", "b)", "c)", "d)", "e)"}
                or line.strip().startswith(("-", "•", "*"))
            ]
            if len(item_markers) > 3:
                raise ValidationError(
                    {
                        "specific_learning_outcomes": (
                            "Only three learning outcomes are allowed: "
                            "knowledge, skills, and attitude."
                        )
                    }
                )

    def save(self, *args, **kwargs):
        has_ksa = any(
            (getattr(self, f) or "").strip()
            for f in ("knowledge_outcome", "skill_outcome", "attitude_outcome")
        )
        if has_ksa:
            self.specific_learning_outcomes = format_ksa_learning_outcomes(
                self.knowledge_outcome,
                self.skill_outcome,
                self.attitude_outcome,
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.scheme} | W{self.week_number} L{self.lesson_number}: "
            f"{self.sub_strand.title}"
        )


@receiver(post_save, sender=SchemeOfWork)
def _on_scheme_of_work_saved(sender, instance, **kwargs):
    entry_ids = list(instance.week_entries.values_list("id", flat=True))
    if not entry_ids:
        return

    lesson_plan_updates = {
        "term": instance.term,
        "year": instance.year,
        "teacher": instance.teacher,
        "classroom": instance.classroom,
    }
    if (instance.school_name or "").strip():
        lesson_plan_updates["school_name"] = instance.school_name.strip()

    LessonPlan.objects.filter(scheme_entry_id__in=entry_ids).update(
        **lesson_plan_updates
    )
    RecordOfWork.objects.filter(scheme_entry_id__in=entry_ids).update(
        scheme=instance,
        term=instance.term,
        year=instance.year,
        teacher=instance.teacher,
        classroom=instance.classroom,
    )


# =====================================================================
# LESSON PLAN MODULE
# =====================================================================


class LessonPlan(models.Model):
    scheme_entry = models.OneToOneField(
        SchemeWeekEntry,
        on_delete=models.CASCADE,
        related_name="lesson_plan",
    )
    teacher = models.ForeignKey(
        Teacher, on_delete=models.CASCADE, related_name="lesson_plans"
    )
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="lesson_plans"
    )
    sub_strand = models.ForeignKey(
        CurriculumSubStrand,
        on_delete=models.PROTECT,
        related_name="lesson_plans",
    )

    # Administrative & Roll Details
    school_name = models.CharField(max_length=180, default="Bidii Junior School")
    lesson_date = models.DateField()
    time_slot = models.CharField(max_length=40, default="12.00- 12.40 pm")
    year = models.PositiveIntegerField(default=2026)
    term = models.CharField(
        max_length=20, choices=SchemeOfWork.TERM_CHOICES, default="Term 1"
    )
    boys_count = models.PositiveSmallIntegerField(default=0)
    girls_count = models.PositiveSmallIntegerField(default=0)

    # Core Lesson Plan Body
    lesson_learning_outcomes = models.TextField(blank=True, default="")
    key_inquiry_question = models.TextField(blank=True, default="")
    learning_resources = models.TextField(blank=True, default="")
    introduction = models.TextField(blank=True, default="")
    lesson_development = models.TextField(blank=True, default="")
    conclusion = models.TextField(blank=True, default="")
    extended_activity = models.TextField(blank=True, default="")
    reflection = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheme_entry__week_number", "scheme_entry__lesson_number", "-id"]

    @property
    def total_learners(self) -> int:
        return int(self.boys_count or 0) + int(self.girls_count or 0)

    def clean(self):
        if self.scheme_entry_id:
            scheme = self.scheme_entry.scheme
            if self.teacher_id and self.teacher_id != scheme.teacher_id:
                raise ValidationError(
                    {"teacher": "Lesson plan teacher must match the scheme of work teacher."}
                )
            if self.classroom_id and self.classroom_id != scheme.classroom_id:
                raise ValidationError(
                    {"classroom": "Lesson plan classroom must match the scheme of work classroom."}
                )
            if (
                self.sub_strand_id
                and self.sub_strand_id != self.scheme_entry.sub_strand_id
            ):
                raise ValidationError(
                    {
                        "sub_strand": (
                            "Lesson plan sub-strand must match the selected scheme week entry."
                        )
                    }
                )

    def __str__(self):
        return (
            f"{self.sub_strand.title} | W{self.scheme_entry.week_number} "
            f"L{self.scheme_entry.lesson_number} ({self.lesson_date})"
        )


# =====================================================================
# RECORD OF WORK MODULE
# =====================================================================


class RecordOfWork(models.Model):
    STATUS_CHOICES = [
        ("COVERED", "Covered Well"),
        ("PARTIALLY_COVERED", "Partially Covered"),
        ("DEFERRED", "Deferred / Not Covered"),
    ]

    scheme = models.ForeignKey(
        SchemeOfWork, on_delete=models.CASCADE, related_name="records_of_work"
    )
    scheme_entry = models.OneToOneField(
        SchemeWeekEntry,
        on_delete=models.CASCADE,
        related_name="record_of_work",
    )
    lesson_plan = models.ForeignKey(
        LessonPlan,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="records_of_work",
    )
    teacher = models.ForeignKey(
        Teacher, on_delete=models.CASCADE, related_name="records_of_work"
    )
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="records_of_work"
    )
    sub_strand = models.ForeignKey(
        CurriculumSubStrand,
        on_delete=models.PROTECT,
        related_name="records_of_work",
    )

    week_number = models.PositiveSmallIntegerField()
    lesson_number = models.PositiveSmallIntegerField(default=1)
    term = models.CharField(
        max_length=20, choices=SchemeOfWork.TERM_CHOICES, default="Term 1"
    )
    year = models.PositiveIntegerField(default=2026)
    date_taught = models.DateField()
    status = models.CharField(
        max_length=24, choices=STATUS_CHOICES, default="COVERED"
    )
    work_covered = models.TextField(blank=True, default="")
    reflection = models.TextField(blank=True, default="")
    remarks = models.TextField(blank=True, default="")
    auto_copied = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["week_number", "lesson_number", "-id"]

    def clean(self):
        if self.scheme_entry_id:
            if self.scheme_id and self.scheme_id != self.scheme_entry.scheme_id:
                raise ValidationError(
                    {"scheme": "Record of work scheme must match the scheme week entry."}
                )
            if self.teacher_id and self.teacher_id != self.scheme_entry.scheme.teacher_id:
                raise ValidationError(
                    {"teacher": "Record of work teacher must match the scheme teacher."}
                )
            if self.classroom_id and self.classroom_id != self.scheme_entry.scheme.classroom_id:
                raise ValidationError(
                    {"classroom": "Record of work classroom must match the scheme classroom."}
                )
            if self.sub_strand_id and self.sub_strand_id != self.scheme_entry.sub_strand_id:
                raise ValidationError(
                    {"sub_strand": "Record of work sub-strand must match the scheme week entry."}
                )

    def __str__(self):
        return (
            f"{self.sub_strand.title} | W{self.week_number} L{self.lesson_number} "
            f"({self.get_status_display()})"
        )


@receiver(post_save, sender=SchemeWeekEntry)
def _on_scheme_week_entry_saved(sender, instance, **kwargs):
    from .services.record_of_work_sync import sync_record_of_work_from_entry

    if (instance.reflection or "").strip():
        sync_record_of_work_from_entry(instance)

class LearnerProgress(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE)
    area = models.ForeignKey(CurriculumArea, on_delete=models.CASCADE)
    sub_strand = models.ForeignKey(
        CurriculumSubStrand, on_delete=models.CASCADE, null=True, blank=True
    )
    term = models.CharField(max_length=20)
    year = models.PositiveIntegerField()
    rating = models.CharField(max_length=2, default="ME")
    score_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    teacher_comment = models.TextField(blank=True, default="")

class LessonDesign(models.Model):
    sub_strand = models.ForeignKey(
        CurriculumSubStrand, on_delete=models.CASCADE, related_name="lesson_designs"
    )
    lesson_index = models.PositiveSmallIntegerField()  # 0 = first lesson of the sub-strand
    knowledge = models.TextField()
    skill = models.TextField()
    attitude = models.TextField()
    key_inquiry_question = models.TextField(blank=True, default="")
    experiences = models.TextField(blank=True, default="")
    resources = models.TextField(blank=True, default="")
    assessment = models.TextField(blank=True, default="")
    approved = models.BooleanField(default=False)

    class Meta:
        unique_together = ("sub_strand", "lesson_index")
        ordering = ["sub_strand_id", "lesson_index"]