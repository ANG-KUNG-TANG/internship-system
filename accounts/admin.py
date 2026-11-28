
# # Register your models here.
# @login_required
# def dashboard(requrest):
#     return render(requrest, 'accounts/dashboard.html', { 'user': requrest.user})

# @login_required
# def lecturer_dashboard(request):

#     # Check whether the user belongs to the Lecturer group
#     # or is a superuser
#     if not (
#         request.user.groups.filter(name='Lecturer').exists()
#         or request.user.is_superuser
#     ):
#         raise PermissionDenied

#     return render(
#         request,
#         'accounts/lecturer_dashboard.html'
#     )

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'student_id', 'faculty', 'is_staff')
    search_fields = ('username', 'email', 'student_id')