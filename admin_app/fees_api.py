"""
Admin fee management API: fee structures, student fee accounts, manual payments.

Place this file in admin_app/ next to views.py. It is routed from admin_app/urls.py.
It imports from .models and .serializers only (never from views.py), so there is
no circular import.
"""
import logging
import re
import uuid
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import FeePayment, FeeStructure, StudentFeeAccount, StudentProfile
from .serializers import AdminFeePaymentSerializer
from parents_app.fee_services import notify_payment_completed

logger = logging.getLogger(__name__)

TERM_RE = re.compile(r"^term\s*([1-3])\s*(\d{4})$", re.IGNORECASE)


def _student_full_name(student):
    parts = [student.user.first_name, student.surname or "", student.user.last_name]
    return " ".join(p.strip() for p in parts if p and p.strip()) or f"Student ID: {student.id}"


# ==========================================
# SERIALIZERS
# ==========================================

class FeeStructureSerializer(serializers.ModelSerializer):
    classroom_name = serializers.CharField(source="classroom.name", read_only=True)
    total_billed = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    accounts_count = serializers.SerializerMethodField()
    students_in_class = serializers.SerializerMethodField()

    class Meta:
        model = FeeStructure
        fields = [
            "id", "classroom", "classroom_name", "term",
            "tuition_fee", "activity_fee", "lunch_fee", "transport_fee",
            "due_date", "total_billed", "accounts_count", "students_in_class",
        ]
        validators = []  # duplicates are checked in validate() with one clear message

    def get_accounts_count(self, obj):
        return obj.student_accounts.count()

    def get_students_in_class(self, obj):
        return obj.classroom.student_profiles.count()

    def validate_term(self, value):
        """Terms must look like 'Term 1 2026' so parent filters and reports always match."""
        match = TERM_RE.match(" ".join(value.split()))
        if not match:
            raise serializers.ValidationError("Use the format 'Term 1 2026' (Term 1, 2 or 3, then the year).")
        return f"Term {match.group(1)} {match.group(2)}"

    def validate(self, attrs):
        for field in ("tuition_fee", "activity_fee", "lunch_fee", "transport_fee"):
            if attrs.get(field) is not None and attrs[field] < 0:
                raise serializers.ValidationError({field: ["Amount cannot be negative."]})

        classroom = attrs.get("classroom", getattr(self.instance, "classroom", None))
        term = attrs.get("term", getattr(self.instance, "term", None))
        duplicates = FeeStructure.objects.filter(classroom=classroom, term__iexact=term)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                "A fee structure for this class and term already exists."
            )
        return attrs


class FeeAccountSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    admission_number = serializers.CharField(source="student.admission_number", read_only=True)
    classroom_name = serializers.CharField(
        source="student.classroom.name", read_only=True, default=""
    )
    term = serializers.CharField(source="fee_structure.term", read_only=True)
    due_date = serializers.DateField(source="fee_structure.due_date", read_only=True)
    total_payable = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total_paid = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = StudentFeeAccount
        fields = [
            "id", "student", "fee_structure",
            "student_name", "admission_number", "classroom_name", "term", "due_date",
            "arrears_carried_forward", "discount_or_bursary",
            "total_payable", "total_paid", "balance",
        ]
        validators = []

    def get_student_name(self, obj):
        return _student_full_name(obj.student)

    def validate(self, attrs):
        # 1. No negative amounts.
        for field in ("arrears_carried_forward", "discount_or_bursary"):
            if attrs.get(field) is not None and attrs[field] < 0:
                raise serializers.ValidationError({field: ["Amount cannot be negative."]})

        # 2. A bursary can never exceed what is billed plus arrears.
        structure = attrs.get("fee_structure", getattr(self.instance, "fee_structure", None))
        arrears = attrs.get(
            "arrears_carried_forward", getattr(self.instance, "arrears_carried_forward", 0)
        ) or 0
        discount = attrs.get(
            "discount_or_bursary", getattr(self.instance, "discount_or_bursary", 0)
        ) or 0
        if structure and discount > structure.total_billed + arrears:
            raise serializers.ValidationError(
                {"discount_or_bursary": ["Bursary cannot be more than the amount billed plus arrears."]}
            )

        # 3. One account per student per structure.
        if self.instance is None:
            exists = StudentFeeAccount.objects.filter(
                student=attrs["student"], fee_structure=attrs["fee_structure"]
            ).exists()
            if exists:
                raise serializers.ValidationError(
                    "This student already has an account for that fee structure."
                )
        return attrs

    def update(self, instance, validated_data):
        # Only the adjustments can change; the student and structure are fixed.
        validated_data.pop("student", None)
        validated_data.pop("fee_structure", None)
        return super().update(instance, validated_data)


# ==========================================
# FEE STRUCTURES
# ==========================================

class FeeStructureListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/admin/fees/structures/   (filters: ?term=  ?classroom=<id>)"""
    serializer_class = FeeStructureSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        qs = FeeStructure.objects.select_related("classroom")
        p = self.request.query_params
        if p.get("term"):
            qs = qs.filter(term__iexact=p["term"].strip())
        if p.get("classroom"):
            qs = qs.filter(classroom_id=p["classroom"])
        return qs.order_by("-created_at", "classroom__name")


class FeeStructureDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/admin/fees/structures/<id>/"""
    queryset = FeeStructure.objects.select_related("classroom")
    serializer_class = FeeStructureSerializer
    permission_classes = [IsAdminUser]

    def destroy(self, request, *args, **kwargs):
        structure = self.get_object()
        accounts = structure.student_accounts.all()

        # Never delete money records: block if any payment was made on this structure.
        if FeePayment.objects.filter(fee_account__in=accounts).exists():
            return Response(
                {"detail": "Payments were already recorded on this fee structure, so it cannot be deleted."},
                status=status.HTTP_409_CONFLICT,
            )

        with transaction.atomic():
            accounts.delete()  # accounts without payments are safe to remove
            structure.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class FeeStructureGenerateAccountsView(APIView):
    """
    POST /api/admin/fees/structures/<id>/generate-accounts/
    Creates a fee account for every student in the structure's class that does not
    have one yet. Safe to run again after new students join the class.
    """
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        structure = get_object_or_404(FeeStructure.objects.select_related("classroom"), pk=pk)
        students = list(StudentProfile.objects.filter(classroom=structure.classroom))
        existing = set(
            StudentFeeAccount.objects.filter(fee_structure=structure)
            .values_list("student_id", flat=True)
        )
        new_accounts = [
            StudentFeeAccount(student=s, fee_structure=structure)
            for s in students
            if s.id not in existing
        ]
        with transaction.atomic():
            StudentFeeAccount.objects.bulk_create(new_accounts)

        return Response(
            {
                "created": len(new_accounts),
                "already_existing": len(students) - len(new_accounts),
                "total_students": len(students),
            },
            status=status.HTTP_200_OK,
        )


# ==========================================
# STUDENT FEE ACCOUNTS
# ==========================================

class FeeAccountListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/admin/fees/accounts/   (filters: ?term=  ?student=<id>  ?classroom=<id>)"""
    serializer_class = FeeAccountSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        qs = StudentFeeAccount.objects.select_related(
            "student__user", "student__classroom", "fee_structure"
        ).prefetch_related("payments")  # total_paid/balance read payments per account
        p = self.request.query_params
        if p.get("term"):
            qs = qs.filter(fee_structure__term__iexact=p["term"].strip())
        if p.get("student"):
            qs = qs.filter(student_id=p["student"])
        if p.get("classroom"):
            qs = qs.filter(student__classroom_id=p["classroom"])
        return qs.order_by("student__admission_number", "-id")


class FeeAccountDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/admin/fees/accounts/<id>/  (PATCH: arrears and bursary only)"""
    queryset = StudentFeeAccount.objects.select_related(
        "student__user", "student__classroom", "fee_structure"
    )
    serializer_class = FeeAccountSerializer
    permission_classes = [IsAdminUser]

    def destroy(self, request, *args, **kwargs):
        account = self.get_object()
        if account.payments.exists():
            return Response(
                {"detail": "This account already has payments recorded, so it cannot be removed."},
                status=status.HTTP_409_CONFLICT,
            )
        account.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ==========================================
# MANUAL PAYMENT RECORDING (cash, bank slip, M-Pesa statement)
# ==========================================

class RecordFeePaymentView(APIView):
    """
    POST /api/admin/fees/payments/record/
    { "fee_account": 3, "amount": "5000", "method": "CASH|BANK|MPESA",
      "reference_code": "optional receipt/slip/M-Pesa code", "payer_phone": "optional" }
    The payment is saved as COMPLETED immediately and the parent is notified on WhatsApp.
    """
    permission_classes = [IsAdminUser]
    METHODS = {"CASH", "BANK", "MPESA"}

    def post(self, request):
        try:
            account_id = int(request.data.get("fee_account"))
        except (TypeError, ValueError):
            return Response(
                {"fee_account": ["Choose a student fee account."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            amount = Decimal(str(request.data.get("amount"))).quantize(Decimal("0.01"))
        except (InvalidOperation, TypeError, ValueError):
            return Response(
                {"amount": ["Enter a valid amount."]}, status=status.HTTP_400_BAD_REQUEST
            )
        if amount <= Decimal("0.00"):
            return Response(
                {"amount": ["Amount must be greater than zero."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        method = str(request.data.get("method") or "CASH").upper()
        if method not in self.METHODS:
            return Response(
                {"method": ["Choose cash, bank or M-Pesa."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reference = str(request.data.get("reference_code") or "").strip().upper()
        if not reference:
            reference = f"{method}-{uuid.uuid4().hex[:10].upper()}"

        with transaction.atomic():
            # Lock the account so two clerks cannot overpay it at the same moment.
            account = get_object_or_404(
                StudentFeeAccount.objects.select_for_update(of=("self",)),
                pk=account_id,
            )
            balance = account.balance

            if balance <= Decimal("0.00"):
                return Response(
                    {"detail": "This account is fully paid. There is no balance to record against."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if amount > balance:
                return Response(
                    {"amount": [f"Amount exceeds the outstanding balance of KES {balance:,.2f}."]},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if FeePayment.objects.filter(reference_code=reference).exists():
                return Response(
                    {"reference_code": ["This reference has already been recorded."]},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            payment = FeePayment.objects.create(
                fee_account=account,
                amount=amount,
                method=method,
                reference_code=reference,
                payer_phone=str(request.data.get("payer_phone") or "").strip(),
                status="COMPLETED",
            )

        # WhatsApp confirmation (never allowed to break the recording itself).
        try:
            
            notify_payment_completed(payment)
        except Exception:  # noqa: BLE001
            logger.exception("Could not send payment confirmation for payment %s", payment.pk)

        account.refresh_from_db()
        return Response(
            {
                "payment": AdminFeePaymentSerializer(payment).data,
                "balance": f"{account.balance:.2f}",
            },
            status=status.HTTP_201_CREATED,
        )