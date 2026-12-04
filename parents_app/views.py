from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
import logging

from django.conf import settings
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from admin_app.models import ParentProfile, StudentProfile
from student_app.models import AssignmentSubmission, ExamSubmission
from teachers_app.models import StudentMark

from .permissions import (
    IsAdminUserOrStaff,
    IsParentProfileOwner,
    IsParentReadOnly,
    get_linked_children,
    resolve_child_for_parent,
)
from .serializers import (
    ParentAssignmentSubmissionSerializer,
    ParentChildSerializer,
    ParentExamSubmissionSerializer,
    ParentProfileDetailSerializer,
    ParentStudentMarkSerializer,
)
from decimal import Decimal, InvalidOperation
import uuid

from django.db import transaction
from rest_framework import permissions
from admin_app.models import FeePayment, StudentFeeAccount
from .serializers import (
    ParentChildSerializer,
    ParentFeePaymentSerializer,
    ParentStudentFeeAccountSerializer,
    normalize_phone_number,
)
from .daraja import DarajaError, initiate_stk_push
from datetime import timedelta
from django.utils import timezone


class IsParentUser(permissions.BasePermission):
    """Ensures the authenticated user has an associated ParentProfile."""

    message = "Only parent accounts can access this resource."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return ParentProfile.objects.filter(user=request.user).exists()


class ParentFeesView(APIView):
    """
    GET /me/fees/
    Optional query params:
      - ?child=<student_profile_id>
      - ?term=<term_string> (e.g., "Term 1 2026")
    """

    permission_classes = [permissions.IsAuthenticated, IsParentUser]

    def get(self, request):
        parent = get_object_or_404(
            ParentProfile.objects.prefetch_related(
                "children__user",
                "children__classroom",
                "children__fee_accounts__fee_structure__classroom",
                "children__fee_accounts__payments",
            ),
            user=request.user,
        )

        children_qs = parent.children.all()
        child_id = request.query_params.get("child")
        term_filter = request.query_params.get("term")

        if child_id:
            selected_child = children_qs.filter(pk=child_id).first()
            if not selected_child:
                return Response(
                    {"detail": "Child not found or not linked to your parent account."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            target_children = [selected_child]
        else:
            target_children = list(children_qs)

        accounts_qs = StudentFeeAccount.objects.filter(
            student__in=target_children
        ).select_related(
            "student__user",
            "fee_structure__classroom",
        ).prefetch_related("payments")

        if term_filter:
            accounts_qs = accounts_qs.filter(fee_structure__term__iexact=term_filter.strip())

        total_balance = sum((acct.balance for acct in accounts_qs), Decimal("0.00"))
        total_payable = sum((acct.total_payable for acct in accounts_qs), Decimal("0.00"))
        total_paid = sum((acct.total_paid for acct in accounts_qs), Decimal("0.00"))

        return Response(
            {
                "parent": {
                    "id": parent.id,
                    "full_name": parent.full_name,
                    "phone_number": parent.phone_number,
                },
                "summary": {
                    "total_payable": f"{total_payable:.2f}",
                    "total_paid": f"{total_paid:.2f}",
                    "total_balance": f"{total_balance:.2f}",
                },
                "children": ParentChildSerializer(target_children, many=True).data,
                "fee_accounts": ParentStudentFeeAccountSerializer(accounts_qs, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class ParentFeePayView(APIView):
    """
    POST /me/fees/pay/
    Payload:
      {
        "child_id": 1,
        "fee_account_id": 3,   // optional; defaults to the child's latest fee account
        "amount": 5000,
        "phone_number": "0712345678" // optional; defaults to parent's normalized phone_number
      }
    """

    permission_classes = [permissions.IsAuthenticated, IsParentUser]

    @transaction.atomic
    def post(self, request):
        parent = get_object_or_404(
            ParentProfile.objects.prefetch_related("children"),
            user=request.user,
        )

        child_id = request.data.get("child_id")
        if not child_id:
            return Response(
                {"detail": "child_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        child = parent.children.filter(pk=child_id).first()
        if not child:
            return Response(
                {"detail": "Child not found or not linked to your parent account."},
                status=status.HTTP_404_NOT_FOUND,
            )

        fee_account_id = request.data.get("fee_account_id")
        if fee_account_id:
            fee_account = get_object_or_404(
                StudentFeeAccount.objects.select_related("fee_structure", "student"),
                pk=fee_account_id,
                student=child,
            )
        else:
            fee_account = (
                StudentFeeAccount.objects.select_related("fee_structure", "student")
                .filter(student=child)
                .first()
            )
            if not fee_account:
                return Response(
                    {"detail": "No fee account found for this student."},
                    status=status.HTTP_404_NOT_FOUND,
                )

        raw_amount = request.data.get("amount")
        try:
            amount = Decimal(str(raw_amount)).quantize(Decimal("0.01"))
        except (InvalidOperation, TypeError, ValueError):
            return Response(
                {"amount": ["Enter a valid payment amount."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if amount <= Decimal("0.00"):
            return Response(
                {"amount": ["Payment amount must be greater than zero."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        balance = fee_account.balance
        if balance <= Decimal("0.00"):
            return Response(
                {"detail": "This term is fully paid. There is no balance to pay."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if amount > balance:
            return Response(
                {"amount": [f"Amount exceeds the outstanding balance of KES {balance:,.2f}."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_phone = request.data.get("phone_number") or parent.phone_number
        phone_number = normalize_phone_number(raw_phone)
        if not phone_number or not phone_number.startswith("254") or len(phone_number) != 12:
            return Response(
                {"phone_number": ["Enter a valid Kenyan M-Pesa number (e.g., 0712345678 or 254712345678)."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
                

        StudentFeeAccount.objects.select_for_update().get(pk=fee_account.pk)

        if FeePayment.objects.filter(
            fee_account=fee_account,
            status="PENDING",
            paid_at__gte=timezone.now() - timedelta(minutes=2),
        ).exists():
            return Response(
                {"detail": "An M-Pesa prompt was just sent for this account. Enter your PIN on your phone, or wait 2 minutes before trying again."},
                status=status.HTTP_409_CONFLICT,
            )

        # Temporary reference until Safaricom Daraja STK Push callback updates M-Pesa receipt code
        temp_ref = f"PENDING-{uuid.uuid4().hex[:12].upper()}"

        payment = FeePayment.objects.create(
            fee_account=fee_account,
            amount=amount,
            method="MPESA",
            reference_code=temp_ref,
            payer_phone=phone_number,
            status="PENDING",
        )

        temp_ref = f"PENDING-{uuid.uuid4().hex[:12].upper()}"

        payment = FeePayment.objects.create(
            fee_account=fee_account,
            amount=amount,
            method="MPESA",
            reference_code=temp_ref,
            payer_phone=phone_number,
            status="PENDING",
        )

        try:
            stk = initiate_stk_push(
                phone_number=phone_number,
                amount=int(amount),
                account_reference=child.admission_number,
                description=f"{fee_account.fee_structure.term} Fees",
            )
        except DarajaError as exc:
            payment.status = "FAILED"
            payment.save(update_fields=["status"])
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        payment.checkout_request_id = stk.get("CheckoutRequestID", "")
        payment.save(update_fields=["checkout_request_id"])

        return Response(
            {
                "message": f"M-Pesa prompt sent to {phone_number}. Enter your PIN to pay KES {amount:,.2f}.",
                "payment": ParentFeePaymentSerializer(payment).data,
                "updated_balance": f"{fee_account.balance:.2f}",
            },
            status=status.HTTP_201_CREATED,
        )

logger = logging.getLogger(__name__)

# Which exam counts as the "final" mark for a subject (highest priority first).
EXAM_PRIORITY = ["End Term", "Mid Term", "Opener"]


def _multiple_children_response(request, message):
    children = get_linked_children(request.user)
    return Response(
        {
            "detail": message,
            "children": ParentChildSerializer(children, many=True).data,
        },
        status=status.HTTP_200_OK,
    )


def build_report_card_data(child, term=None, year=None):
    base_qs = StudentMark.objects.filter(student=child).order_by("-year", "-id")
    if not base_qs.exists():
        return {
            "child": ParentChildSerializer(child).data,
            "term": term,
            "year": year,
            "subjects": [],
            "summary": {
                "subject_count": 0,
                "total_marks": "0.00",
                "average_marks": "0.00",
            },
        }

    latest = base_qs.first()
    selected_term = (term or latest.term).strip()
    if year is not None and year != "":
        try:
            selected_year = int(str(year).strip())
        except ValueError:
            raise NotFound("Invalid year parameter.")
    else:
        selected_year = latest.year

    marks_qs = StudentMark.objects.filter(
        student=child,
        term__iexact=selected_term,
        year=selected_year,
    ).order_by("subject", "exam_type")

    grouped = {}
    for entry in marks_qs:
        row = grouped.setdefault(
            entry.subject,
            {
                "subject_code": entry.subject,
                "subject": entry.get_subject_display(),
                "class_name": entry.class_name,
                "exams": {},
            },
        )
        row["class_name"] = entry.class_name
        row["exams"][entry.exam_type] = str(entry.marks)

    subjects_list = []
    total = Decimal("0.00")
    for item in grouped.values():
        final = next(
            (
                Decimal(item["exams"][key])
                for key in EXAM_PRIORITY
                if key in item["exams"]
            ),
            Decimal("0.00"),
        )
        total += final
        subjects_list.append(
            {
                "subject_code": item["subject_code"],
                "subject": item["subject"],
                "class_name": item["class_name"],
                "exams": item["exams"],
                "marks": str(final),
            }
        )

    count = len(subjects_list)
    average = (
        (total / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if count
        else Decimal("0.00")
    )

    return {
        "child": ParentChildSerializer(child).data,
        "term": selected_term,
        "year": selected_year,
        "subjects": subjects_list,
        "summary": {
            "subject_count": count,
            "total_marks": str(
                total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            ),
            "average_marks": str(average),
        },
    }


# ---------------------------------------------------------------------------
# Parent (read-only) views
# ---------------------------------------------------------------------------
class ParentMeView(APIView):
    permission_classes = [IsParentProfileOwner]

    def get(self, request):
        parent_profile = getattr(request.user, "parent_profile", None)
        if not parent_profile:
            raise PermissionDenied("Parent profile not found.")
        return Response(
            ParentProfileDetailSerializer(parent_profile).data,
            status=status.HTTP_200_OK,
        )

    def patch(self, request):
        parent_profile = getattr(request.user, "parent_profile", None)
        if not parent_profile:
            raise PermissionDenied("Parent profile not found.")

        try:
            serializer = ParentProfileDetailSerializer(
                parent_profile,
                data=request.data,
                partial=True,
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception:
            logger.exception("Error updating parent profile for user %s", request.user.pk)
            raise


class ParentChildrenListView(APIView):
    permission_classes = [IsParentReadOnly]

    def get(self, request):
        children = get_linked_children(request.user)
        return Response(
            {"children": ParentChildSerializer(children, many=True).data},
            status=status.HTTP_200_OK,
        )


class ParentSubmissionsView(APIView):
    permission_classes = [IsParentReadOnly]

    def get(self, request):
        child = resolve_child_for_parent(
            request.user, student_id=request.query_params.get("student_id")
        )
        if child is None:
            return _multiple_children_response(
                request,
                "Multiple children linked. Pass ?student_id=<id> to view a specific child.",
            )

        assignment_qs = (
            AssignmentSubmission.objects.filter(student=child.user)
            .select_related("assignment")
            .order_by("-submitted_at")
        )
        exam_qs = (
            ExamSubmission.objects.filter(student=child.user)
            .select_related("exam")
            .order_by("-submitted_at")
        )

        return Response(
            {
                "child": ParentChildSerializer(child).data,
                "assignments": ParentAssignmentSubmissionSerializer(
                    assignment_qs, many=True
                ).data,
                "exams": ParentExamSubmissionSerializer(exam_qs, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class ParentMarksView(APIView):
    """Read-only term and exam marks for a linked child."""

    permission_classes = [IsParentReadOnly]

    def get(self, request):
        child = resolve_child_for_parent(
            request.user, student_id=request.query_params.get("student_id")
        )
        if child is None:
            return _multiple_children_response(
                request,
                "Multiple children linked. Pass ?student_id=<id> to select a child.",
            )

        qs = StudentMark.objects.filter(student=child).order_by(
            "-year", "term", "exam_type", "subject"
        )

        term = request.query_params.get("term")
        year = request.query_params.get("year")
        exam_type = request.query_params.get("exam_type")

        if term:
            qs = qs.filter(term__iexact=term.strip())
        if year:
            try:
                qs = qs.filter(year=int(year.strip()))
            except ValueError:
                raise NotFound("Invalid year parameter.")
        if exam_type:
            qs = qs.filter(exam_type__iexact=exam_type.strip())

        return Response(
            {
                "child": ParentChildSerializer(child).data,
                "filters": {"term": term, "year": year, "exam_type": exam_type},
                "marks": ParentStudentMarkSerializer(qs, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class ParentReportCardView(APIView):
    """
    GET /api/parents/me/report-card/?student_id=...&term=Term%201&year=2026
    Aggregates a linked child's StudentMark records by subject for a term and year.
    """

    permission_classes = [IsParentReadOnly]

    def get(self, request):
        child = resolve_child_for_parent(
            request.user, student_id=request.query_params.get("student_id")
        )
        if child is None:
            return _multiple_children_response(
                request,
                "Multiple children linked. Pass ?student_id=<id> to view a report card.",
            )

        payload = build_report_card_data(
            child,
            term=request.query_params.get("term"),
            year=request.query_params.get("year"),
        )
        return Response(payload, status=status.HTTP_200_OK)


# ---------------------------------------------------------------------------
# Admin views
# ---------------------------------------------------------------------------
class ManageParentChildrenSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["add", "remove", "set"], default="add")
    student_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        default=list,
    )
    admission_numbers = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        default=list,
    )

    def validate(self, attrs):
        action = attrs.get("action")
        student_ids = attrs.get("student_ids", [])
        admission_numbers = [
            adm.strip()
            for adm in attrs.get("admission_numbers", [])
            if adm and adm.strip()
        ]
        attrs["admission_numbers"] = admission_numbers

        if action in ("add", "remove") and not student_ids and not admission_numbers:
            raise serializers.ValidationError(
                "Provide at least one item in student_ids or admission_numbers."
            )
        return attrs


class AdminParentListView(ListAPIView):
    """
    GET /api/parents/admin/parents/?q=<search>
    Lists ParentProfile records with their linked children for admin selection.
    """

    permission_classes = [IsAdminUserOrStaff]
    serializer_class = ParentProfileDetailSerializer

    def get_queryset(self):
        qs = (
            ParentProfile.objects.select_related("user")
            .prefetch_related("children__user", "children__classroom")
            .order_by("user__first_name", "user__last_name", "user__username")
        )
        query = (self.request.query_params.get("q") or "").strip()
        if query:
            qs = qs.filter(
                Q(user__username__icontains=query)
                | Q(user__first_name__icontains=query)
                | Q(user__last_name__icontains=query)
                | Q(user__email__icontains=query)
                | Q(phone_number__icontains=query)
                | Q(children__admission_number__icontains=query)
            ).distinct()
        return qs


class AdminStudentSearchView(ListAPIView):
    """
    GET /api/parents/admin/students/?q=<search>
    Searches StudentProfile records by admission number, name, username, or classroom.
    """

    permission_classes = [IsAdminUserOrStaff]
    serializer_class = ParentChildSerializer

    def get_queryset(self):
        qs = StudentProfile.objects.select_related("user", "classroom").order_by(
            "admission_number", "user__first_name"
        )
        query = (self.request.query_params.get("q") or "").strip()
        if query:
            qs = qs.filter(
                Q(admission_number__icontains=query)
                | Q(user__username__icontains=query)
                | Q(user__first_name__icontains=query)
                | Q(user__last_name__icontains=query)
                | Q(surname__icontains=query)
                | Q(classroom__name__icontains=query)
            ).distinct()
        return qs[:50]


class AdminParentChildrenView(APIView):
    """
    POST /api/parents/admin/<parent_profile_id>/children/
- "add":    link additional StudentProfile records
- "remove": unlink specified StudentProfile records
- "set":    replace linked children (empty list clears all)
    """

    permission_classes = [IsAdminUserOrStaff]

    def post(self, request, parent_id):
        parent_profile = get_object_or_404(
            ParentProfile.objects.select_related("user"), pk=parent_id
        )

        serializer = ManageParentChildrenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        action = serializer.validated_data["action"]
        student_ids = serializer.validated_data["student_ids"]
        admission_numbers = serializer.validated_data["admission_numbers"]

        matched_students = list(
            StudentProfile.objects.select_related("user", "classroom")
            .filter(Q(id__in=student_ids) | Q(admission_number__in=admission_numbers))
            .distinct()
        )

        found_ids = {s.id for s in matched_students}
        found_admissions = {
            s.admission_number.strip().lower()
            for s in matched_students
            if s.admission_number
        }

        missing_ids = [sid for sid in student_ids if sid not in found_ids]
        missing_admissions = [
            adm for adm in admission_numbers if adm.lower() not in found_admissions
        ]

        if missing_ids or missing_admissions:
            return Response(
                {
                    "detail": "One or more student profiles could not be found.",
                    "missing_student_ids": missing_ids,
                    "missing_admission_numbers": missing_admissions,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        if action == "add":
            parent_profile.children.add(*matched_students)
        elif action == "remove":
            parent_profile.children.remove(*matched_students)
        elif action == "set":
            parent_profile.children.set(matched_students)

        updated_children = parent_profile.children.select_related(
            "user", "classroom"
        ).order_by("user__first_name", "admission_number")

        return Response(
            {
                "parent_profile_id": parent_profile.id,
                "parent_username": parent_profile.user.username,
                "action": action,
                "children": ParentChildSerializer(updated_children, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------------
# WhatsApp Cloud API Webhook
# ---------------------------------------------------------------------------
class WhatsAppWebhookView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        mode = request.query_params.get("hub.mode")
        token = request.query_params.get("hub.verify_token")
        challenge = request.query_params.get("hub.challenge")
        expected_token = getattr(settings, "WHATSAPP_VERIFY_TOKEN", "")

        if mode == "subscribe" and expected_token and token == expected_token:
            return HttpResponse(challenge or "", status=200)
        return Response({"detail": "Invalid verify token."}, status=status.HTTP_403_FORBIDDEN)

    def post(self, request):
        from .whatsapp import build_whatsapp_reply, send_whatsapp_text

        data = request.data if isinstance(request.data, dict) else {}
        replies = []

        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for msg in value.get("messages", []):
                    if msg.get("type") != "text":
                        continue
                    sender = msg.get("from", "")
                    body = (msg.get("text") or {}).get("body", "")
                    reply_text = build_whatsapp_reply(sender, body)
                    send_result = send_whatsapp_text(sender, reply_text)
                    replies.append({"to": sender, "send_result": send_result})

        return Response({"status": "ok", "replies": replies}, status=status.HTTP_200_OK)