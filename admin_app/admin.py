from django.contrib import admin, messages

from .models import (
    Classroom,
    StudentProfile,
    TeacherProfile,
    ParentProfile,
    FeeStructure,
    StudentFeeAccount,
    FeePayment,
)


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'get_total_students')
    search_fields = ('name',)

    def get_total_students(self, obj):
        return obj.total_students()
    get_total_students.short_description = 'Total Students'


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('admission_number', 'get_full_name', 'classroom')
    search_fields = ('admission_number', 'user__first_name', 'user__last_name', 'user__username')
    list_filter = ('classroom',)

    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = 'Full Name'


@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = ('tsc_number', 'get_full_name', 'department')
    search_fields = ('tsc_number', 'user__first_name', 'user__last_name', 'department')
    list_filter = ('department',)

    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = 'Full Name'


@admin.register(ParentProfile)
class ParentProfileAdmin(admin.ModelAdmin):
    list_display = ('get_full_name', 'phone_number', 'get_children')
    search_fields = ('user__first_name', 'user__last_name', 'user__username', 'phone_number')
    filter_horizontal = ('children',)

    def get_full_name(self, obj):
        return obj.full_name
    get_full_name.short_description = 'Parent'

    def get_children(self, obj):
        return ', '.join(c.admission_number for c in obj.children.all()) or '-'
    get_children.short_description = 'Linked learners'


# ==========================================
# FEES
# ==========================================

@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):
    list_display = (
        'classroom', 'term', 'tuition_fee', 'activity_fee',
        'lunch_fee', 'transport_fee', 'get_total', 'due_date',
    )
    list_filter = ('term', 'classroom')
    search_fields = ('classroom__name', 'term')
    actions = ['create_accounts_for_class']

    def get_total(self, obj):
        return obj.total_billed
    get_total.short_description = 'Total billed'

    @admin.action(description="Create fee accounts for every student in the class")
    def create_accounts_for_class(self, request, queryset):
        created = 0
        for structure in queryset:
            for student in StudentProfile.objects.filter(classroom=structure.classroom):
                _, was_created = StudentFeeAccount.objects.get_or_create(
                    student=student, fee_structure=structure
                )
                created += int(was_created)
        self.message_user(
            request,
            f"Created {created} new fee account(s). Existing accounts were left unchanged.",
            level=messages.SUCCESS,
        )


class FeePaymentInline(admin.TabularInline):
    model = FeePayment
    extra = 0
    fields = ('reference_code', 'method', 'amount', 'status', 'payer_phone', 'paid_at')
    readonly_fields = ('paid_at',)


@admin.register(StudentFeeAccount)
class StudentFeeAccountAdmin(admin.ModelAdmin):
    list_display = (
        'student', 'fee_structure', 'arrears_carried_forward',
        'discount_or_bursary', 'get_total_paid', 'get_balance',
    )
    list_filter = ('fee_structure__term', 'fee_structure__classroom')
    search_fields = (
        'student__admission_number',
        'student__user__first_name',
        'student__user__last_name',
    )
    inlines = [FeePaymentInline]

    def get_total_paid(self, obj):
        return obj.total_paid
    get_total_paid.short_description = 'Paid'

    def get_balance(self, obj):
        return obj.balance
    get_balance.short_description = 'Balance'


@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):
    list_display = ('reference_code', 'fee_account', 'amount', 'method', 'status', 'payer_phone', 'paid_at')
    list_filter = ('status', 'method')
    search_fields = ('reference_code', 'payer_phone', 'fee_account__student__admission_number')
    readonly_fields = ('paid_at',)