from django.urls import path
from .views import (
    AdminBomTeacherPaymentsListView,
    AdminPayBomTeacherView,
    GeofenceConfigView,
    WorkerActivateAccountView,
    WorkerAttendanceListView,
    WorkerAttendanceOverrideView,
    WorkerCheckInView,
    WorkerCheckOutView,
    WorkerDetailView,
    WorkerListCreateView,
    WorkerMpesaCallbackView,
    WorkerPaymentListView,
    WorkerPaymentQueryStatusView,
    WorkerPayView,
)

urlpatterns = [
    path("admin/workers/", WorkerListCreateView.as_view(), name="admin-worker-list-create"),
    path("admin/workers/<int:pk>/", WorkerDetailView.as_view(), name="admin-worker-detail"),
    path("admin/workers/<int:pk>/pay/", WorkerPayView.as_view(), name="admin-worker-pay"),
    path("admin/workers/payments/", WorkerPaymentListView.as_view(), name="admin-worker-payments"),
    path(
        "admin/workers/payments/<int:pk>/query-status/",
        WorkerPaymentQueryStatusView.as_view(),
        name="admin-worker-payment-query-status",
    ),
    path("admin/workers/geofence/", GeofenceConfigView.as_view(), name="admin-worker-geofence"),
    path(
        "admin/workers/attendance/override/",
        WorkerAttendanceOverrideView.as_view(),
        name="admin-worker-attendance-override",
    ),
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
    path(
        "workers/mpesa/callback/<str:secret>/",
        WorkerMpesaCallbackView.as_view(),
        name="worker-mpesa-callback",
    ),
]