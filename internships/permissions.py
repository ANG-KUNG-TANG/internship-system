from rest_framework.permissions import (
    BasePermission,
    SAFE_METHODS,
)

from .models import StudentProfile


class IsStudentOrReadOnly(BasePermission):
    message = "You can only modify your own records."

    def has_permission(self, request, view):
        user = request.user

        if not user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return True

        return (
            user.role_label == 'Student'
            and user.groups.filter(name='Student').exists()
        )

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        if isinstance(obj, StudentProfile):
            return obj.user_id == request.user.pk

        return obj.student_id == request.user.pk


class IsReviewer(BasePermission):
    message = "Only lecturers and administrators can review requests."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role_label in ('Lecturer', 'Admin')
        )