from rest_framework.permissions import BasePermission


class IsTeacherOrStaff(BasePermission):
    """Allow authenticated teachers or staff users."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_staff or user.is_superuser:
            return True
        return hasattr(user, "teacher_profile")