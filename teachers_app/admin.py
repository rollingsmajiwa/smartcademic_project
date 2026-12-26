from django.contrib import admin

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


class SchemeWeekEntryInline(admin.TabularInline):
    model = SchemeWeekEntry
    extra = 0
    fields = (
        "week_number",
        "lesson_number",
        "week_start_date",
        "sub_strand",
        "knowledge_outcome",
        "skill_outcome",
        "attitude_outcome",
        "assessment_methods",
        "reflection",
        "remarks",
    )
    autocomplete_fields = ("sub_strand", "reference_resources")


@admin.register(SchemeOfWork)
class SchemeOfWorkAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "school_name",
        "area",
        "classroom",
        "teacher",
        "teacher_gender",
        "term",
        "year",
        "lessons_per_week",
        "start_date",
        "end_date",
    )
    list_filter = ("year", "term", "school_name", "area__grade_label", "area__name", "classroom")
    search_fields = (
        "title",
        "school_name",
        "teacher_gender",
        "area__name",
        "area__grade_label",
        "classroom__name",
        "teacher__name",
        "teacher__tsc_number",
        "teacher__user__username",
    )
    autocomplete_fields = ("teacher", "classroom", "area")
    inlines = [SchemeWeekEntryInline]


@admin.register(SchemeWeekEntry)
class SchemeWeekEntryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "scheme",
        "week_number",
        "lesson_number",
        "week_start_date",
        "sub_strand",
        "reflection",
    )
    list_filter = (
        "scheme__year",
        "scheme__term",
        "scheme__area__grade_label",
        "scheme__area__name",
        "week_number",
    )
    search_fields = (
        "scheme__title",
        "sub_strand__title",
        "sub_strand__strand__title",
        "reflection",
        "remarks",
    )
    autocomplete_fields = ("scheme", "sub_strand", "reference_resources")


@admin.register(LessonPlan)
class LessonPlanAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "sub_strand",
        "scheme_entry",
        "classroom",
        "teacher",
        "lesson_date",
        "time_slot",
        "term",
        "year",
        "total_learners",
    )
    list_filter = ("year", "term", "lesson_date", "classroom")
    search_fields = (
        "school_name",
        "sub_strand__title",
        "scheme_entry__scheme__title",
        "teacher__name",
        "teacher__tsc_number",
    )
    autocomplete_fields = ("scheme_entry", "teacher", "sub_strand")


@admin.register(RecordOfWork)
class RecordOfWorkAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "sub_strand",
        "scheme",
        "week_number",
        "lesson_number",
        "classroom",
        "teacher",
        "date_taught",
        "status",
        "auto_copied",
    )
    list_filter = ("status", "auto_copied", "year", "term", "classroom")
    search_fields = (
        "sub_strand__title",
        "scheme__title",
        "work_covered",
        "reflection",
        "remarks",
        "teacher__name",
        "teacher__tsc_number",
    )
    autocomplete_fields = ("scheme", "scheme_entry", "lesson_plan", "teacher", "sub_strand")


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "tsc_number", "department")
    search_fields = (
        "name",
        "tsc_number",
        "department",
        "user__username",
        "user__first_name",
        "user__last_name",
    )


@admin.register(Assignment_post)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "teacher", "deadline", "description", "file")


@admin.register(Exam_post)
class ExamAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "teacher",
        "duration_mins",
        "start_time",
        "end_time",
        "description",
        "file",
    )


@admin.register(TeacherAttendance)
class TeacherAttendanceAdmin(admin.ModelAdmin):
    list_display = ("teacher", "date", "check_in_time", "check_out_time", "status")
    list_filter = ("date", "status")
    search_fields = ("teacher__surname", "teacher__teacher_id")


@admin.register(StudentMark)
class StudentMarkAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "subject",
        "marks",
        "class_name",
        "term",
        "year",
        "teacher",
        "updated_at",
    )
    list_filter = ("class_name", "term", "year", "subject")
    search_fields = (
        "student__admission_number",
        "student__user__username",
        "student__user__first_name",
        "student__user__last_name",
    )


@admin.register(TeacherRevisionMaterial)
class TeacherRevisionMaterialAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "class_name", "uploaded_at")
    list_filter = ("class_name", "uploaded_at")
    search_fields = ("title", "class_name")


@admin.register(SchoolCalendarEvent)
class SchoolCalendarEventAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "academic_year",
        "term",
        "title",
        "event_type",
        "start_date",
        "end_date",
        "blocks_teaching",
    )
    list_filter = ("academic_year", "term", "event_type", "blocks_teaching")
    search_fields = ("title", "notes")


@admin.register(CurriculumArea)
class CurriculumAreaAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "grade_label",
        "level_label",
        "name",
        "curriculum_version",
        "is_rationalized",
    )
    list_filter = ("level_label", "grade_label", "is_rationalized")
    search_fields = ("name", "grade_label", "level_label")


@admin.register(CurriculumStrand)
class CurriculumStrandAdmin(admin.ModelAdmin):
    list_display = ("id", "area", "order", "title")
    list_filter = ("area__grade_label", "area__name")
    search_fields = ("title", "area__name", "area__grade_label")


@admin.register(CurriculumSubStrand)
class CurriculumSubStrandAdmin(admin.ModelAdmin):
    list_display = ("id", "strand", "order", "title", "suggested_lessons")
    list_filter = ("strand__area__grade_label", "strand__area__name")
    search_fields = ("title", "strand__title", "learning_outcomes")


@admin.register(ReferenceResource)
class ReferenceResourceAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "area",
        "sub_strand",
        "resource_type",
        "author_or_publisher",
    )
    list_filter = ("resource_type", "area__grade_label", "area__name")
    search_fields = ("title", "author_or_publisher", "notes_content")

from .models import LessonDesign

@admin.register(LessonDesign)
class LessonDesignAdmin(admin.ModelAdmin):
    list_display = ("sub_strand", "lesson_index", "knowledge", "approved")
    list_filter = ("approved", "sub_strand__strand__area")
    search_fields = ("sub_strand__title", "knowledge", "skill")
    list_editable = ("approved",)
    actions = ["approve"]

    @admin.action(description="Approve selected lessons")
    def approve(self, request, queryset):
        queryset.update(approved=True)