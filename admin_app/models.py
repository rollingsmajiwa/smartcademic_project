"""
admin_app/models.py
"""
from decimal import Decimal
import re

from django.contrib.auth.models import User
from django.db import models
from django.db.models import Sum
from django.utils import timezone


def normalize_phone_number(raw_phone: str | None) -> str:
    if not raw_phone:
        return ""
    digits = re.sub(r"\D", "", str(raw_phone))
    if not digits:
        return ""
    if digits.startswith("0") and len(digits) == 10:
        return "254" + digits[1:]
    if len(digits) == 9 and digits.startswith(("7", "1")):
        return "254" + digits
    return digits


class ParentProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="parent_profile",
    )
    phone_number = models.CharField(max_length=20, blank=True, db_index=True)
    children = models.ManyToManyField(
        "admin_app.StudentProfile",
        related_name="parents",
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def full_name(self) -> str:
        return self.user.get_full_name().strip() or self.user.username

    def save(self, *args, **kwargs):
        if self.phone_number:
            self.phone_number = normalize_phone_number(self.phone_number)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.full_name} (Parent)"


class Classroom(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    teacher = models.ForeignKey(
        "admin_app.TeacherProfile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="classroom",
    )

    def __str__(self):
        return self.name

    def total_students(self):
        return self.student_profiles.count()


class StudentProfile(models.Model):
    GENDER_CHOICES = [
        ("Male", "Male"),
        ("Female", "Female"),
        ("Other", "Other"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    admission_number = models.CharField(max_length=50, unique=True)
    surname = models.CharField(max_length=100, blank=True, null=True)
    classroom = models.ForeignKey(
        Classroom,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_profiles",
    )
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)
    date_admitted = models.DateField(default=timezone.now, blank=True, null=True)
    raw_password = models.CharField(max_length=128, blank=True, null=True)

    def __str__(self):
        return (
            f"{self.user.first_name} {self.surname or ''} {self.user.last_name} "
            f"({self.admission_number})"
        )


class TeacherProfile(models.Model):
    GENDER_CHOICES = [
        ("Male", "Male"),
        ("Female", "Female"),
        ("Other", "Other"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="admin_teacher_profile",
    )
    tsc_number = models.CharField(max_length=50, unique=True)
    surname = models.CharField(max_length=100, blank=True, null=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)
    date_joined = models.DateField(default=timezone.now, blank=True, null=True)
    raw_password = models.CharField(max_length=128, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return (
            f"{self.user.first_name} {self.surname or ''} {self.user.last_name} "
            f"- TSC: {self.tsc_number}"
        )


class FeeStructure(models.Model):
    """Termly fee schedule tied directly to your Classroom model."""

    classroom = models.ForeignKey(
        "Classroom",
        on_delete=models.CASCADE,
        related_name="fee_structures",
    )
    term = models.CharField(max_length=50)  # e.g., "Term 1 2026"
    tuition_fee = models.DecimalField(max_digits=10, decimal_places=2)
    activity_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lunch_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    transport_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("classroom", "term")
        ordering = ["-created_at"]

    @property
    def total_billed(self) -> Decimal:
        return (
            (self.tuition_fee or Decimal("0.00"))
            + (self.activity_fee or Decimal("0.00"))
            + (self.lunch_fee or Decimal("0.00"))
            + (self.transport_fee or Decimal("0.00"))
        )

    def __str__(self):
        return f"{self.classroom.name} - {self.term} (KES {self.total_billed:,.2f})"


class StudentFeeAccount(models.Model):
    """Tracks a specific StudentProfile's fee obligation for a term."""

    student = models.ForeignKey(
        "admin_app.StudentProfile",
        on_delete=models.CASCADE,
        related_name="fee_accounts",
    )
    fee_structure = models.ForeignKey(
        FeeStructure,
        on_delete=models.PROTECT,
        related_name="student_accounts",
    )
    arrears_carried_forward = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_or_bursary = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("student", "fee_structure")
        ordering = ["-fee_structure__created_at"]

    @property
    def total_payable(self) -> Decimal:
        billed = self.fee_structure.total_billed if self.fee_structure else Decimal("0.00")
        arrears = self.arrears_carried_forward or Decimal("0.00")
        discount = self.discount_or_bursary or Decimal("0.00")
        return billed + arrears - discount

    @property
    def total_paid(self) -> Decimal:
        total = self.payments.filter(status="COMPLETED").aggregate(
            total=Sum("amount")
        )["total"]
        return total or Decimal("0.00")

    @property
    def balance(self) -> Decimal:
        return self.total_payable - self.total_paid

    def __str__(self):
        return f"{self.student} - {self.fee_structure.term} (Bal: KES {self.balance:,.2f})"


class FeePayment(models.Model):
    """Records M-Pesa, bank, or cash payments against a student's fee account."""

    PAYMENT_METHODS = [
        ("MPESA", "M-Pesa"),
        ("BANK", "Bank Transfer / Slip"),
        ("CASH", "Cash / Cheque"),
    ]
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
    ]

    fee_account = models.ForeignKey(
        StudentFeeAccount,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default="MPESA")
    reference_code = models.CharField(max_length=50, unique=True)
    payer_phone = models.CharField(max_length=20, blank=True)
    checkout_request_id = models.CharField(max_length=100, blank=True, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="COMPLETED")
    paid_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-paid_at"]

    def save(self, *args, **kwargs):
        if self.payer_phone:
            self.payer_phone = normalize_phone_number(self.payer_phone)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_code} - KES {self.amount:,.2f}"


class MpesaCallbackLog(models.Model):
    """
    Raw record of every M-Pesa result we receive (a Safaricom callback or our own
    status check). Used to reconcile payments and to investigate disputes.
    Written by the system only; viewable (read-only) in the Django admin.
    """

    SOURCE_CHOICES = [
        ("callback", "Safaricom callback"),
        ("status_query", "Status query"),
    ]

    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default="callback")
    checkout_request_id = models.CharField(max_length=100, blank=True, db_index=True)
    merchant_request_id = models.CharField(max_length=100, blank=True)
    result_code = models.IntegerField(null=True, blank=True)
    result_desc = models.CharField(max_length=255, blank=True)
    mpesa_receipt = models.CharField(max_length=50, blank=True)
    payload = models.JSONField(default=dict)
    # received | completed | failed | duplicate | receipt_backfilled
    # | unknown_checkout | rejected | error
    outcome = models.CharField(max_length=30, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        return f"{self.received_at:%Y-%m-%d %H:%M} {self.checkout_request_id} -> {self.outcome}"