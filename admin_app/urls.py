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
)
from .fees_api import (
    FeeStructureListCreateView,
    FeeStructureDetailView,
    FeeStructureGenerateAccountsView,
    FeeAccountListCreateView,
    FeeAccountDetailView,
    RecordFeePaymentView,
)
from django.urls import path
from .views import (
    BudgetAllocationCreateView,
    BudgetAllocationDetailView,
    SchoolBudgetConfigView,
    SchoolBudgetOverviewView,
    SchoolExpenseListCreateView,
    SchoolExpenseVoidView,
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

    # Fees: payments list + manual recording
    path('fees/payments/', AdminFeePaymentListView.as_view(), name='admin-fee-payments'),
    path('fees/payments/record/', RecordFeePaymentView.as_view(), name='admin-fee-payment-record'),

    # Fees: structures (per class and term)
    path('fees/structures/', FeeStructureListCreateView.as_view(), name='admin-fee-structures'),
    path('fees/structures/<int:pk>/', FeeStructureDetailView.as_view(), name='admin-fee-structure-detail'),
    path(
        'fees/structures/<int:pk>/generate-accounts/',
        FeeStructureGenerateAccountsView.as_view(),
        name='admin-fee-structure-generate',
    ),

    # Fees: student accounts
    path('fees/accounts/', FeeAccountListCreateView.as_view(), name='admin-fee-accounts'),
    path('fees/accounts/<int:pk>/', FeeAccountDetailView.as_view(), name='admin-fee-account-detail'),

    #budget
    path("budget/", SchoolBudgetOverviewView.as_view(), name="admin-budget-overview"),
    path("budget/config/", SchoolBudgetConfigView.as_view(), name="admin-budget-config"),
    path("budget/allocations/", BudgetAllocationCreateView.as_view(), name="admin-budget-allocations"),
    path(
        "budget/allocations/<int:pk>/",
        BudgetAllocationDetailView.as_view(),
        name="admin-budget-allocation-detail",
    ),
    path("budget/expenses/", SchoolExpenseListCreateView.as_view(), name="admin-budget-expenses"),
    path(
        "budget/expenses/<int:pk>/void/",
        SchoolExpenseVoidView.as_view(),
        name="admin-budget-expense-void",
    ),
]