from rest_framework import serializers
from django.contrib.auth.models import User

from .models import (
    Classroom,
    StudentProfile,
    TeacherProfile,
    FeePayment,
    StudentFeeAccount,
)
from student_app.models import (
    Assignment_post,
    Exam_post,
    AssignmentSubmission,
    ExamSubmission,
)
from teachers_app.models import TeacherAttendance
from decimal import Decimal
from .models import BudgetAllocation, SchoolBudget, SchoolExpense

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction


User = get_user_model()


class BudgetAllocationSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(
        source="get_category_display", read_only=True
    )
    spent_amount = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True, default=Decimal("0.00")
    )
    spent_quantity = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True, default=Decimal("0.00")
    )
    remaining_amount = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True, default=Decimal("0.00")
    )
    remaining_quantity = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True, default=Decimal("0.00")
    )
    utilization_pct = serializers.FloatField(read_only=True, default=0.0)
    status_label = serializers.CharField(read_only=True, default="On Track")

    class Meta:
        model = BudgetAllocation
        fields = [
            "id",
            "budget",
            "category",
            "category_display",
            "title",
            "unit_label",
            "budgeted_quantity",
            "unit_price",
            "allocated_amount",
            "spent_amount",
            "spent_quantity",
            "remaining_amount",
            "remaining_quantity",
            "utilization_pct",
            "status_label",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]


class SchoolBudgetSerializer(serializers.ModelSerializer):
    term_display = serializers.CharField(source="get_term_display", read_only=True)
    allocations = BudgetAllocationSerializer(many=True, read_only=True)

    class Meta:
        model = SchoolBudget
        fields = [
            "id",
            "name",
            "academic_year",
            "term",
            "term_display",
            "period_label",
            "opening_balance",
            "notes",
            "is_active",
            "allocations",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class SchoolExpenseSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(
        source="get_category_display", read_only=True
    )
    recorded_by_name = serializers.SerializerMethodField()

    class Meta:
        model = SchoolExpense
        fields = [
            "id",
            "budget",
            "allocation",
            "category",
            "category_display",
            "resource_name",
            "payee",
            "description",
            "quantity",
            "unit_label",
            "unit_price",
            "amount",
            "expense_date",
            "payment_method",
            "reference_code",
            "status",
            "recorded_by",
            "recorded_by_name",
            "created_at",
        ]
        read_only_fields = ["id", "recorded_by", "recorded_by_name", "created_at"]

    def get_recorded_by_name(self, obj):
        user = obj.recorded_by
        if not user:
            return ""
        full = f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip()
        return full or getattr(user, "username", "")

    def validate(self, attrs):
        qty = Decimal(str(attrs.get("quantity") if attrs.get("quantity") is not None else "0.00"))
        price = Decimal(str(attrs.get("unit_price") if attrs.get("unit_price") is not None else "0.00"))
        amount = Decimal(str(attrs.get("amount") if attrs.get("amount") is not None else "0.00"))

        if qty <= Decimal("0.00"):
            raise serializers.ValidationError({"quantity": "Quantity must be greater than zero."})

        if qty > Decimal("0.00") and price > Decimal("0.00"):
            attrs["amount"] = (qty * price).quantize(Decimal("0.01"))
        elif amount > Decimal("0.00"):
            attrs["unit_price"] = (amount / qty).quantize(Decimal("0.01"))
        else:
            raise serializers.ValidationError(
                {"amount": "Provide either unit price or total amount greater than zero."}
            )

        if not (attrs.get("resource_name") or "").strip() and (attrs.get("description") or "").strip():
            attrs["resource_name"] = attrs["description"].strip()[:140]
        if not (attrs.get("description") or "").strip() and (attrs.get("resource_name") or "").strip():
            attrs["description"] = attrs["resource_name"].strip()[:255]

        return attrs


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']


class ClassroomSerializer(serializers.ModelSerializer):
    total_students = serializers.SerializerMethodField()

    class Meta:
        model = Classroom
        fields = '__all__'

    def get_total_students(self, obj):
        return obj.total_students()


class StudentProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    first_name = serializers.CharField(source='user.first_name', required=False, allow_blank=True)
    last_name = serializers.CharField(source='user.last_name', required=False, allow_blank=True)
    username = serializers.CharField(source='user.username', read_only=True)
    classroom_name = serializers.CharField(source='classroom.name', read_only=True, default='Unassigned')

    class Meta:
        model = StudentProfile
        fields = [
            'id', 'user', 'admission_number', 'first_name', 'surname',
            'last_name', 'username', 'gender', 'date_admitted',
            'classroom', 'classroom_name', 'raw_password',
        ]
        extra_kwargs = {
            # Disable the default unique validator; validate_admission_number handles updates correctly.
            'admission_number': {'validators': []},
        }

    def validate_admission_number(self, value):
        instance = getattr(self, 'instance', None)
        qs = StudentProfile.objects.filter(admission_number=value)
        if instance:
            qs = qs.exclude(pk=instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A student profile with this admission number already exists.")
        return value

    def create(self, validated_data):
        user_data = validated_data.pop('user', {})
        first_name = user_data.get('first_name', '')
        last_name = user_data.get('last_name', '')

        username = first_name.strip() if first_name else 'student'
        password = validated_data.get('raw_password', 'password123')

        user = User.objects.create_user(
            username=username,
            first_name=first_name,
            last_name=last_name,
            password=password,
        )
        return StudentProfile.objects.create(user=user, **validated_data)

    def update(self, instance, validated_data):
        user_data = validated_data.pop('user', {})
        user = instance.user

        if 'first_name' in user_data:
            user.first_name = user_data['first_name']
            user.username = user_data['first_name']
        if 'last_name' in user_data:
            user.last_name = user_data['last_name']

        raw_pwd = validated_data.get('raw_password')
        if raw_pwd:
            user.set_password(raw_pwd)
        user.save()

        return super().update(instance, validated_data)




class TeacherProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    first_name = serializers.CharField(
        source="user.first_name", required=False, allow_blank=True
    )
    last_name = serializers.CharField(
        source="user.last_name", required=False, allow_blank=True
    )
    email = serializers.EmailField(
        source="user.email", required=False, allow_blank=True
    )
    username = serializers.CharField(source="user.username", read_only=True)
    date_joined = serializers.DateField(
        input_formats=["%Y-%m-%d", "%d/%m/%Y"],
        required=False,
        allow_null=True,
    )

    class Meta:
        model = TeacherProfile
        fields = [
            "id",
            "user",
            "tsc_number",
            "first_name",
            "surname",
            "last_name",
            "username",
            "email",
            "gender",
            "date_joined",
            "department",
            "raw_password",
        ]
        extra_kwargs = {
            "tsc_number": {"validators": []},
        }

    def validate_tsc_number(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("TSC number is required.")
        instance = getattr(self, "instance", None)
        qs = TeacherProfile.objects.filter(tsc_number=cleaned)
        if instance:
            qs = qs.exclude(pk=instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A teacher profile with this TSC number already exists."
            )
        return cleaned

    def validate_email(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            return cleaned
        user = getattr(self.instance, "user", None)
        qs = User.objects.filter(email__iexact=cleaned)
        if user:
            qs = qs.exclude(pk=user.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A user with this email already exists."
            )
        return cleaned

    def create(self, validated_data):
        user_info = validated_data.pop("user", {})
        first_name = (user_info.get("first_name") or "").strip()
        last_name = (user_info.get("last_name") or "").strip()
        email = (user_info.get("email") or validated_data.get("email") or "").strip()

        username = email if email else (first_name if first_name else "teacher")
        password = validated_data.get("raw_password") or "password123"

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    email=email,
                    password=password,
                    is_staff=True,
                )
                return TeacherProfile.objects.create(user=user, **validated_data)
        except IntegrityError as exc:
            raise serializers.ValidationError({"detail": str(exc)}) from exc

    @transaction.atomic
    def update(self, instance, validated_data):
        user_info = validated_data.pop("user", {})
        user = instance.user

        if user is not None:
            if "first_name" in user_info:
                user.first_name = (user_info["first_name"] or "").strip()
            if "last_name" in user_info:
                user.last_name = (user_info["last_name"] or "").strip()
            if "email" in user_info:
                new_email = (user_info["email"] or "").strip()
                user.email = new_email
                if new_email:
                    username_taken = (
                        User.objects.filter(username__iexact=new_email)
                        .exclude(pk=user.pk)
                        .exists()
                    )
                    if username_taken:
                        raise serializers.ValidationError(
                            {
                                "email": "This email/username is already in use by another account."
                            }
                        )
                    user.username = new_email

            user.is_staff = True

            raw_pwd = validated_data.get("raw_password")
            if raw_pwd:
                user.set_password(raw_pwd)

            try:
                user.save()
            except IntegrityError as exc:
                raise serializers.ValidationError({"detail": str(exc)}) from exc

        try:
            return super().update(instance, validated_data)
        except IntegrityError as exc:
            raise serializers.ValidationError({"detail": str(exc)}) from exc


class TeacherAttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherAttendance
        fields = '__all__'


class AssignmentPostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Assignment_post
        fields = '__all__'


class ExamPostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Exam_post
        fields = '__all__'


class AssignmentSubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssignmentSubmission
        fields = '__all__'


class ExamSubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamSubmission
        fields = '__all__'


# ==========================================
# FEES (read-only for admin)
# ==========================================

def _student_full_name(student):
    parts = [student.user.first_name, student.surname or '', student.user.last_name]
    return ' '.join(p.strip() for p in parts if p and p.strip()) or f"Student ID: {student.id}"


class AdminFeePaymentSerializer(serializers.ModelSerializer):
    student_id = serializers.IntegerField(source='fee_account.student.id', read_only=True)
    student_name = serializers.SerializerMethodField()
    admission_number = serializers.CharField(source='fee_account.student.admission_number', read_only=True)
    classroom_name = serializers.CharField(
        source='fee_account.student.classroom.name', read_only=True, default=''
    )
    term = serializers.CharField(source='fee_account.fee_structure.term', read_only=True)
    method_display = serializers.CharField(source='get_method_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    parent_name = serializers.SerializerMethodField()

    class Meta:
        model = FeePayment
        fields = [
            'id', 'reference_code', 'student_id', 'student_name',
            'admission_number', 'classroom_name', 'term',
            'method', 'method_display', 'payer_phone', 'parent_name',
            'amount', 'status', 'status_display', 'paid_at',
        ]

    def get_student_name(self, obj):
        return _student_full_name(obj.fee_account.student)

    def get_parent_name(self, obj):
        # FeePayment has no parent FK, so match the payer phone to a parent.
        # The view supplies the phone -> name map via serializer context.
        return self.context.get('parent_by_phone', {}).get(obj.payer_phone, '')


class AdminFeeAccountSerializer(serializers.ModelSerializer):
    student_id = serializers.IntegerField(source='student.id', read_only=True)
    student_name = serializers.SerializerMethodField()
    admission_number = serializers.CharField(source='student.admission_number', read_only=True)
    classroom_name = serializers.CharField(source='student.classroom.name', read_only=True, default='')
    term = serializers.CharField(source='fee_structure.term', read_only=True)
    due_date = serializers.DateField(source='fee_structure.due_date', read_only=True)
    total_payable = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total_paid = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = StudentFeeAccount
        fields = [
            'id', 'student_id', 'student_name', 'admission_number',
            'classroom_name', 'term', 'due_date',
            'arrears_carried_forward', 'discount_or_bursary',
            'total_payable', 'total_paid', 'balance',
        ]

    def get_student_name(self, obj):
        return _student_full_name(obj.student)