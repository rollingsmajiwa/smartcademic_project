from django.urls import path

from .views import (
    AdminBomTeacherPaymentsListView,
    AdminPayBomTeacherView,
    GeofenceConfigView,
    WorkerActivateAccountView,
    WorkerAttendanceListView,
    WorkerCheckInView,
    WorkerCheckOutView,
    WorkerDetailView,
    WorkerListCreateView,
    WorkerPaymentListView,
    WorkerPayView,
)

urlpatterns = [
    path("admin/workers/", WorkerListCreateView.as_view(), name="worker-list-create"),
    path("admin/workers/<int:pk>/", WorkerDetailView.as_view(), name="worker-detail"),
    path("admin/workers/<int:pk>/pay/", WorkerPayView.as_view(), name="worker-pay"),
    path("admin/workers/payments/", WorkerPaymentListView.as_view(), name="worker-payments"),
    path("admin/workers/geofence/", GeofenceConfigView.as_view(), name="worker-geofence"),
    path(
        "admin/teachers/payments/",
        AdminBomTeacherPaymentsListView.as_view(),
        name="admin-bom-teacher-payments",
    ),
    path(
        "admin/teachers/<int:teacher_id>/pay/",
        AdminPayBomTeacherView.as_view(),
        name="admin-pay-bom-teacher",
    ),
    path("workers/activate/", WorkerActivateAccountView.as_view(), name="worker-activate"),
    path("workers/check-in/", WorkerCheckInView.as_view(), name="worker-check-in"),
    path("workers/check-out/", WorkerCheckOutView.as_view(), name="worker-check-out"),
    path("workers/attendance/", WorkerAttendanceListView.as_view(), name="worker-attendance"),
]