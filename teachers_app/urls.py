from django.urls import path
from .views import (
    Teacher_assignments_view,
    Teacher_exams_view,
    Teacher_profile_view,
    TeacherAssignmentSubmissionView,
    TeacherExamSubmissionView,
    AssignmentGradeSubmissionView,
    ExamGradeSubmissionView,
    GeoFenceAttendanceView,
    ClassAnalysisView,
    ClassGradeTableView,
    BulkMarkSaveView,
    TeacherOverviewAPIView,
    TeacherListView,
    TeacherRevisionsView,
    ClassListView,
    AISuggestMarkView,
    ReportTemplateView,
    GenerateStudentReportFormsView,
    MarkingSchemeUploadView,
)
from .planning_views import (
    TeacherCurriculumCatalogView,
    SchemeOfWorkListCreateView,
    SchemeOfWorkDetailView,
    SchemeOfWorkDocxExportView,
    SchemeWeekEntryUpdateView,
    LessonPlanListCreateView,
    LessonPlanDetailView,
    LessonPlanDocxExportView,
    LessonPlanAIDraftView,
    RecordOfWorkListCreateView,
    RecordOfWorkDetailView,
    RecordOfWorkDocxExportView,
    LearnerProgressBulkView,
    LearnerProgressDocxExportView,
)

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

    # Curriculum Catalog, Schemes of Work, Word (.docx) Export, Lesson Plans, Records of Work & Learner Progress
    path("tools/catalog/", TeacherCurriculumCatalogView.as_view(), name="teacher-curriculum-catalog"),
    path("tools/schemes/", SchemeOfWorkListCreateView.as_view(), name="scheme-list-create"),
    path("tools/schemes/<int:pk>/", SchemeOfWorkDetailView.as_view(), name="scheme-detail"),
    path("tools/schemes/<int:pk>/export-docx/", SchemeOfWorkDocxExportView.as_view(), name="scheme-export-docx"),
    path("tools/scheme-entries/<int:pk>/", SchemeWeekEntryUpdateView.as_view(), name="scheme-entry-update"),
    path("tools/lesson-plans/", LessonPlanListCreateView.as_view(), name="lesson-plan-list-create"),
    path("tools/lesson-plans/<int:pk>/", LessonPlanDetailView.as_view(), name="lesson-plan-detail"),
    path("tools/lesson-plans/<int:pk>/export-docx/", LessonPlanDocxExportView.as_view(), name="lesson-plan-export-docx"),
    path("tools/lesson-plans/ai-draft/", LessonPlanAIDraftView.as_view(), name="lesson-plan-ai-draft"),
    path("tools/records-of-work/", RecordOfWorkListCreateView.as_view(), name="record-of-work-list-create"),
    path("tools/records-of-work/<int:pk>/", RecordOfWorkDetailView.as_view(), name="record-of-work-detail"),
    path("tools/records-of-work/export-docx/", RecordOfWorkDocxExportView.as_view(), name="record-of-work-export-docx"),
    path("tools/learner-progress/", LearnerProgressBulkView.as_view(), name="learner-progress-bulk"),
    path("tools/learner-progress/export-docx/", LearnerProgressDocxExportView.as_view(), name="learner-progress-export-docx"),
]