from datetime import datetime
import logging
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from admin_app.models import TeacherProfile
from parents_app.daraja import DarajaError, initiate_stk_push, query_stk_status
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
    WorkerAttendanceOverrideSerializer,
    WorkerClockActionSerializer,
    WorkerInviteCreateSerializer,
    WorkerPayCreateSerializer,
    WorkerPaymentSerializer,
)
from .services import AttendanceError, check_in_worker, check_out_worker

User = get_user_model()
logger = logging.getLogger(__name__)


def _normalize_kenya_msisdn(raw_phone: str) -> str:
    digits = "".join(ch for ch in str(raw_phone or "") if ch.isdigit())
    if digits.startswith("254") and len(digits) == 12:
        return digits
    if digits.startswith("0") and len(digits) == 10:
        return f"254{digits[1:]}"
    if (digits.startswith("7") or digits.startswith("1")) and len(digits) == 9:
        return f"254{digits}"
    return ""


def _extract_stk_callback(body):
    stk_body = (
        body.get("Body")
        if isinstance(body, dict) and isinstance(body.get("Body"), dict)
        else {}
    )
    callback = (
        stk_body.get("stkCallback")
        if isinstance(stk_body.get("stkCallback"), dict)
        else {}
    )
    items = (callback.get("CallbackMetadata") or {}).get("Item") or []
    meta = {
        item.get("Name"): item.get("Value")
        for item in items
        if isinstance(item, dict) and item.get("Name")
    }
    return {
        "checkout_request_id": str(callback.get("CheckoutRequestID") or "").strip(),
        "result_code": callback.get("ResultCode"),
        "result_desc": str(callback.get("ResultDesc") or "").strip(),
        "mpesa_receipt": str(meta.get("MpesaReceiptNumber") or "").strip(),
    }


class IsSchoolAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        role = getattr(user, "role", "")
        return bool(
            user.is_staff
            or user.is_superuser
            or role in {"admin", "school_admin", "principal"}
        )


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
                {
                    "detail": "Worker record is referenced by existing records and cannot be deleted."
                },
                status=status.HTTP_409_CONFLICT,
            )
        if linked_user and not linked_user.is_staff and not linked_user.is_superuser:
            linked_user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class WorkerPayView(APIView):
    """
    Records a salary or wage payment for a worker, optionally triggering
    an M-Pesa STK Push prompt when stk_push=True / M-Pesa is selected.
    """

    permission_classes = [IsSchoolAdmin]

    def post(self, request, pk):
        with transaction.atomic():
            worker = get_object_or_404(SchoolWorker.objects.select_for_update(), pk=pk)

            raw_amount = request.data.get("amount")
            payload = request.data.copy()
            if raw_amount in (None, "") and worker.monthly_pay is not None:
                payload["amount"] = str(worker.monthly_pay)

            serializer = WorkerPayCreateSerializer(data=payload)
            serializer.is_valid(raise_exception=True)
            validated = serializer.validated_data

        use_stk = bool(request.data.get("stk_push"))
        raw_phone = request.data.get("phone_number") or worker.phone_number or ""
        msisdn = _normalize_kenya_msisdn(raw_phone)

        stk_data = None
        if use_stk:
            if not msisdn:
                return Response(
                    {
                        "detail": "Enter a valid Kenyan phone number (e.g. 0712345678 or 254712345678) for STK Push."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            callback_url = getattr(settings, "MPESA_WORKER_CALLBACK_URL", "") or getattr(
                settings, "MPESA_CALLBACK_URL", ""
            )
            if not callback_url:
                return Response(
                    {"detail": "MPESA_WORKER_CALLBACK_URL is not configured on the server."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

            whole_amount = int(round(float(validated["amount"])))
            if whole_amount < 1:
                return Response(
                    {"detail": "STK Push amount must be at least KES 1."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                stk_data = initiate_stk_push(
                    phone_number=msisdn,
                    amount=whole_amount,
                    account_reference=worker.staff_no or f"WRK{worker.pk}",
                    description=f"Pay {worker.full_name}"[:13],
                    callback_url=callback_url,
                )
            except DarajaError as exc:
                logger.warning("Worker STK push failed for worker %s: %s", worker.pk, exc)
                return Response(
                    {"detail": f"M-Pesa STK Push failed: {exc}"},
                    status=status.HTTP_502_BAD_GATEWAY,
                )

        with transaction.atomic():
            worker = get_object_or_404(SchoolWorker.objects.select_for_update(), pk=pk)
            checkout_id = str((stk_data or {}).get("CheckoutRequestID") or "").strip()
            reference_code = (
                validated["reference_code"]
                or checkout_id
                or f"WPMT-{timezone.localdate().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
            )
            notes = validated["notes"]
            if use_stk and msisdn:
                stk_note = f"STK Push sent to {msisdn}" + (
                    f" ({checkout_id})" if checkout_id else ""
                )
                notes = f"{notes} | {stk_note}" if notes else stk_note

            payment_status = (
                WorkerPayment.PaymentStatus.PENDING
                if use_stk and checkout_id
                else WorkerPayment.PaymentStatus.COMPLETED
            )

            payment = WorkerPayment.objects.create(
                worker=worker,
                amount=validated["amount"],
                pay_period=validated["pay_period"],
                payment_method=validated["payment_method"],
                status=payment_status,
                checkout_request_id=checkout_id[:100],
                reference_code=reference_code[:64],
                notes=notes[:255],
                paid_by=request.user,
                paid_at=timezone.now(),
            )
            worker.refresh_from_db()

        return Response(
            {
                "payment": WorkerPaymentSerializer(payment).data,
                "worker": SchoolWorkerSerializer(worker).data,
                "stk_push": stk_data,
            },
            status=status.HTTP_201_CREATED,
        )


class WorkerMpesaCallbackView(APIView):
    """
    POST /api/workers/mpesa/callback/<secret>/
    Safaricom calls this asynchronously with the final STK Push result.
    """

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request, secret):
        expected = getattr(settings, "MPESA_WORKER_CALLBACK_SECRET", "") or getattr(
            settings, "MPESA_CALLBACK_SECRET", ""
        )
        if not expected or secret != expected:
            logger.warning("Worker M-Pesa callback rejected: invalid secret")
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        body = request.data if isinstance(request.data, dict) else {}
        parsed = _extract_stk_callback(body)
        checkout_id = parsed["checkout_request_id"]
        if not checkout_id:
            return Response({"ResultCode": 0, "ResultDesc": "Accepted"})

        try:
            code_int = (
                int(parsed["result_code"])
                if parsed["result_code"] is not None
                else None
            )
        except (TypeError, ValueError):
            code_int = None

        receipt = parsed["mpesa_receipt"][:64]
        desc = parsed["result_desc"][:255]

        with transaction.atomic():
            payment = (
                WorkerPayment.objects.select_for_update()
                .filter(checkout_request_id=checkout_id)
                .first()
            )
            if not payment:
                payment = (
                    WorkerPayment.objects.select_for_update()
                    .filter(reference_code=checkout_id)
                    .first()
                )
            if not payment:
                payment = (
                    WorkerPayment.objects.select_for_update()
                    .filter(notes__icontains=checkout_id)
                    .order_by("-id")
                    .first()
                )

            if payment:
                payment.result_desc = desc
                if code_int == 0:
                    payment.status = WorkerPayment.PaymentStatus.COMPLETED
                    if receipt:
                        payment.mpesa_receipt = receipt
                        payment.reference_code = receipt
                    tag = f"[M-Pesa Confirmed{f': {receipt}' if receipt else ''}]"
                else:
                    payment.status = WorkerPayment.PaymentStatus.FAILED
                    tag = f"[M-Pesa Failed ({code_int}): {desc or 'Not completed'}]"

                if tag not in (payment.notes or ""):
                    payment.notes = f"{payment.notes} {tag}".strip()[:255]

                payment.save(
                    update_fields=[
                        "status",
                        "mpesa_receipt",
                        "result_desc",
                        "reference_code",
                        "notes",
                    ]
                )

        return Response({"ResultCode": 0, "ResultDesc": "Accepted"})


class WorkerPaymentQueryStatusView(APIView):
    """
    POST /api/admin/workers/payments/<int:pk>/query-status/
    Queries Daraja for the current STK Push status of a worker payment
    and updates status / result_desc when finalized.
    """

    permission_classes = [IsSchoolAdmin]

    def post(self, request, pk):
        payment = get_object_or_404(
            WorkerPayment.objects.select_related("worker", "paid_by"),
            pk=pk,
        )

        checkout_id = (payment.checkout_request_id or "").strip()
        if not checkout_id and (payment.reference_code or "").startswith("ws_CO_"):
            checkout_id = payment.reference_code.strip()

        if not checkout_id:
            return Response(
                {"detail": "This payment has no CheckoutRequestID to query on M-Pesa."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            daraja_res = query_stk_status(checkout_id)
        except DarajaError as exc:
            logger.warning(
                "STK query failed for WorkerPayment %s (%s): %s",
                payment.pk,
                checkout_id,
                exc,
            )
            return Response(
                {
                    "in_progress": True,
                    "query_rejected": True,
                    "detail": f"Could not query M-Pesa status: {exc}",
                    "payment": WorkerPaymentSerializer(payment).data,
                },
                status=status.HTTP_200_OK,
            )

        if isinstance(daraja_res, dict) and daraja_res.get("in_progress"):
            return Response(
                {
                    "in_progress": True,
                    "detail": "STK Push is still in progress on the phone.",
                    "payment": WorkerPaymentSerializer(payment).data,
                },
                status=status.HTTP_200_OK,
            )

        raw_code = (
            daraja_res.get("ResultCode") if isinstance(daraja_res, dict) else None
        )
        result_desc = str(
            (daraja_res.get("ResultDesc") if isinstance(daraja_res, dict) else "")
            or ""
        ).strip()[:255]

        try:
            code_int = int(raw_code) if raw_code is not None else None
        except (TypeError, ValueError):
            code_int = None

        with transaction.atomic():
            locked = (
                WorkerPayment.objects.select_for_update()
                .select_related("worker", "paid_by")
                .filter(pk=payment.pk)
                .first()
            )
            if not locked:
                return Response(
                    {"detail": "Payment not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            if not locked.checkout_request_id:
                locked.checkout_request_id = checkout_id[:100]

            if result_desc:
                locked.result_desc = result_desc

            if code_int == 0:
                locked.status = WorkerPayment.PaymentStatus.COMPLETED
                tag = "[M-Pesa Confirmed via Status Query]"
                if tag not in (locked.notes or ""):
                    locked.notes = f"{locked.notes} {tag}".strip()[:255]
                locked.save(
                    update_fields=[
                        "checkout_request_id",
                        "status",
                        "result_desc",
                        "notes",
                    ]
                )
            elif code_int is not None:
                if locked.status != WorkerPayment.PaymentStatus.COMPLETED:
                    locked.status = WorkerPayment.PaymentStatus.FAILED
                    tag = f"[M-Pesa Failed ({code_int}): {result_desc or 'Not completed'}]"
                    if tag not in (locked.notes or ""):
                        locked.notes = f"{locked.notes} {tag}".strip()[:255]
                    locked.save(
                        update_fields=[
                            "checkout_request_id",
                            "status",
                            "result_desc",
                            "notes",
                        ]
                    )
                else:
                    locked.save(update_fields=["checkout_request_id", "result_desc"])
            else:
                locked.save(update_fields=["checkout_request_id", "result_desc"])

            locked.refresh_from_db()

        return Response(
            {
                "in_progress": False,
                "daraja_query": daraja_res,
                "payment": WorkerPaymentSerializer(locked).data,
            },
            status=status.HTTP_200_OK,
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
    """Admin views all daily attendance (with date/worker filters & summary); a logged-in worker views their own logs."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        worker = getattr(request.user, "school_worker_profile", None)
        is_admin = IsSchoolAdmin().has_permission(request, self)

        if is_admin:
            qs = WorkerAttendanceLog.objects.select_related("worker", "geofence").all()

            target_date = (request.query_params.get("date") or "").strip()
            if target_date:
                qs = qs.filter(work_date=target_date)

            worker_id = (request.query_params.get("worker_id") or "").strip()
            if worker_id:
                qs = qs.filter(worker_id=worker_id)

            staff_no = (request.query_params.get("staff_no") or "").strip()
            if staff_no:
                qs = qs.filter(worker__staff_no__iexact=staff_no)

            agg = qs.aggregate(
                total_logs=Count("id"),
                checked_in=Count("id", filter=Q(check_in_at__isnull=False)),
                checked_out=Count("id", filter=Q(check_out_at__isnull=False)),
                verified=Count(
                    "id",
                    filter=Q(verification_status=WorkerAttendanceLog.VerificationStatus.VERIFIED),
                ),
                flagged=Count(
                    "id",
                    filter=Q(verification_status=WorkerAttendanceLog.VerificationStatus.OUT_OF_BOUNDS),
                ),
            )

            logs_list = list(qs[:200])
            hours_values = [row.hours_worked for row in logs_list if row.hours_worked is not None]
            avg_hours = round(sum(hours_values) / len(hours_values), 2) if hours_values else 0.0

            summary = {
                "total_logs": agg["total_logs"] or 0,
                "checked_in": agg["checked_in"] or 0,
                "checked_out": agg["checked_out"] or 0,
                "still_on_duty": max(0, (agg["checked_in"] or 0) - (agg["checked_out"] or 0)),
                "verified": agg["verified"] or 0,
                "flagged": agg["flagged"] or 0,
                "avg_hours_worked": avg_hours,
            }

            serializer = WorkerAttendanceLogSerializer(logs_list, many=True)
            return Response({"logs": serializer.data, "summary": summary})

        if worker:
            qs = WorkerAttendanceLog.objects.select_related("worker", "geofence").filter(worker=worker)
            target_date = (request.query_params.get("date") or "").strip()
            if target_date:
                qs = qs.filter(work_date=target_date)
            serializer = WorkerAttendanceLogSerializer(qs[:200], many=True)
            return Response({"logs": serializer.data})

        return Response({"detail": "Not authorized."}, status=status.HTTP_403_FORBIDDEN)


class WorkerAttendanceOverrideView(APIView):
    """
    POST /api/admin/workers/attendance/override/
    Allows a school admin to create or override a worker's daily attendance log.
    """

    permission_classes = [IsSchoolAdmin]

    @transaction.atomic
    def post(self, request):
        serializer = WorkerAttendanceOverrideSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        worker = get_object_or_404(SchoolWorker, pk=data["worker_id"])
        work_date = data.get("work_date") or timezone.localdate()
        active_geofence = SchoolGeofence.objects.filter(is_active=True).first()
        tz = timezone.get_current_timezone()

        log, _ = WorkerAttendanceLog.objects.select_for_update().get_or_create(
            worker=worker,
            work_date=work_date,
            defaults={
                "geofence": active_geofence,
                "verification_status": WorkerAttendanceLog.VerificationStatus.MANUAL_OVERRIDE,
            },
        )

        if active_geofence and not log.geofence:
            log.geofence = active_geofence

        if "check_in_time" in data:
            if data["check_in_time"]:
                dt_in = datetime.combine(work_date, data["check_in_time"])
                log.check_in_at = (
                    timezone.make_aware(dt_in, tz) if timezone.is_naive(dt_in) else dt_in
                )
            else:
                log.check_in_at = None

        if "check_out_time" in data:
            if data["check_out_time"]:
                dt_out = datetime.combine(work_date, data["check_out_time"])
                log.check_out_at = (
                    timezone.make_aware(dt_out, tz) if timezone.is_naive(dt_out) else dt_out
                )
            else:
                log.check_out_at = None

        if not log.check_in_at and "check_in_time" not in data:
            dt_default_in = datetime.combine(
                work_date, datetime.strptime("08:00", "%H:%M").time()
            )
            log.check_in_at = timezone.make_aware(dt_default_in, tz)

        log.verification_status = data.get(
            "verification_status",
            WorkerAttendanceLog.VerificationStatus.MANUAL_OVERRIDE,
        )

        incoming_notes = (data.get("notes") or "").strip()
        if incoming_notes:
            log.notes = incoming_notes[:255]
        elif not log.notes:
            admin_name = getattr(request.user, "username", "admin")
            log.notes = f"Admin override by {admin_name}"[:255]

        log.save()

        return Response(
            {"attendance": WorkerAttendanceLogSerializer(log).data},
            status=status.HTTP_200_OK,
        )