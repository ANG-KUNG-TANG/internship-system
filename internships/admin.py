
# Register your models here.
from django.contrib import admin

from .models import StudentProfile, InternshipRequest


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = [
        'student_id',
        'user',
        'gpa',
        'major',
    ]

    search_fields = [
        'student_id',
        'user__username',
        'major',
    ]


@admin.register(InternshipRequest)
class InternshipRequestAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'student',
        'company_name',
        'position',
        'status',
        'created_at',
    ]

    list_filter = ['status']

    search_fields = [
        'company_name',
        'position',
        'student__student_id',
    ]

    readonly_fields = ['created_at']