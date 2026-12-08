from datetime import time

from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAdminUser

from .models import (
    Classroom,
    StudentProfile,
    TeacherProfile,
    ParentProfile,
    FeePayment,
    StudentFeeAccount,
)
from .serializers import (
    ClassroomSerializer,
    StudentProfileSerializer,
    TeacherProfileSerializer,
    TeacherAttendanceSerializer,
    AssignmentPostSerializer,
    ExamPostSerializer,
    AssignmentSubmissionSerializer,
    ExamSubmissionSerializer,
    AdminFeePaymentSerializer,
    AdminFeeAccountSerializer,
)

from student_app.models import AssignmentSubmission, ExamSubmission
from teachers_app.models import (
    Assignment_post,
    Exam_post,
    TeacherRevisionMaterial,
    TeacherAttendance,
)

from accounts.views import IsAdminRole

from decimal import Decimal
import uuid
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BudgetAllocation, SchoolBudget, SchoolExpense
from .serializers import (
    BudgetAllocationSerializer,
    SchoolBudgetSerializer,
    SchoolExpenseSerializer,
)

try:
    from parents_app.models import FeePayment
except Exception:
    FeePayment = None

try:
    from workers_app.models import BomTeacherPayment, WorkerPayment
except Exception:
    WorkerPayment = None
    BomTeacherPayment = None


class IsSchoolAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        role = getattr(user, "role", "")
        return bool(
            user.is_staff
            or user.is_superuser
            or role in {"admin", "school_admin", "principal", "bursar"}
        )


def _infer_current_term(month: int) -> str:
    if month <= 4:
        return SchoolBudget.Term.TERM_1
    if month <= 8:
        return SchoolBudget.Term.TERM_2
    return SchoolBudget.Term.TERM_3


def _ensure_default_allocations(budget: SchoolBudget):
    if budget.allocations.exists():
        return
    defaults = [
        (BudgetAllocation.Category.MEALS, "Maize & Beans", "bags", Decimal("0.00"), Decimal("0.00"), Decimal("0.00")),
        (BudgetAllocation.Category.MEALS, "Cooking Oil & Maize Flour", "litres", Decimal("0.00"), Decimal("0.00"), Decimal("0.00")),
        (BudgetAllocation.Category.UTILITIES, "Electricity (KPLC)", "kWh", Decimal("0.00"), Decimal("0.00"), Decimal("0.00")),
        (BudgetAllocation.Category.UTILITIES, "Water & Internet Bills", "units", Decimal("0.00"), Decimal("0.00"), Decimal("0.00")),
        (BudgetAllocation.Category.PAYROLL, "BoM Teachers & Support Staff Payroll", "staff", Decimal("0.00"), Decimal("0.00"), Decimal("0.00")),
        (BudgetAllocation.Category.ACADEMICS, "Teaching, Exams & Stationery", "packs", Decimal("0.00"), Decimal("0.00"), Decimal("0.00")),
        (BudgetAllocation.Category.MAINTENANCE, "Repairs & Campus Maintenance", "units", Decimal("0.00"), Decimal("0.00"), Decimal("0.00")),
    ]
    for cat, title, unit, qty, price, amt in defaults:
        BudgetAllocation.objects.get_or_create(
            budget=budget,
            category=cat,
            title=title,
            defaults={
                "unit_label": unit,
                "budgeted_quantity": qty,
                "unit_price": price,
                "allocated_amount": amt,
            },
        )


def _get_or_create_active_budget(user=None, year=None, term=None):
    today = timezone.localdate()
    target_year = int(year) if year and str(year).isdigit() else today.year
    target_term = (
        term
        if term in dict(SchoolBudget.Term.choices)
        else _infer_current_term(today.month)
    )

    qs = SchoolBudget.objects.all()
    if year and str(year) != "ALL" and str(year).isdigit():
        qs = qs.filter(academic_year=int(year))
    if term and term != "ALL" and term in dict(SchoolBudget.Term.choices):
        qs = qs.filter(term=term)

    budget = qs.filter(is_active=True).first() or qs.first()
    if budget:
        _ensure_default_allocations(budget)
        return budget

    period_label = f"{target_year}-{target_term}"
    term_label = dict(SchoolBudget.Term.choices).get(target_term, target_term)
    budget, _ = SchoolBudget.objects.get_or_create(
        period_label=period_label,
        defaults={
            "name": f"{term_label} {target_year} Budget",
            "academic_year": target_year,
            "term": target_term,
            "opening_balance": Decimal("0.00"),
            "is_active": True,
            "created_by": user if getattr(user, "is_authenticated", False) else None,
        },
    )
    _ensure_default_allocations(budget)
    return budget


def _allocation_status(spent: Decimal, allocated: Decimal, pct: float) -> str:
    if allocated <= Decimal("0.00"):
        return "Unbudgeted Spend" if spent > Decimal("0.00") else "No Allocation"
    if spent > allocated:
        return "Over Budget"
    if pct >= 80.0:
        return "Near Limit"
    return "On Track"


def _calculate_fees_collected(year_param: str = "", term_param: str = "") -> Decimal:
    if FeePayment is None:
        return Decimal("0.00")

    field_names = {f.name for f in FeePayment._meta.get_fields()}
    qs = FeePayment.objects.all()

    if "status" in field_names:
        qs = qs.filter(status__in=["COMPLETED", "completed", "PAID", "paid", "SUCCESS", "success"])
    elif "is_paid" in field_names:
        qs = qs.filter(is_paid=True)

    if year_param and year_param != "ALL" and year_param.isdigit():
        yr = int(year_param)
        if "academic_year" in field_names:
            qs = qs.filter(academic_year=yr)
        elif "paid_at" in field_names:
            qs = qs.filter(paid_at__year=yr)
        elif "created_at" in field_names:
            qs = qs.filter(created_at__year=yr)
        elif "updated_at" in field_names:
            qs = qs.filter(updated_at__year=yr)

    if term_param and term_param != "ALL" and "term" in field_names:
        term_map = {
            "T1": ["T1", "TERM 1", "Term 1", "1"],
            "T2": ["T2", "TERM 2", "Term 2", "2"],
            "T3": ["T3", "TERM 3", "Term 3", "3"],
        }
        if term_param in term_map:
            qs = qs.filter(term__in=term_map[term_param])

    amount_field = (
        "amount"
        if "amount" in field_names
        else ("amount_paid" if "amount_paid" in field_names else None)
    )
    if not amount_field:
        return Decimal("0.00")

    total = qs.aggregate(total=Sum(amount_field))["total"]
    return Decimal(str(total or "0.00"))


def _match_expense_to_allocation(expense: SchoolExpense, allocations: list[BudgetAllocation]):
    """Determines which BudgetAllocation an expense belongs to."""
    if expense.allocation_id:
        for alloc in allocations:
            if alloc.id == expense.allocation_id:
                return alloc

    same_cat = [a for a in allocations if a.category == expense.category]
    if not same_cat:
        return None

    exp_label = f"{expense.resource_name or ''} {expense.description or ''}".strip().lower()
    if exp_label:
        # Exact match first
        for alloc in same_cat:
            if (alloc.title or "").strip().lower() == exp_label:
                return alloc
        # Substring / word overlap match
        for alloc in same_cat:
            title_l = (alloc.title or "").strip().lower()
            if title_l and (title_l in exp_label or exp_label in title_l):
                return alloc
        exp_tokens = {w for w in exp_label.replace("&", " ").split() if len(w) > 2}
        best_alloc = None
        best_score = 0
        for alloc in same_cat:
            title_tokens = {
                w for w in (alloc.title or "").lower().replace("&", " ").split() if len(w) > 2
            }
            score = len(exp_tokens & title_tokens)
            if score > best_score:
                best_score = score
                best_alloc = alloc
        if best_score > 0 and best_alloc is not None:
            return best_alloc

    if len(same_cat) == 1:
        return same_cat[0]

    return None


class SchoolBudgetOverviewView(APIView):
    """GET /api/admin/budget/?year=2026&term=T1"""

    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        year_param = (request.query_params.get("year") or "").strip()
        term_param = (request.query_params.get("term") or "").strip().upper()
        budget_id_param = (request.query_params.get("budget_id") or "").strip()

        all_budgets_qs = SchoolBudget.objects.all()
        years = sorted(
            {b.academic_year for b in all_budgets_qs} | {timezone.localdate().year},
            reverse=True,
        )

        filtered_budgets_qs = all_budgets_qs
        if year_param and year_param != "ALL" and year_param.isdigit():
            filtered_budgets_qs = filtered_budgets_qs.filter(academic_year=int(year_param))
        if term_param and term_param != "ALL" and term_param in dict(SchoolBudget.Term.choices):
            filtered_budgets_qs = filtered_budgets_qs.filter(term=term_param)

        if budget_id_param and budget_id_param.isdigit():
            active_budget = get_object_or_404(SchoolBudget, pk=int(budget_id_param))
            _ensure_default_allocations(active_budget)
        else:
            active_budget = (
                filtered_budgets_qs.filter(is_active=True).first()
                or filtered_budgets_qs.first()
                or _get_or_create_active_budget(
                    request.user,
                    year=year_param if year_param.isdigit() else None,
                    term=term_param if term_param in dict(SchoolBudget.Term.choices) else None,
                )
            )

        matching_budgets = list(filtered_budgets_qs)
        if active_budget and all(b.id != active_budget.id for b in matching_budgets):
            matching_budgets.insert(0, active_budget)

        expenses_qs = SchoolExpense.objects.filter(
            status=SchoolExpense.Status.RECORDED
        ).select_related("allocation", "recorded_by")

        if year_param and year_param != "ALL" and year_param.isdigit():
            expenses_qs = expenses_qs.filter(expense_date__year=int(year_param))
        elif active_budget and not term_param:
            expenses_qs = expenses_qs.filter(budget=active_budget)

        if term_param and term_param != "ALL" and term_param in dict(SchoolBudget.Term.choices):
            matching_ids = [b.id for b in matching_budgets]
            if matching_ids:
                expenses_qs = expenses_qs.filter(budget_id__in=matching_ids)

        expenses_list = list(expenses_qs[:200])

        cat_rows = expenses_qs.values("category").annotate(total=Sum("amount"))
        spend_by_category = {
            row["category"]: Decimal(str(row["total"] or "0.00"))
            for row in cat_rows
        }

        worker_payroll_total = Decimal("0.00")
        bom_payroll_total = Decimal("0.00")

        if WorkerPayment is not None:
            w_qs = WorkerPayment.objects.filter(status="COMPLETED")
            if year_param and year_param != "ALL" and year_param.isdigit():
                w_qs = w_qs.filter(paid_at__year=int(year_param))
            w_sum = w_qs.aggregate(total=Sum("amount"))["total"]
            worker_payroll_total = Decimal(str(w_sum or "0.00"))

        if BomTeacherPayment is not None:
            b_qs = BomTeacherPayment.objects.all()
            if year_param and year_param != "ALL" and year_param.isdigit():
                b_qs = b_qs.filter(paid_at__year=int(year_param))
            b_sum = b_qs.aggregate(total=Sum("amount"))["total"]
            bom_payroll_total = Decimal(str(b_sum or "0.00"))

        total_payroll_outflow = worker_payroll_total + bom_payroll_total
        spend_by_category[BudgetAllocation.Category.PAYROLL] = (
            spend_by_category.get(BudgetAllocation.Category.PAYROLL, Decimal("0.00"))
            + total_payroll_outflow
        )

        source_allocations = []
        for b in matching_budgets:
            _ensure_default_allocations(b)
            source_allocations.extend(list(b.allocations.all()))

        alloc_usage = {
            alloc.id: {"amount": Decimal("0.00"), "quantity": Decimal("0.00")}
            for alloc in source_allocations
        }

        for exp in expenses_list:
            matched = _match_expense_to_allocation(exp, source_allocations)
            if matched is not None:
                alloc_usage[matched.id]["amount"] += Decimal(str(exp.amount or "0.00"))
                alloc_usage[matched.id]["quantity"] += Decimal(str(exp.quantity or "0.00"))

        allocations_data = []
        total_allocated = Decimal("0.00")
        for alloc in source_allocations:
            allocated = Decimal(str(alloc.allocated_amount or "0.00"))
            budgeted_qty = Decimal(str(alloc.budgeted_quantity or "0.00"))
            total_allocated += allocated

            usage = alloc_usage.get(alloc.id, {"amount": Decimal("0.00"), "quantity": Decimal("0.00")})
            spent = usage["amount"]
            spent_qty = usage["quantity"]

            if alloc.category == BudgetAllocation.Category.PAYROLL:
                spent = spent + total_payroll_outflow

            remaining = allocated - spent
            remaining_qty = budgeted_qty - spent_qty
            pct = (
                round(float((spent / allocated) * Decimal("100")), 1)
                if allocated > Decimal("0.00")
                else 0.0
            )
            serialized = BudgetAllocationSerializer(alloc).data
            serialized["spent_amount"] = str(spent)
            serialized["spent_quantity"] = str(spent_qty)
            serialized["remaining_amount"] = str(remaining)
            serialized["remaining_quantity"] = str(remaining_qty)
            serialized["utilization_pct"] = pct
            serialized["status_label"] = _allocation_status(spent, allocated, pct)
            allocations_data.append(serialized)

        category_breakdown = []
        for cat_key, cat_label in BudgetAllocation.Category.choices:
            cat_alloc = sum(
                (
                    Decimal(str(a["allocated_amount"]))
                    for a in allocations_data
                    if a["category"] == cat_key
                ),
                Decimal("0.00"),
            )
            cat_spent = spend_by_category.get(cat_key, Decimal("0.00"))
            cat_rem = cat_alloc - cat_spent
            cat_pct = (
                round(float((cat_spent / cat_alloc) * Decimal("100")), 1)
                if cat_alloc > Decimal("0.00")
                else 0.0
            )
            category_breakdown.append(
                {
                    "category": cat_key,
                    "category_label": cat_label,
                    "allocated": str(cat_alloc),
                    "spent": str(cat_spent),
                    "remaining": str(cat_rem),
                    "utilization_pct": cat_pct,
                    "status_label": _allocation_status(cat_spent, cat_alloc, cat_pct),
                }
            )

        fees_collected = _calculate_fees_collected(year_param=year_param, term_param=term_param)
        recorded_expenses_total = sum(
            (Decimal(str(e.amount or "0.00")) for e in expenses_list),
            Decimal("0.00"),
        )
        total_used = recorded_expenses_total + total_payroll_outflow
        opening_balance = sum(
            (Decimal(str(b.opening_balance or "0.00")) for b in matching_budgets),
            Decimal("0.00"),
        )
        net_account_balance = opening_balance + fees_collected - total_used
        remaining_budget = total_allocated - total_used
        budget_utilization_pct = (
            round(float((total_used / total_allocated) * Decimal("100")), 1)
            if total_allocated > Decimal("0.00")
            else 0.0
        )

        return Response(
            {
                "budget": SchoolBudgetSerializer(active_budget).data if active_budget else None,
                "budgets": SchoolBudgetSerializer(matching_budgets, many=True).data,
                "available_years": years,
                "allocations": allocations_data,
                "category_breakdown": category_breakdown,
                "expenses": SchoolExpenseSerializer(expenses_list, many=True).data,
                "summary": {
                    "opening_balance": str(opening_balance),
                    "fees_collected": str(fees_collected),
                    "recorded_expenses": str(recorded_expenses_total),
                    "worker_payroll_paid": str(worker_payroll_total),
                    "bom_payroll_paid": str(bom_payroll_total),
                    "total_used": str(total_used),
                    "net_account_balance": str(net_account_balance),
                    "total_allocated": str(total_allocated),
                    "remaining_budget": str(remaining_budget),
                    "budget_utilization_pct": budget_utilization_pct,
                },
            }
        )


class SchoolBudgetConfigView(APIView):
    """POST / PUT /api/admin/budget/config/"""

    permission_classes = [IsSchoolAdmin]

    @transaction.atomic
    def post(self, request):
        year_raw = request.data.get("academic_year") or timezone.localdate().year
        try:
            year_int = int(year_raw)
        except (TypeError, ValueError):
            return Response(
                {"detail": "Invalid academic year."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        term_val = str(request.data.get("term") or SchoolBudget.Term.TERM_1).strip().upper()
        if term_val not in dict(SchoolBudget.Term.choices):
            return Response(
                {"detail": "Invalid term. Choose T1, T2, T3, or ANNUAL."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        period_label = f"{year_int}-{term_val}"
        term_display = dict(SchoolBudget.Term.choices).get(term_val, term_val)
        name = (request.data.get("name") or "").strip() or f"{term_display} {year_int} Budget"
        opening_balance = Decimal(str(request.data.get("opening_balance") or "0.00"))
        notes = str(request.data.get("notes") or "").strip()
        set_active = bool(request.data.get("is_active", True))

        if set_active:
            SchoolBudget.objects.filter(is_active=True).update(is_active=False)

        budget, created = SchoolBudget.objects.update_or_create(
            period_label=period_label,
            defaults={
                "name": name,
                "academic_year": year_int,
                "term": term_val,
                "opening_balance": opening_balance,
                "notes": notes,
                "is_active": set_active,
                "created_by": request.user,
            },
        )
        _ensure_default_allocations(budget)
        return Response(
            {"budget": SchoolBudgetSerializer(budget).data, "created": created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def put(self, request):
        budget_id = request.data.get("id")
        if budget_id:
            budget = get_object_or_404(SchoolBudget, pk=budget_id)
        else:
            budget = _get_or_create_active_budget(request.user)
        serializer = SchoolBudgetSerializer(budget, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response({"budget": SchoolBudgetSerializer(updated).data})


class BudgetAllocationCreateView(APIView):
    """POST /api/admin/budget/allocations/"""

    permission_classes = [IsSchoolAdmin]

    def post(self, request):
        budget_id = request.data.get("budget")
        if budget_id:
            budget = get_object_or_404(SchoolBudget, pk=budget_id)
        else:
            budget = _get_or_create_active_budget(request.user)

        payload = request.data.copy()
        payload["budget"] = budget.id
        serializer = BudgetAllocationSerializer(data=payload)
        serializer.is_valid(raise_exception=True)
        alloc = serializer.save(budget=budget)
        return Response(
            {"allocation": BudgetAllocationSerializer(alloc).data},
            status=status.HTTP_201_CREATED,
        )


class BudgetAllocationDetailView(APIView):
    """PATCH /api/admin/budget/allocations/<int:pk>/"""

    permission_classes = [IsSchoolAdmin]

    def patch(self, request, pk):
        alloc = get_object_or_404(BudgetAllocation, pk=pk)
        serializer = BudgetAllocationSerializer(alloc, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response({"allocation": BudgetAllocationSerializer(updated).data})


class SchoolExpenseListCreateView(APIView):
    """GET / POST /api/admin/budget/expenses/"""

    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        qs = SchoolExpense.objects.select_related("recorded_by").all()
        category = request.query_params.get("category")
        if category and category != "ALL":
            qs = qs.filter(category=category)
        return Response(
            {"expenses": SchoolExpenseSerializer(qs[:200], many=True).data}
        )

    @transaction.atomic
    def post(self, request):
        budget_id = request.data.get("budget")
        if budget_id:
            budget = get_object_or_404(SchoolBudget, pk=budget_id)
        else:
            budget = _get_or_create_active_budget(request.user)

        payload = request.data.copy()
        payload["budget"] = budget.id

        serializer = SchoolExpenseSerializer(data=payload)
        serializer.is_valid(raise_exception=True)

        ref_code = (
            serializer.validated_data.get("reference_code") or ""
        ).strip() or f"EXP-{timezone.localdate().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        expense = serializer.save(
            budget=budget,
            reference_code=ref_code[:80],
            recorded_by=request.user,
        )
        return Response(
            {"expense": SchoolExpenseSerializer(expense).data},
            status=status.HTTP_201_CREATED,
        )


class SchoolExpenseVoidView(APIView):
    """POST /api/admin/budget/expenses/<int:pk>/void/"""

    permission_classes = [IsSchoolAdmin]

    def post(self, request, pk):
        expense = get_object_or_404(SchoolExpense, pk=pk)
        expense.status = SchoolExpense.Status.VOIDED
        expense.save(update_fields=["status"])
        return Response({"expense": SchoolExpenseSerializer(expense).data})


# ==========================================
# DELETE VIEWS FOR POSTED CONTENT
# ==========================================

class AdminAssignmentPostDeleteView(generics.DestroyAPIView):
    queryset = Assignment_post.objects.all()
    permission_classes = [IsAdminRole]


class AdminExamPostDeleteView(generics.DestroyAPIView):
    queryset = Exam_post.objects.all()
    permission_classes = [IsAdminRole]


class AdminRevisionMaterialDeleteView(generics.DestroyAPIView):
    queryset = TeacherRevisionMaterial.objects.all()
    permission_classes = [IsAdminRole]


# ==========================================
# CLASSROOM VIEWS
# ==========================================

class ClassroomListCreateView(generics.ListCreateAPIView):
    queryset = Classroom.objects.all()
    serializer_class = ClassroomSerializer
    permission_classes = [IsAdminUser]


class ClassroomDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Classroom.objects.all()
    serializer_class = ClassroomSerializer
    permission_classes = [IsAdminUser]


# ==========================================
# STUDENT PROFILE VIEWS
# ==========================================

class StudentListCreateView(generics.ListCreateAPIView):
    queryset = StudentProfile.objects.all()
    serializer_class = StudentProfileSerializer
    permission_classes = [IsAdminUser]


class StudentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = StudentProfile.objects.all()
    serializer_class = StudentProfileSerializer
    permission_classes = [IsAdminUser]

    def perform_destroy(self, instance):
        user = instance.user
        if user.pk == self.request.user.pk:
            raise PermissionDenied("You cannot delete your own account.")
        if user.is_superuser:
            raise PermissionDenied("Cannot delete a superuser here.")
        # Deleting the User cascades to StudentProfile and UserProfile
        user.delete()


# ==========================================
# TEACHER PROFILE VIEWS
# ==========================================

class TeacherListCreateView(generics.ListCreateAPIView):
    queryset = TeacherProfile.objects.all()
    serializer_class = TeacherProfileSerializer
    permission_classes = [IsAdminUser]


class TeacherDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = TeacherProfile.objects.all()
    serializer_class = TeacherProfileSerializer
    permission_classes = [IsAdminUser]

    def perform_destroy(self, instance):
        user = instance.user
        if user.pk == self.request.user.pk:
            raise PermissionDenied("You cannot delete your own account.")
        if user.is_superuser:
            raise PermissionDenied("Cannot delete a superuser here.")
        # Deleting the User cascades to TeacherProfile and UserProfile
        user.delete()


# ==========================================
# TEACHER ATTENDANCE VIEWS
# ==========================================

class AdminTeacherAttendanceListView(generics.ListAPIView):
    serializer_class = TeacherAttendanceSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        now = timezone.localtime()
        today = now.date()
        current_time = now.time()

        ABSENT_DEADLINE = time(16, 30)

        # Ensure every teacher has an attendance record for today
        for teacher in TeacherProfile.objects.all():
            attendance, _ = TeacherAttendance.objects.get_or_create(
                teacher=teacher,
                date=today,
                defaults={'status': 'Pending'},
            )

            # Mark absent after 4:30 PM if they haven't checked in
            if (
                current_time >= ABSENT_DEADLINE
                and not attendance.check_in_time
                and attendance.status != 'Absent'
            ):
                attendance.status = 'Absent'
                attendance.save(update_fields=['status'])

        return TeacherAttendance.objects.all().order_by('-date', '-check_in_time')


# ==========================================
# ASSIGNMENTS / EXAMS POSTED BY TEACHERS
# ==========================================

class AdminAssignmentPostListView(generics.ListCreateAPIView):
    queryset = Assignment_post.objects.all()
    serializer_class = AssignmentPostSerializer
    permission_classes = [IsAdminUser]


class AdminExamPostListView(generics.ListCreateAPIView):
    queryset = Exam_post.objects.all()
    serializer_class = ExamPostSerializer
    permission_classes = [IsAdminUser]


# ==========================================
# STUDENT SUBMISSIONS
# ==========================================

class AdminAssignmentSubmissionListView(generics.ListAPIView):
    queryset = AssignmentSubmission.objects.all()
    serializer_class = AssignmentSubmissionSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        queryset = super().get_queryset()
        # /api/admin/submissions/assignments/?is_marked=false
        is_marked = self.request.query_params.get('is_marked')
        if is_marked is not None:
            queryset = queryset.filter(is_marked=(is_marked.lower() == 'true'))
        return queryset


class AdminExamSubmissionListView(generics.ListAPIView):
    queryset = ExamSubmission.objects.all()
    serializer_class = ExamSubmissionSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        queryset = super().get_queryset()
        # /api/admin/submissions/exams/?is_marked=true
        is_marked = self.request.query_params.get('is_marked')
        if is_marked is not None:
            queryset = queryset.filter(is_marked=(is_marked.lower() == 'true'))
        return queryset


# ==========================================
# FEE PAYMENTS (made by parents)
# ==========================================

class AdminFeePaymentListView(generics.ListAPIView):
    """
    GET /api/admin/fees/payments/
    Optional filters: ?status=COMPLETED|PENDING|FAILED  ?term=Term 1 2026
                      ?student=<id>  ?classroom=<id>
    """
    serializer_class = AdminFeePaymentSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        qs = FeePayment.objects.select_related(
            'fee_account__student__user',
            'fee_account__student__classroom',
            'fee_account__fee_structure',
        )
        p = self.request.query_params
        if p.get('status'):
            qs = qs.filter(status=p['status'].upper())
        if p.get('term'):
            qs = qs.filter(fee_account__fee_structure__term__iexact=p['term'].strip())
        if p.get('student'):
            qs = qs.filter(fee_account__student_id=p['student'])
        if p.get('classroom'):
            qs = qs.filter(fee_account__student__classroom_id=p['classroom'])
        return qs.order_by('-paid_at', '-id')

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['parent_by_phone'] = {
            pp.phone_number: pp.full_name
            for pp in ParentProfile.objects.select_related('user').exclude(phone_number='')
        }
        return ctx


# ==========================================
# FEE ACCOUNTS (balances per student/term)
# ==========================================

class AdminFeeAccountListView(generics.ListAPIView):
    """
    GET /api/admin/fees/accounts/
    Optional filters: ?term=...  ?student=<id>  ?classroom=<id>
    """
    serializer_class = AdminFeeAccountSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        qs = StudentFeeAccount.objects.select_related(
            'student__user', 'student__classroom', 'fee_structure'
        ).prefetch_related('payments')  # total_paid/balance read payments per account
        p = self.request.query_params
        if p.get('term'):
            qs = qs.filter(fee_structure__term__iexact=p['term'].strip())
        if p.get('student'):
            qs = qs.filter(student_id=p['student'])
        if p.get('classroom'):
            qs = qs.filter(student__classroom_id=p['classroom'])
        return qs.order_by('student__admission_number', '-id')