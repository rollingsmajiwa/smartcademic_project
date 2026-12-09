from django.contrib import admin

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


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "tsc_number", "department")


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


@admin.register(SchemeOfWork)
class SchemeOfWorkAdmin(admin.ModelAdmin):
    list_display = ("id", "teacher", "classroom", "area", "academic_year", "term")
    list_filter = ("academic_year", "term", "area__grade_label")
    search_fields = ("teacher__name", "classroom__name", "area__name")


@admin.register(SchemeWeekEntry)
class SchemeWeekEntryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "scheme",
        "week_number",
        "lesson_number",
        "planned_date",
        "is_holiday_or_break",
        "sub_strand",
    )
    list_filter = ("is_holiday_or_break", "scheme__academic_year", "scheme__term")
    search_fields = ("scheme__area__name", "sub_strand__title", "break_label")


@admin.register(LessonPlan)
class LessonPlanAdmin(admin.ModelAdmin):
    list_display = ("id", "teacher", "classroom", "sub_strand", "lesson_date", "duration_minutes")
    list_filter = ("lesson_date", "classroom", "sub_strand__strand__area__grade_label")
    search_fields = ("teacher__name", "classroom__name", "sub_strand__title")


@admin.register(RecordOfWorkEntry)
class RecordOfWorkEntryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "teacher",
        "classroom",
        "area",
        "date_taught",
        "topic_or_work_done",
        "status",
    )
    list_filter = ("status", "date_taught", "area__grade_label")
    search_fields = ("teacher__name", "classroom__name", "area__name", "topic_or_work_done")


@admin.register(LearnerProgressRecord)
class LearnerProgressRecordAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "student",
        "classroom",
        "area",
        "sub_strand",
        "rating_or_level",
        "term",
        "academic_year",
    )
    list_filter = ("academic_year", "term", "rating_or_level", "area__grade_label")
    search_fields = (
        "student__admission_number",
        "student__user__first_name",
        "student__user__last_name",
        "area__name",
    )