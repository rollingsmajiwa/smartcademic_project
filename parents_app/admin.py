from decimal import Decimal, InvalidOperation

from django.contrib import admin
from django.utils.html import format_html

from admin_app.models import (
    FeePayment,
    FeeStructure,
    ParentProfile,
    StudentFeeAccount,
    StudentProfile,
)


def _to_decimal(value, default=Decimal("0.00")):
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, Decimal):
        return value
    try:
        cleaned = str(value).replace("KES", "").replace(",", "").strip()
        return Decimal(cleaned)
    except (InvalidOperation, TypeError, ValueError):
        return default


def _format_kes(value):
    amount = _to_decimal(value)
    return f"KES {amount:,.2f}"


@admin.register(ParentProfile)
class ParentProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "phone_number", "children_count", "created_at")
    search_fields = (
        "user__username",
        "user__first_name",
        "user__last_name",
        "phone_number",
        "children__admission_number",
    )
    filter_horizontal = ("children",)

    def children_count(self, obj):
        return obj.children.count()

    children_count.short_description = "Linked Children"


@admin.action(
    description="Generate fee accounts for students in selected fee structure's class"
)
def generate_student_fee_accounts(modeladmin, request, queryset):
    created_count = 0
    for fee_structure in queryset:
        students = StudentProfile.objects.filter(classroom=fee_structure.classroom)
        for student in students:
            _, created = StudentFeeAccount.objects.get_or_create(
                student=student,
                fee_structure=fee_structure,
            )
            if created:
                created_count += 1
    modeladmin.message_user(
        request,
        f"{created_count} student fee account(s) generated.",
    )


@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "classroom",
        "term",
        "tuition_fee",
        "activity_fee",
        "lunch_fee",
        "transport_fee",
        "get_total_billed",
        "due_date",
        "created_at",
    )
    list_filter = ("term", "classroom")
    search_fields = ("classroom__name", "term")
    actions = [generate_student_fee_accounts]

    def get_total_billed(self, obj):
        return _format_kes(getattr(obj, "total_billed", None))

    get_total_billed.short_description = "Total Billed"


class FeePaymentInline(admin.TabularInline):
    model = FeePayment
    extra = 0
    fields = ("reference_code", "amount", "method", "payer_phone", "status", "paid_at")
    readonly_fields = ("paid_at",)


@admin.register(StudentFeeAccount)
class StudentFeeAccountAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "student",
        "get_term",
        "get_total_payable",
        "get_total_paid",
        "get_colored_balance",
        "updated_at",
    )
    list_filter = ("fee_structure__term", "fee_structure__classroom")
    search_fields = (
        "student__admission_number",
        "student__user__first_name",
        "student__user__last_name",
        "fee_structure__term",
    )
    inlines = [FeePaymentInline]
    readonly_fields = ("updated_at",)

    def get_term(self, obj):
        return obj.fee_structure.term if obj.fee_structure else "-"

    get_term.short_description = "Term"

    def get_total_payable(self, obj):
        return _format_kes(getattr(obj, "total_payable", None))

    get_total_payable.short_description = "Total Payable"

    def get_total_paid(self, obj):
        return _format_kes(getattr(obj, "total_paid", None))

    get_total_paid.short_description = "Total Paid"

    def get_colored_balance(self, obj):
        bal = _to_decimal(getattr(obj, "balance", None))
        color = "#dc3545" if bal > Decimal("0.00") else "#198754"
        return format_html(
            '<strong style="color: {};">{}</strong>',
            color,
            _format_kes(bal),
        )

    get_colored_balance.short_description = "Balance"


@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "reference_code",
        "fee_account",
        "get_amount",
        "method",
        "payer_phone",
        "status",
        "paid_at",
    )
    list_filter = ("status", "method", "paid_at")
    search_fields = (
        "reference_code",
        "payer_phone",
        "checkout_request_id",
        "fee_account__student__admission_number",
    )
    readonly_fields = ("paid_at",)

    def get_amount(self, obj):
        return _format_kes(getattr(obj, "amount", None))

    get_amount.short_description = "Amount"