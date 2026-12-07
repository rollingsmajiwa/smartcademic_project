from decimal import Decimal
from rest_framework import serializers

from .models import (
    BomTeacherPayment,
    SchoolGeofence,
    SchoolWorker,
    WorkerAttendanceLog,
    WorkerPayment,
)


def _format_teacher_name(teacher):
    if not teacher:
        return ""
    user = getattr(teacher, "user", None)
    parts = [
        getattr(teacher, "first_name", "") or getattr(user, "first_name", ""),
        getattr(teacher, "surname", ""),
        getattr(teacher, "last_name", "") or getattr(user, "last_name", ""),
    ]
    full_name = " ".join(p.strip() for p in parts if p and p.strip()).strip()
    if full_name:
        return full_name
    return (
        getattr(teacher, "full_name", "")
        or getattr(teacher, "username", "")
        or getattr(user, "username", "")
        or f"Teacher #{teacher.pk}"
    )


class SchoolGeofenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolGeofence
        fields = [
            "id",
            "name",
            "latitude",
            "longitude",
            "radius_meters",
            "max_accuracy_meters",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_latitude(self, value):
        if value < Decimal("-90.0") or value > Decimal("90.0"):
            raise serializers.ValidationError("Latitude must be between -90 and 90.")
        return value

    def validate_longitude(self, value):
        if value < Decimal("-180.0") or value > Decimal("180.0"):
            raise serializers.ValidationError("Longitude must be between -180 and 180.")
        return value


class SchoolWorkerSerializer(serializers.ModelSerializer):
    has_account = serializers.BooleanField(source="user_id", read_only=True)
    last_paid_at = serializers.SerializerMethodField()
    last_paid_amount = serializers.SerializerMethodField()
    invite_token = serializers.SerializerMethodField()

    class Meta:
        model = SchoolWorker
        fields = [
            "id",
            "staff_no",
            "full_name",
            "category",
            "role",
            "employment_type",
            "phone_number",
            "duty_area",
            "monthly_pay",
            "date_joined",
            "status",
            "has_account",
            "last_paid_at",
            "last_paid_amount",
            "invite_token",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "has_account",
            "last_paid_at",
            "last_paid_amount",
            "invite_token",
            "created_at",
            "updated_at",
        ]

    def get_last_paid_at(self, obj):
        latest = obj.payments.order_by("-paid_at", "-id").first()
        return latest.paid_at.isoformat() if latest and latest.paid_at else None

    def get_last_paid_amount(self, obj):
        latest = obj.payments.order_by("-paid_at", "-id").first()
        return str(latest.amount) if latest else None

    def get_invite_token(self, obj):
        token = self.context.get("invite_token")
        return str(token) if token else None

    def validate_staff_no(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("Staff number is required.")
        qs = SchoolWorker.objects.filter(staff_no__iexact=cleaned)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A worker with this staff number already exists.")
        return cleaned

    def validate_employment_type(self, value):
        allowed = dict(SchoolWorker.EmploymentType.choices)
        if value not in allowed:
            raise serializers.ValidationError("Employment type must be BoM, Contract, or Casual.")
        return value

    def validate_monthly_pay(self, value):
        if value < Decimal("0.00"):
            raise serializers.ValidationError("Monthly pay cannot be negative.")
        return value


class WorkerInviteCreateSerializer(serializers.Serializer):
    invite_token = serializers.UUIDField()
    staff_no = serializers.CharField(max_length=40)
    password = serializers.CharField(min_length=8, write_only=True)

    def validate_staff_no(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("Staff number is required.")
        return cleaned


class WorkerAttendanceLogSerializer(serializers.ModelSerializer):
    staff_no = serializers.CharField(source="worker.staff_no", read_only=True)
    worker_name = serializers.CharField(source="worker.full_name", read_only=True)
    category = serializers.CharField(source="worker.category", read_only=True)
    hours_worked = serializers.FloatField(read_only=True)

    class Meta:
        model = WorkerAttendanceLog
        fields = [
            "id",
            "worker",
            "staff_no",
            "worker_name",
            "category",
            "geofence",
            "work_date",
            "check_in_at",
            "check_in_lat",
            "check_in_lng",
            "check_in_accuracy_m",
            "check_in_distance_m",
            "check_in_inside_geofence",
            "check_out_at",
            "check_out_lat",
            "check_out_lng",
            "check_out_accuracy_m",
            "check_out_distance_m",
            "check_out_inside_geofence",
            "hours_worked",
            "verification_status",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class WorkerClockActionSerializer(serializers.Serializer):
    latitude = serializers.FloatField(min_value=-90.0, max_value=90.0)
    longitude = serializers.FloatField(min_value=-180.0, max_value=180.0)
    accuracy_meters = serializers.FloatField(min_value=0.0, required=False, allow_null=True)
    notes = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class WorkerAttendanceOverrideSerializer(serializers.Serializer):
    worker_id = serializers.IntegerField()
    work_date = serializers.DateField(required=False)
    check_in_time = serializers.TimeField(required=False, allow_null=True)
    check_out_time = serializers.TimeField(required=False, allow_null=True)
    verification_status = serializers.ChoiceField(
        choices=WorkerAttendanceLog.VerificationStatus.choices,
        required=False,
        default=WorkerAttendanceLog.VerificationStatus.MANUAL_OVERRIDE,
    )
    notes = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class WorkerPaymentSerializer(serializers.ModelSerializer):
    staff_no = serializers.CharField(source="worker.staff_no", read_only=True)
    worker_name = serializers.CharField(source="worker.full_name", read_only=True)
    category = serializers.CharField(source="worker.category", read_only=True)
    paid_by_username = serializers.CharField(source="paid_by.username", read_only=True, default="")

    class Meta:
        model = WorkerPayment
        fields = [
            "id",
            "worker",
            "staff_no",
            "worker_name",
            "category",
            "amount",
            "pay_period",
            "payment_method",
            "status",
            "checkout_request_id",
            "mpesa_receipt",
            "result_desc",
            "reference_code",
            "notes",
            "paid_by",
            "paid_by_username",
            "paid_at",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "worker",
            "staff_no",
            "worker_name",
            "category",
            "status",
            "checkout_request_id",
            "mpesa_receipt",
            "result_desc",
            "paid_by",
            "paid_by_username",
            "created_at",
        ]


class WorkerPayCreateSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("1.00"))
    pay_period = serializers.CharField(max_length=20)
    payment_method = serializers.ChoiceField(
        choices=WorkerPayment.PaymentMethod.choices,
        default=WorkerPayment.PaymentMethod.MPESA,
    )
    reference_code = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    notes = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")

    def validate_pay_period(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("Pay period is required.")
        return cleaned

    def validate_reference_code(self, value):
        cleaned = (value or "").strip().upper()
        if cleaned and WorkerPayment.objects.filter(reference_code=cleaned).exists():
            raise serializers.ValidationError("A payment with this reference code already exists.")
        return cleaned


class BomTeacherPaymentSerializer(serializers.ModelSerializer):
    teacher_id = serializers.IntegerField(source="teacher.id", read_only=True)
    teacher_name = serializers.SerializerMethodField()
    tsc_number = serializers.CharField(source="teacher.tsc_number", read_only=True, default="")
    paid_by_username = serializers.CharField(source="paid_by.username", read_only=True, default="")

    class Meta:
        model = BomTeacherPayment
        fields = [
            "id",
            "teacher",
            "teacher_id",
            "teacher_name",
            "tsc_number",
            "amount",
            "pay_period",
            "compensation_type",
            "payment_method",
            "reference_code",
            "notes",
            "paid_by",
            "paid_by_username",
            "paid_at",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "teacher",
            "teacher_id",
            "teacher_name",
            "tsc_number",
            "compensation_type",
            "paid_by",
            "paid_by_username",
            "created_at",
        ]

    def get_teacher_name(self, obj):
        return _format_teacher_name(obj.teacher)


class CreateBomTeacherPaymentSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("1.00"))
    pay_period = serializers.CharField(max_length=20)
    compensation_type = serializers.CharField(max_length=16, required=False, default="BoM")
    payment_method = serializers.ChoiceField(
        choices=BomTeacherPayment.PaymentMethod.choices,
        default=BomTeacherPayment.PaymentMethod.MPESA,
    )
    reference_code = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    notes = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")

    def validate_pay_period(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("Pay period is required.")
        return cleaned

    def validate_reference_code(self, value):
        cleaned = (value or "").strip().upper()
        if cleaned and BomTeacherPayment.objects.filter(reference_code=cleaned).exists():
            raise serializers.ValidationError("A BoM payment with this reference code already exists.")
        return cleaned