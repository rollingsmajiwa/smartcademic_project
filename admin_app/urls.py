from django.urls import path
from .views import (
    ClassroomListCreateView,
    ClassroomDetailView,
    StudentListCreateView,
    StudentDetailView,
    TeacherListCreateView,
    TeacherDetailView,
    AdminTeacherAttendanceListView,
    AdminAssignmentPostListView,
    AdminExamPostListView,
    AdminAssignmentSubmissionListView,
    AdminExamSubmissionListView,
    AdminAssignmentPostDeleteView,
    AdminExamPostDeleteView,
    AdminRevisionMaterialDeleteView,
    AdminFeePaymentListView,
    AdminFeeAccountListView,
)

urlpatterns = [
    path('assignments/<int:pk>/', AdminAssignmentPostDeleteView.as_view()),
    path('exams/<int:pk>/', AdminExamPostDeleteView.as_view()),
    path('materials/<int:pk>/', AdminRevisionMaterialDeleteView.as_view()),

    # Classrooms
    path('classrooms/', ClassroomListCreateView.as_view(), name='admin-classroom-list-create'),
    path('classrooms/<int:pk>/', ClassroomDetailView.as_view(), name='admin-classroom-detail'),

    # Students
    path('students/', StudentListCreateView.as_view(), name='admin-student-list-create'),
    path('students/<int:pk>/', StudentDetailView.as_view(), name='admin-student-detail'),

    # Teachers
    path('teachers/', TeacherListCreateView.as_view(), name='admin-teacher-list-create'),
    path('teachers/<int:pk>/', TeacherDetailView.as_view(), name='admin-teacher-detail'),

    # Teacher attendance
    path('attendance/teachers/', AdminTeacherAttendanceListView.as_view(), name='admin-teacher-attendance'),

    # Posted work
    path('assignments/posts/', AdminAssignmentPostListView.as_view(), name='admin-assignment-posts'),
    path('exams/posts/', AdminExamPostListView.as_view(), name='admin-exam-posts'),

    # Student submissions
    path('submissions/assignments/', AdminAssignmentSubmissionListView.as_view(), name='admin-assignment-submissions'),
    path('submissions/exams/', AdminExamSubmissionListView.as_view(), name='admin-exam-submissions'),

    # Fees
    path('fees/payments/', AdminFeePaymentListView.as_view(), name='admin-fee-payments'),
    path('fees/accounts/', AdminFeeAccountListView.as_view(), name='admin-fee-accounts'),
]