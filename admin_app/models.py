"""
admin_app/models.py
"""
from decimal import Decimal
import re

from django.contrib.auth.models import User
from django.db import models
from django.db.models import Sum
from django.utils import timezone
from django.conf import settings



class SchoolBudget(models.Model):
    """Academic year and term budget envelope with opening balance."""

    class Term(models.TextChoices):
        TERM_1 = "T1", "Term 1"
        TERM_2 = "T2", "Term 2"
        TERM_3 = "T3", "Term 3"
        ANNUAL = "ANNUAL", "Full Year"

    name = models.CharField(max_length=120)
    academic_year = models.PositiveIntegerField(default=2026)
    term = models.CharField(
        max_length=12, choices=Term.choices, default=Term.TERM_1
    )
    period_label = models.CharField(max_length=40, unique=True)
    opening_balance = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    notes = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_budgets",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-academic_year", "-term", "-is_active", "-id"]

    def save(self, *args, **kwargs):
        if not self.period_label:
            self.period_label = f"{self.academic_year}-{self.term}"
        if not self.name:
            term_display = dict(self.Term.choices).get(self.term, self.term)
            self.name = f"{term_display} {self.academic_year} Budget"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.period_label})"


class BudgetAllocation(models.Model):
    """
    Specific resource or line item budgeted under a general category
    (e.g. 'Maize & Beans' or 'Cooking Oil' under MEALS, or 'Electricity (KPLC)' under UTILITIES).
    """

    class Category(models.TextChoices):
        MEALS = "MEALS", "Meals & Kitchen"
        UTILITIES = "UTILITIES", "Bills & Utilities"
        PAYROLL = "PAYROLL", "Staff & Payroll"
        ACADEMICS = "ACADEMICS", "Teaching & Learning"
        MAINTENANCE = "MAINTENANCE", "Maintenance & Operations"
        OTHER = "OTHER", "General & Contingency"

    budget = models.ForeignKey(
        SchoolBudget,
        on_delete=models.CASCADE,
        related_name="allocations",
    )
    category = models.CharField(
        max_length=24, choices=Category.choices, default=Category.MEALS
    )
    title = models.CharField(max_length=120)
    unit_label = models.CharField(max_length=32, default="units")  # e.g. bags, litres, kWh, units
    budgeted_quantity = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    unit_price = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    allocated_amount = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "title"]
        unique_together = ("budget", "category", "title")

    def save(self, *args, **kwargs):
        qty = Decimal(str(self.budgeted_quantity or "0.00"))
        price = Decimal(str(self.unit_price or "0.00"))
        if qty > Decimal("0.00") and price > Decimal("0.00"):
            self.allocated_amount = (qty * price).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} [{self.get_category_display()}]: KES {self.allocated_amount}"


class SchoolExpense(models.Model):
    """
    Actual itemized expenditure showing exact resource/bill, quantity, unit,
    unit price, and total amount used.
    """

    class PaymentMethod(models.TextChoices):
        MPESA = "M-Pesa", "M-Pesa"
        BANK_TRANSFER = "Bank Transfer", "Bank Transfer"
        CASH = "Cash", "Cash"

    class Status(models.TextChoices):
        RECORDED = "RECORDED", "Recorded"
        VOIDED = "VOIDED", "Voided"

    budget = models.ForeignKey(
        SchoolBudget,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    allocation = models.ForeignKey(
        BudgetAllocation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    category = models.CharField(
        max_length=24,
        choices=BudgetAllocation.Category.choices,
        default=BudgetAllocation.Category.MEALS,
    )
    resource_name = models.CharField(max_length=140, blank=True, default="")
    payee = models.CharField(max_length=160)
    description = models.CharField(max_length=255, blank=True, default="")
    quantity = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("1.00")
    )
    unit_label = models.CharField(max_length=32, default="units")
    unit_price = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    expense_date = models.DateField(default=timezone.localdate)
    payment_method = models.CharField(
        max_length=24,
        choices=PaymentMethod.choices,
        default=PaymentMethod.MPESA,
    )
    reference_code = models.CharField(max_length=80, blank=True, default="")
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.RECORDED,
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_school_expenses",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-expense_date", "-id"]

    def save(self, *args, **kwargs):
        qty = Decimal(str(self.quantity or "0.00"))
        price = Decimal(str(self.unit_price or "0.00"))
        amt = Decimal(str(self.amount or "0.00"))

        if qty > Decimal("0.00") and price > Decimal("0.00"):
            self.amount = (qty * price).quantize(Decimal("0.01"))
        elif amt > Decimal("0.00") and qty > Decimal("0.00") and price == Decimal("0.00"):
            self.unit_price = (amt / qty).quantize(Decimal("0.01"))

        if not self.resource_name and self.description:
            self.resource_name = self.description[:140]
        if not self.description and self.resource_name:
            self.description = self.resource_name[:255]

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.resource_name or self.payee} - KES {self.amount} ({self.expense_date})"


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