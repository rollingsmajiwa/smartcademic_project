import re
from decimal import Decimal
from rest_framework import serializers

from admin_app.models import (
    FeePayment,
    ParentProfile,
    StudentFeeAccount,
    StudentProfile,
)
from student_app.models import AssignmentSubmission, ExamSubmission
from teachers_app.models import StudentMark


def normalize_phone_number(raw_phone):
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


class ParentStudentMarkSerializer(serializers.ModelSerializer):
    subject_code = serializers.CharField(source="subject", read_only=True)
    subject = serializers.CharField(source="get_subject_display", read_only=True)

    class Meta:
        model = StudentMark
        fields = [
            "id",
            "subject_code",
            "subject",
            "marks",
            "term",
            "year",
            "exam_type",
            "class_name",
            "updated_at",
        ]


class ParentFeePaymentSerializer(serializers.ModelSerializer):
    method_display = serializers.CharField(source="get_method_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = FeePayment
        fields = [
            "id",
            "amount",
            "method",
            "method_display",
            "reference_code",
            "payer_phone",
            "status",
            "status_display",
            "paid_at",
        ]


class ParentStudentFeeAccountSerializer(serializers.ModelSerializer):
    term = serializers.CharField(source="fee_structure.term", read_only=True)
    classroom_name = serializers.CharField(source="fee_structure.classroom.name", read_only=True)
    due_date = serializers.DateField(source="fee_structure.due_date", read_only=True)
    tuition_fee = serializers.DecimalField(
        source="fee_structure.tuition_fee", max_digits=10, decimal_places=2, read_only=True
    )
    activity_fee = serializers.DecimalField(
        source="fee_structure.activity_fee", max_digits=10, decimal_places=2, read_only=True
    )
    lunch_fee = serializers.DecimalField(
        source="fee_structure.lunch_fee", max_digits=10, decimal_places=2, read_only=True
    )
    transport_fee = serializers.DecimalField(
        source="fee_structure.transport_fee", max_digits=10, decimal_places=2, read_only=True
    )
    total_billed = serializers.DecimalField(
        source="fee_structure.total_billed", max_digits=10, decimal_places=2, read_only=True
    )
    total_payable = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_paid = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    balance = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    payments = ParentFeePaymentSerializer(many=True, read_only=True)

    class Meta:
        model = StudentFeeAccount
        fields = [
            "id",
            "term",
            "classroom_name",
            "due_date",
            "tuition_fee",
            "activity_fee",
            "lunch_fee",
            "transport_fee",
            "total_billed",
            "arrears_carried_forward",
            "discount_or_bursary",
            "total_payable",
            "total_paid",
            "balance",
            "payments",
            "updated_at",
        ]


class ParentChildSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    classroom_name = serializers.SerializerMethodField()
    fee_accounts = ParentStudentFeeAccountSerializer(many=True, read_only=True)
    current_fee_balance = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = [
            "id",
            "user_id",
            "username",
            "full_name",
            "admission_number",
            "classroom_name",
            "gender",
            "current_fee_balance",
            "fee_accounts",
        ]

    def get_full_name(self, obj):
        parts = [obj.user.first_name, obj.surname, obj.user.last_name]
        name = " ".join(part.strip() for part in parts if part and part.strip())
        return name or obj.user.username

    def get_classroom_name(self, obj):
        return obj.classroom.name if obj.classroom else None

    def get_current_fee_balance(self, obj):
        latest_account = obj.fee_accounts.first()
        if latest_account:
            return latest_account.balance
        return Decimal("0.00")


class ParentAssignmentSubmissionSerializer(serializers.ModelSerializer):
    assignment_title = serializers.CharField(source="assignment.title", read_only=True)
    feedback = serializers.CharField(source="grade_description", read_only=True, allow_null=True)

    class Meta:
        model = AssignmentSubmission
        fields = [
            "id",
            "assignment_id",
            "assignment_title",
            "submitted_at",
            "grade",
            "feedback",
        ]


class ParentExamSubmissionSerializer(serializers.ModelSerializer):
    exam_title = serializers.CharField(source="exam.title", read_only=True)
    feedback = serializers.CharField(source="grade_description", read_only=True, allow_null=True)

    class Meta:
        model = ExamSubmission
        fields = [
            "id",
            "exam_id",
            "exam_title",
            "submitted_at",
            "score",
            "status",
            "feedback",
        ]


class ParentProfileDetailSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(required=False, allow_blank=True)
    phone_number = serializers.CharField(required=False, allow_blank=True)
    children = ParentChildSerializer(many=True, read_only=True)

    class Meta:
        model = ParentProfile
        fields = [
            "id",
            "username",
            "email",
            "full_name",
            "phone_number",
            "children",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["full_name"] = instance.user.get_full_name().strip() or instance.user.username
        return data

    def validate_phone_number(self, value):
        return normalize_phone_number(value)

    def update(self, instance, validated_data):
        full_name = validated_data.pop("full_name", None)
        if full_name is not None:
            cleaned = " ".join(full_name.strip().split())
            parts = cleaned.split(" ", 1)
            instance.user.first_name = parts[0] if parts and parts[0] else ""
            instance.user.last_name = parts[1] if len(parts) > 1 else ""
            instance.user.save(update_fields=["first_name", "last_name"])

        if "phone_number" in validated_data:
            instance.phone_number = normalize_phone_number(validated_data["phone_number"])

        return super().update(instance, validated_data)