from datetime import time

from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAdminUser

from .models import (
    Classroom,
    StudentProfile,
    TeacherProfile,
    ParentProfile,
    FeePayment,
    StudentFeeAccount,
)
from .serializers import (
    ClassroomSerializer,
    StudentProfileSerializer,
    TeacherProfileSerializer,
    TeacherAttendanceSerializer,
    AssignmentPostSerializer,
    ExamPostSerializer,
    AssignmentSubmissionSerializer,
    ExamSubmissionSerializer,
    AdminFeePaymentSerializer,
    AdminFeeAccountSerializer,
)

from student_app.models import AssignmentSubmission, ExamSubmission
from teachers_app.models import (
    Assignment_post,
    Exam_post,
    TeacherRevisionMaterial,
    TeacherAttendance,
)

from accounts.views import IsAdminRole


# ==========================================
# DELETE VIEWS FOR POSTED CONTENT
# ==========================================

class AdminAssignmentPostDeleteView(generics.DestroyAPIView):
    queryset = Assignment_post.objects.all()
    permission_classes = [IsAdminRole]


class AdminExamPostDeleteView(generics.DestroyAPIView):
    queryset = Exam_post.objects.all()
    permission_classes = [IsAdminRole]


class AdminRevisionMaterialDeleteView(generics.DestroyAPIView):
    queryset = TeacherRevisionMaterial.objects.all()
    permission_classes = [IsAdminRole]


# ==========================================
# CLASSROOM VIEWS
# ==========================================

class ClassroomListCreateView(generics.ListCreateAPIView):
    queryset = Classroom.objects.all()
    serializer_class = ClassroomSerializer
    permission_classes = [IsAdminUser]


class ClassroomDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Classroom.objects.all()
    serializer_class = ClassroomSerializer
    permission_classes = [IsAdminUser]


# ==========================================
# STUDENT PROFILE VIEWS
# ==========================================

class StudentListCreateView(generics.ListCreateAPIView):
    queryset = StudentProfile.objects.all()
    serializer_class = StudentProfileSerializer
    permission_classes = [IsAdminUser]


class StudentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = StudentProfile.objects.all()
    serializer_class = StudentProfileSerializer
    permission_classes = [IsAdminUser]

    def perform_destroy(self, instance):
        user = instance.user
        if user.pk == self.request.user.pk:
            raise PermissionDenied("You cannot delete your own account.")
        if user.is_superuser:
            raise PermissionDenied("Cannot delete a superuser here.")
        # Deleting the User cascades to StudentProfile and UserProfile
        user.delete()


# ==========================================
# TEACHER PROFILE VIEWS
# ==========================================

class TeacherListCreateView(generics.ListCreateAPIView):
    queryset = TeacherProfile.objects.all()
    serializer_class = TeacherProfileSerializer
    permission_classes = [IsAdminUser]


class TeacherDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = TeacherProfile.objects.all()
    serializer_class = TeacherProfileSerializer
    permission_classes = [IsAdminUser]

    def perform_destroy(self, instance):
        user = instance.user
        if user.pk == self.request.user.pk:
            raise PermissionDenied("You cannot delete your own account.")
        if user.is_superuser:
            raise PermissionDenied("Cannot delete a superuser here.")
        # Deleting the User cascades to TeacherProfile and UserProfile
        user.delete()


# ==========================================
# TEACHER ATTENDANCE VIEWS
# ==========================================

class AdminTeacherAttendanceListView(generics.ListAPIView):
    serializer_class = TeacherAttendanceSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        now = timezone.localtime()
        today = now.date()
        current_time = now.time()

        ABSENT_DEADLINE = time(16, 30)

        # Ensure every teacher has an attendance record for today
        for teacher in TeacherProfile.objects.all():
            attendance, _ = TeacherAttendance.objects.get_or_create(
                teacher=teacher,
                date=today,
                defaults={'status': 'Pending'},
            )

            # Mark absent after 4:30 PM if they haven't checked in
            if (
                current_time >= ABSENT_DEADLINE
                and not attendance.check_in_time
                and attendance.status != 'Absent'
            ):
                attendance.status = 'Absent'
                attendance.save(update_fields=['status'])

        return TeacherAttendance.objects.all().order_by('-date', '-check_in_time')


# ==========================================
# ASSIGNMENTS / EXAMS POSTED BY TEACHERS
# ==========================================

class AdminAssignmentPostListView(generics.ListCreateAPIView):
    queryset = Assignment_post.objects.all()
    serializer_class = AssignmentPostSerializer
    permission_classes = [IsAdminUser]


class AdminExamPostListView(generics.ListCreateAPIView):
    queryset = Exam_post.objects.all()
    serializer_class = ExamPostSerializer
    permission_classes = [IsAdminUser]


# ==========================================
# STUDENT SUBMISSIONS
# ==========================================

class AdminAssignmentSubmissionListView(generics.ListAPIView):
    queryset = AssignmentSubmission.objects.all()
    serializer_class = AssignmentSubmissionSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        queryset = super().get_queryset()
        # /api/admin/submissions/assignments/?is_marked=false
        is_marked = self.request.query_params.get('is_marked')
        if is_marked is not None:
            queryset = queryset.filter(is_marked=(is_marked.lower() == 'true'))
        return queryset


class AdminExamSubmissionListView(generics.ListAPIView):
    queryset = ExamSubmission.objects.all()
    serializer_class = ExamSubmissionSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        queryset = super().get_queryset()
        # /api/admin/submissions/exams/?is_marked=true
        is_marked = self.request.query_params.get('is_marked')
        if is_marked is not None:
            queryset = queryset.filter(is_marked=(is_marked.lower() == 'true'))
        return queryset


# ==========================================
# FEE PAYMENTS (made by parents)
# ==========================================

class AdminFeePaymentListView(generics.ListAPIView):
    """
    GET /api/admin/fees/payments/
    Optional filters: ?status=COMPLETED|PENDING|FAILED  ?term=Term 1 2026
                      ?student=<id>  ?classroom=<id>
    """
    serializer_class = AdminFeePaymentSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        qs = FeePayment.objects.select_related(
            'fee_account__student__user',
            'fee_account__student__classroom',
            'fee_account__fee_structure',
        )
        p = self.request.query_params
        if p.get('status'):
            qs = qs.filter(status=p['status'].upper())
        if p.get('term'):
            qs = qs.filter(fee_account__fee_structure__term__iexact=p['term'].strip())
        if p.get('student'):
            qs = qs.filter(fee_account__student_id=p['student'])
        if p.get('classroom'):
            qs = qs.filter(fee_account__student__classroom_id=p['classroom'])
        return qs.order_by('-paid_at', '-id')

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['parent_by_phone'] = {
            pp.phone_number: pp.full_name
            for pp in ParentProfile.objects.select_related('user').exclude(phone_number='')
        }
        return ctx


# ==========================================
# FEE ACCOUNTS (balances per student/term)
# ==========================================

class AdminFeeAccountListView(generics.ListAPIView):
    """
    GET /api/admin/fees/accounts/
    Optional filters: ?term=...  ?student=<id>  ?classroom=<id>
    """
    serializer_class = AdminFeeAccountSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        qs = StudentFeeAccount.objects.select_related(
            'student__user', 'student__classroom', 'fee_structure'
        ).prefetch_related('payments')  # total_paid/balance read payments per account
        p = self.request.query_params
        if p.get('term'):
            qs = qs.filter(fee_structure__term__iexact=p['term'].strip())
        if p.get('student'):
            qs = qs.filter(student_id=p['student'])
        if p.get('classroom'):
            qs = qs.filter(student__classroom_id=p['classroom'])
        return qs.order_by('student__admission_number', '-id')