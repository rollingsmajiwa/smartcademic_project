import math
import uuid
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in meters between two WGS84 coordinates."""
    earth_radius_m = 6_371_000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return earth_radius_m * c


class SchoolGeofence(models.Model):
    """Defines the school campus center and allowed geofence radius for attendance."""

    name = models.CharField(max_length=120, default="Main School Campus")
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(Decimal("-90.0")), MaxValueValidator(Decimal("90.0"))],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(Decimal("-180.0")), MaxValueValidator(Decimal("180.0"))],
    )
    radius_meters = models.PositiveIntegerField(
        default=150,
        validators=[MinValueValidator(15), MaxValueValidator(5000)],
    )
    max_accuracy_meters = models.PositiveIntegerField(
        default=100,
        validators=[MinValueValidator(5), MaxValueValidator(2000)],
        help_text="Reject GPS readings with accuracy worse than this threshold in meters.",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_active", "-id"]

    def __str__(self):
        return f"{self.name} ({self.radius_meters}m)"


class SchoolWorker(models.Model):
    """Represents a school-paid BoM teacher or support worker."""

    class Category(models.TextChoices):
        BOM_TEACHER = "BoM Teacher", "BoM Teacher"
        COOK = "Cook", "Cook"
        GROUNDSMAN = "Groundsman", "Groundsman"
        WATCHMAN = "Watchman / Security", "Watchman / Security"
        CLEANER = "Cleaner", "Cleaner"
        DRIVER = "Driver", "Driver"
        SUPPORT = "Support Staff", "Support Staff"

    class EmploymentType(models.TextChoices):
        BOM = "BoM", "BoM"
        CONTRACT = "Contract", "Contract"
        CASUAL = "Casual", "Casual"

    class Status(models.TextChoices):
        ACTIVE = "Active", "Active"
        ON_LEAVE = "On Leave", "On Leave"
        INACTIVE = "Inactive", "Inactive"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="school_worker_profile",
    )
    staff_no = models.CharField(max_length=40, unique=True)
    full_name = models.CharField(max_length=150)
    category = models.CharField(
        max_length=40,
        choices=Category.choices,
        default=Category.GROUNDSMAN,
    )
    role = models.CharField(max_length=100, blank=True)
    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices,
        default=EmploymentType.CONTRACT,
    )
    phone_number = models.CharField(max_length=30, blank=True)
    duty_area = models.CharField(max_length=120, blank=True)
    monthly_pay = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    date_joined = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["staff_no", "full_name"]
        indexes = [
            models.Index(fields=["category", "status"]),
        ]

    def save(self, *args, **kwargs):
        if not self.role:
            self.role = self.category
        if not self.employment_type:
            self.employment_type = (
                self.EmploymentType.BOM
                if self.category == self.Category.BOM_TEACHER
                else self.EmploymentType.CONTRACT
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.staff_no} - {self.full_name} ({self.category})"


class WorkerInviteToken(models.Model):
    """Single-use expiring token issued by an admin so a worker can activate login."""

    worker = models.ForeignKey(
        SchoolWorker,
        on_delete=models.CASCADE,
        related_name="invite_tokens",
    )
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @classmethod
    def issue_for_worker(cls, worker: SchoolWorker, hours_valid: int = 72):
        return cls.objects.create(
            worker=worker,
            expires_at=timezone.now() + timedelta(hours=hours_valid),
        )

    @property
    def is_valid(self) -> bool:
        return self.used_at is None and timezone.now() < self.expires_at

    def __str__(self):
        return f"Invite for {self.worker.staff_no} ({'used' if self.used_at else 'unused'})"


class WorkerAttendanceLog(models.Model):
    """Daily geofenced check-in and check-out log per worker."""

    class VerificationStatus(models.TextChoices):
        VERIFIED = "VERIFIED", "Verified (Inside Geofence)"
        OUT_OF_BOUNDS = "OUT_OF_BOUNDS", "Flagged (Outside Geofence)"
        MANUAL_OVERRIDE = "MANUAL_OVERRIDE", "Admin Override"

    worker = models.ForeignKey(
        SchoolWorker,
        on_delete=models.CASCADE,
        related_name="attendance_logs",
    )
    geofence = models.ForeignKey(
        SchoolGeofence,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attendance_logs",
    )
    work_date = models.DateField(default=timezone.localdate)

    check_in_at = models.DateTimeField(null=True, blank=True)
    check_in_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    check_in_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    check_in_accuracy_m = models.FloatField(null=True, blank=True)
    check_in_distance_m = models.FloatField(null=True, blank=True)
    check_in_inside_geofence = models.BooleanField(default=False)

    check_out_at = models.DateTimeField(null=True, blank=True)
    check_out_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    check_out_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    check_out_accuracy_m = models.FloatField(null=True, blank=True)
    check_out_distance_m = models.FloatField(null=True, blank=True)
    check_out_inside_geofence = models.BooleanField(default=False)

    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.VERIFIED,
    )
    notes = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-work_date", "-check_in_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["worker", "work_date"],
                name="unique_worker_daily_attendance",
            )
        ]

    @property
    def hours_worked(self) -> float | None:
        if self.check_in_at and self.check_out_at and self.check_out_at > self.check_in_at:
            seconds = (self.check_out_at - self.check_in_at).total_seconds()
            return round(seconds / 3600.0, 2)
        return None

    def __str__(self):
        return f"{self.worker.staff_no} - {self.work_date}"


class WorkerPayment(models.Model):
    """Audit ledger for salary and wage payouts recorded by school administration."""

    class PaymentMethod(models.TextChoices):
        MPESA = "M-Pesa", "M-Pesa"
        BANK = "Bank Transfer", "Bank Transfer"
        CASH = "Cash", "Cash"

    class PaymentStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    worker = models.ForeignKey(
        SchoolWorker,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("1.00"))],
    )
    pay_period = models.CharField(max_length=20)
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.MPESA,
    )
    status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.COMPLETED,
    )
    checkout_request_id = models.CharField(max_length=100, blank=True, db_index=True)
    mpesa_receipt = models.CharField(max_length=64, blank=True)
    result_desc = models.CharField(max_length=255, blank=True)
    reference_code = models.CharField(max_length=64, unique=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    paid_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_worker_payments",
    )
    paid_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-paid_at", "-id"]

    def save(self, *args, **kwargs):
        if not self.reference_code:
            self.reference_code = f"WRK-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_code} - {self.worker.full_name} (KES {self.amount})"


class BomTeacherPayment(models.Model):
    """Payroll ledger specifically for BoM teachers (excluding government/TSC teachers)."""

    class PaymentMethod(models.TextChoices):
        MPESA = "M-Pesa", "M-Pesa"
        BANK = "Bank Transfer", "Bank Transfer"
        CASH = "Cash", "Cash"

    teacher = models.ForeignKey(
        "admin_app.TeacherProfile",
        on_delete=models.CASCADE,
        related_name="bom_payments",
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("1.00"))],
    )
    pay_period = models.CharField(max_length=20)
    compensation_type = models.CharField(max_length=16, default="BoM")
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.MPESA,
    )
    reference_code = models.CharField(max_length=64, unique=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    paid_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_bom_teacher_payments",
    )
    paid_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-paid_at", "-id"]

    def save(self, *args, **kwargs):
        if not self.reference_code:
            self.reference_code = f"BOM-{uuid.uuid4().hex[:8].upper()}"
        self.compensation_type = "BoM"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_code} - Teacher #{self.teacher_id} (KES {self.amount})"