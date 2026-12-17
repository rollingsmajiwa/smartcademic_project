from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AISuggestMarkView,
    AssignmentGradeSubmissionView,
    BulkMarkSaveView,
    ClassAnalysisView,
    ClassGradeTableView,
    ClassListView,
    ExamGradeSubmissionView,
    GenerateStudentReportFormsView,
    GeoFenceAttendanceView,
    LessonPlanViewSet,
    MarkingSchemeUploadView,
    RecordOfWorkViewSet,
    ReportTemplateView,
    SchemeOfWorkViewSet,
    SchemeWeekEntryViewSet,
    Teacher_assignments_view,
    Teacher_exams_view,
    Teacher_profile_view,
    TeacherAssignmentSubmissionView,
    TeacherExamSubmissionView,
    TeacherListView,
    TeacherOverviewAPIView,
    TeacherRevisionsView,
)

router = DefaultRouter()
router.register(r"schemes-of-work", SchemeOfWorkViewSet, basename="scheme-of-work")
router.register(r"scheme-week-entries", SchemeWeekEntryViewSet, basename="scheme-week-entry")
router.register(r"lesson-plans", LessonPlanViewSet, basename="lesson-plan")
router.register(r"records-of-work", RecordOfWorkViewSet, basename="record-of-work")

urlpatterns = [
    path("assignment/", Teacher_assignments_view.as_view(), name="teacher-assignment"),
    path("exam/", Teacher_exams_view.as_view(), name="teacher-exam"),
    path("overview/", TeacherOverviewAPIView.as_view(), name="teacher-overview"),
    path("profile/<int:pk>/", Teacher_profile_view.as_view(), name="teacher-profile"),

    # Submissions List & Detail Views for Teachers
    path("assignment-submissions/", TeacherAssignmentSubmissionView.as_view(), name="teacher-assignment-submissions"),
    path("assignment-submissions/<int:pk>/", TeacherAssignmentSubmissionView.as_view(), name="teacher-assignment-submission-detail"),

    path("exam-submissions/", TeacherExamSubmissionView.as_view(), name="teacher-exam-submissions"),
    path("exam-submissions/<int:pk>/", TeacherExamSubmissionView.as_view(), name="teacher-exam-submissions-detail"),

    # Grading & Review Save Endpoints (Updates marks & qualitative reviews)
    path("assignment-submissions/<int:pk>/grade/", AssignmentGradeSubmissionView.as_view(), name="assignment_grade_submission"),
    path("exam-submissions/<int:pk>/grade/", ExamGradeSubmissionView.as_view(), name="exam_grade_submission"),

    # AI Assistive Marking (Drafts score & feedback for teacher review)
    path("submissions/ai-mark/", AISuggestMarkView.as_view(), name="ai-suggest-mark"),

    # Attendance & Revisions
    path("attendance/", GeoFenceAttendanceView.as_view(), name="geofence-attendance"),
    path("revisions/", TeacherRevisionsView.as_view(), name="teacher-revisions"),

    # Class Marks & Analysis Tables
    path("grades/<str:class_name>/<str:term>/marks-table/", ClassGradeTableView.as_view(), name="class-marks-table"),
    path("grades/marks/bulk-save/", BulkMarkSaveView.as_view(), name="bulk-mark-save"),
    path("grades/analysis/<str:class_name>/<str:term>/", ClassAnalysisView.as_view(), name="class-analysis-report"),

    # AI Report Forms (Template upload/AI edit + batch report generation)
    path("reports/template/", ReportTemplateView.as_view(), name="report-template"),
    path("reports/generate/", GenerateStudentReportFormsView.as_view(), name="generate-student-reports"),

    path("list/", TeacherListView.as_view(), name="teacher-list"),
    path("classes/", ClassListView.as_view(), name="teacher-class-list"),
    path("marking-scheme/", MarkingSchemeUploadView.as_view(), name="marking-scheme"),

    # Schemes of Work, Week Entries, Lesson Plans & Records of Work
    path("", include(router.urls)),
    path("tools/", include("teachers_app.planning_api")),
    path("tools/", include("teachers_app.planning_exports")),
]