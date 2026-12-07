import uuid

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from admin_app.models import TeacherProfile
from .models import (
    BomTeacherPayment,
    SchoolGeofence,
    SchoolWorker,
    WorkerAttendanceLog,
    WorkerInviteToken,
    WorkerPayment,
)
from .serializers import (
    BomTeacherPaymentSerializer,
    CreateBomTeacherPaymentSerializer,
    SchoolGeofenceSerializer,
    SchoolWorkerSerializer,
    WorkerAttendanceLogSerializer,
    WorkerClockActionSerializer,
    WorkerInviteCreateSerializer,
    WorkerPayCreateSerializer,
    WorkerPaymentSerializer,
)
from .services import AttendanceError, check_in_worker, check_out_worker

User = get_user_model()


class IsSchoolAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        role = getattr(user, "role", "")
        return bool(user.is_staff or user.is_superuser or role in {"admin", "school_admin", "principal"})


class WorkerListCreateView(APIView):
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        qs = SchoolWorker.objects.select_related("user").prefetch_related("payments").all()
        category = request.query_params.get("category")
        worker_status = request.query_params.get("status")
        q = (request.query_params.get("q") or "").strip().lower()

        if category and category != "ALL":
            qs = qs.filter(category=category)
        if worker_status and worker_status != "ALL":
            qs = qs.filter(status=worker_status)

        workers = list(qs)
        if q:
            workers = [
                w
                for w in workers
                if q in (w.full_name or "").lower()
                or q in (w.staff_no or "").lower()
                or q in (w.role or "").lower()
                or q in (w.phone_number or "").lower()
                or q in (w.duty_area or "").lower()
            ]

        serializer = SchoolWorkerSerializer(workers, many=True)
        return Response({"workers": serializer.data})

    @transaction.atomic
    def post(self, request):
        payload = request.data.copy()
        category = payload.get("category") or SchoolWorker.Category.GROUNDSMAN
        payload.setdefault("category", category)
        payload.setdefault(
            "employment_type",
            SchoolWorker.EmploymentType.BOM
            if category == SchoolWorker.Category.BOM_TEACHER
            else SchoolWorker.EmploymentType.CONTRACT,
        )
        payload.setdefault("date_joined", timezone.localdate().isoformat())

        serializer = SchoolWorkerSerializer(data=payload)
        serializer.is_valid(raise_exception=True)
        worker = serializer.save()

        invite = WorkerInviteToken.issue_for_worker(worker)
        response_data = SchoolWorkerSerializer(
            worker,
            context={"invite_token": invite.token},
        ).data
        return Response({"worker": response_data}, status=status.HTTP_201_CREATED)


class WorkerDetailView(APIView):
    permission_classes = [IsSchoolAdmin]

    def patch(self, request, pk):
        worker = get_object_or_404(
            SchoolWorker.objects.select_related("user").prefetch_related("payments"),
            pk=pk,
        )
        serializer = SchoolWorkerSerializer(worker, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        worker = serializer.save()
        return Response({"worker": SchoolWorkerSerializer(worker).data})

    @transaction.atomic
    def delete(self, request, pk):
        worker = get_object_or_404(SchoolWorker, pk=pk)
        if worker.payments.exists() or worker.attendance_logs.exists():
            return Response(
                {
                    "detail": "Cannot delete a worker who has payment or attendance records. "
                    "Set their status to 'Inactive' instead to preserve records."
                },
                status=status.HTTP_409_CONFLICT,
            )
        linked_user = worker.user
        try:
            worker.delete()
        except ProtectedError:
            return Response(
                {"detail": "Worker record is referenced by existing records and cannot be deleted."},
                status=status.HTTP_409_CONFLICT,
            )
        if linked_user and not linked_user.is_staff and not linked_user.is_superuser:
            linked_user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class WorkerPayView(APIView):
    """Records a salary or wage payment for a worker."""

    permission_classes = [IsSchoolAdmin]

    @transaction.atomic
    def post(self, request, pk):
        worker = get_object_or_404(SchoolWorker.objects.select_for_update(), pk=pk)
        serializer = WorkerPayCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        reference_code = (
            validated["reference_code"]
            or f"WPMT-{timezone.localdate().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        )

        payment = WorkerPayment.objects.create(
            worker=worker,
            amount=validated["amount"],
            pay_period=validated["pay_period"],
            payment_method=validated["payment_method"],
            reference_code=reference_code,
            notes=validated["notes"],
            paid_by=request.user,
            paid_at=timezone.now(),
        )
        return Response(
            {
                "payment": WorkerPaymentSerializer(payment).data,
                "worker": SchoolWorkerSerializer(worker).data,
            },
            status=status.HTTP_201_CREATED,
        )


class WorkerPaymentListView(APIView):
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        qs = WorkerPayment.objects.select_related("worker", "paid_by").all()
        worker_id = request.query_params.get("worker_id")
        if worker_id:
            qs = qs.filter(worker_id=worker_id)
        serializer = WorkerPaymentSerializer(qs[:200], many=True)
        return Response({"payments": serializer.data})


class AdminBomTeacherPaymentsListView(APIView):
    """GET /api/admin/teachers/payments/ — BoM teacher payouts only."""

    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        qs = BomTeacherPayment.objects.select_related("teacher", "teacher__user", "paid_by").all()
        pay_period = request.query_params.get("pay_period")
        if pay_period:
            qs = qs.filter(pay_period=pay_period.strip())
        teacher_id = request.query_params.get("teacher_id")
        if teacher_id:
            qs = qs.filter(teacher_id=teacher_id)

        serializer = BomTeacherPaymentSerializer(qs[:200], many=True)
        return Response({"payments": serializer.data})


class AdminPayBomTeacherView(APIView):
    """POST /api/admin/teachers/<int:teacher_id>/pay/ — Record a BoM teacher payout."""

    permission_classes = [IsSchoolAdmin]

    @transaction.atomic
    def post(self, request, teacher_id):
        teacher = get_object_or_404(TeacherProfile.objects.select_for_update(), pk=teacher_id)
        comp_attr = str(
            getattr(teacher, "compensation_type", "")
            or getattr(teacher, "teacher_type", "")
            or getattr(teacher, "employment_type", "")
            or ""
        ).strip().lower()
        if comp_attr in {"tsc", "government", "regular"}:
            return Response(
                {"detail": "Selected teacher is not a BoM-paid teacher."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = CreateBomTeacherPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        reference_code = (
            validated["reference_code"]
            or f"BPMT-{timezone.localdate().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        )

        payment = BomTeacherPayment.objects.create(
            teacher=teacher,
            amount=validated["amount"],
            pay_period=validated["pay_period"].strip(),
            compensation_type="BoM",
            payment_method=validated["payment_method"],
            reference_code=reference_code,
            notes=validated["notes"].strip(),
            paid_by=request.user,
            paid_at=timezone.now(),
        )
        return Response(
            {
                "id": payment.id,
                "reference_code": payment.reference_code,
                "payment": BomTeacherPaymentSerializer(payment).data,
            },
            status=status.HTTP_201_CREATED,
        )


class WorkerActivateAccountView(APIView):
    """Allows a newly added worker to set their login credentials using an admin invite token."""

    permission_classes = [permissions.AllowAny]
    throttle_scope = "worker_activate"

    @transaction.atomic
    def post(self, request):
        serializer = WorkerInviteCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_val = serializer.validated_data["invite_token"]
        staff_no = serializer.validated_data["staff_no"]
        password = serializer.validated_data["password"]

        invite = (
            WorkerInviteToken.objects.select_for_update()
            .select_related("worker")
            .filter(token=token_val, worker__staff_no__iexact=staff_no)
            .first()
        )
        if not invite or not invite.is_valid:
            return Response(
                {"detail": "Invalid or expired invite token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        worker = invite.worker
        if worker.user_id:
            return Response(
                {"detail": "This worker account is already activated."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        username = staff_no.lower()
        if User.objects.filter(username=username).exists():
            username = f"worker_{worker.id}_{staff_no.lower()}"

        parts = worker.full_name.strip().split(" ", 1)
        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=parts[0],
            last_name=parts[1] if len(parts) > 1 else "",
        )
        if hasattr(user, "role"):
            user.role = "worker"
            user.save(update_fields=["role"])

        worker.user = user
        worker.save(update_fields=["user"])

        invite.used_at = timezone.now()
        invite.save(update_fields=["used_at"])

        return Response(
            {"detail": "Account activated. You can now sign in.", "username": user.username},
            status=status.HTTP_201_CREATED,
        )


class GeofenceConfigView(APIView):
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        gf = SchoolGeofence.objects.filter(is_active=True).first()
        if not gf:
            return Response({"geofence": None})
        return Response({"geofence": SchoolGeofenceSerializer(gf).data})

    @transaction.atomic
    def put(self, request):
        serializer = SchoolGeofenceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        SchoolGeofence.objects.filter(is_active=True).update(is_active=False)
        gf = serializer.save(is_active=True)
        return Response({"geofence": SchoolGeofenceSerializer(gf).data})


class WorkerCheckInView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "worker_attendance"

    def post(self, request):
        worker = getattr(request.user, "school_worker_profile", None)
        if not worker:
            return Response(
                {"detail": "No worker profile is linked to this account."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = WorkerClockActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            log = check_in_worker(
                worker=worker,
                lat=data["latitude"],
                lng=data["longitude"],
                accuracy_m=data.get("accuracy_meters"),
                notes=data.get("notes", ""),
            )
        except AttendanceError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)

        return Response(
            {"attendance": WorkerAttendanceLogSerializer(log).data},
            status=status.HTTP_200_OK,
        )


class WorkerCheckOutView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "worker_attendance"

    def post(self, request):
        worker = getattr(request.user, "school_worker_profile", None)
        if not worker:
            return Response(
                {"detail": "No worker profile is linked to this account."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = WorkerClockActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            log = check_out_worker(
                worker=worker,
                lat=data["latitude"],
                lng=data["longitude"],
                accuracy_m=data.get("accuracy_meters"),
                notes=data.get("notes", ""),
            )
        except AttendanceError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)

        return Response(
            {"attendance": WorkerAttendanceLogSerializer(log).data},
            status=status.HTTP_200_OK,
        )


class WorkerAttendanceListView(APIView):
    """Admin views all daily attendance; a logged-in worker views their own logs."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        worker = getattr(request.user, "school_worker_profile", None)
        is_admin = IsSchoolAdmin().has_permission(request, self)

        if is_admin:
            qs = WorkerAttendanceLog.objects.select_related("worker", "geofence").all()
            target_date = request.query_params.get("date")
            if target_date:
                qs = qs.filter(work_date=target_date)
        elif worker:
            qs = WorkerAttendanceLog.objects.select_related("worker", "geofence").filter(worker=worker)
        else:
            return Response({"detail": "Not authorized."}, status=status.HTTP_403_FORBIDDEN)

        serializer = WorkerAttendanceLogSerializer(qs[:200], many=True)
        return Response({"logs": serializer.data})