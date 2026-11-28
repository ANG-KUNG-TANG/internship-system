
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import RegistrationForm, InternshipRequestForm
from .models import InternshipRequest


# ==================================================
# AUTHENTICATION
# ==================================================

def user_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)

            messages.success(
                request,
                f'Welcome back, {user.username}!'
            )

            return redirect('dashboard')

        messages.error(request, 'Invalid username or password.')

    else:
        form = AuthenticationForm()

    return render(
        request,
        'accounts/login.html',
        {'form': form}
    )


def user_logout(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been logged out.')

    return redirect('login')


# ==================================================
# CHALLENGE B: REGISTRATION
# ==================================================

def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()

            student_group, _ = Group.objects.get_or_create(
                name='Student'
            )

            user.groups.add(student_group)

            messages.success(
                request,
                'Account created successfully. You can now log in.'
            )

            return redirect('login')

    else:
        form = RegistrationForm()

    return render(
        request,
        'accounts/register.html',
        {'form': form}
    )


# ==================================================
# CHALLENGE C: DYNAMIC DASHBOARD
# ==================================================

@login_required
def dashboard(request):

    user = request.user
    role = user.role_label

    # Student dashboard data
    student_requests = (
        user.internship_requests.all()
        if role == 'Student'
        else None
    )

    # Lecturer/Admin dashboard data
    pending_count = (
        InternshipRequest.objects.filter(
            status=InternshipRequest.STATUS_PENDING
        ).count()
        if role in ('Lecturer', 'Admin')
        else 0
    )

    # Admin dashboard data
    total_users = (
        user.__class__.objects.count()
        if role == 'Admin'
        else 0
    )

    context = {
        'role': role,
        'student_requests': student_requests,
        'pending_count': pending_count,
        'total_users': total_users,
    }

    return render(
        request,
        'accounts/dashboard.html',
        context
    )


# ==================================================
# CHALLENGE A: PROFILE
# ==================================================

@login_required
def profile(request):

    context = {
        'profile_user': request.user,
        'role': request.user.role_label,
    }

    return render(
        request,
        'accounts/profile.html',
        context
    )


# ==================================================
# LECTURER DASHBOARD
# ==================================================

@login_required
def lecturer_dashboard(request):

    is_lecturer = request.user.groups.filter(
        name='Lecturer'
    ).exists()

    is_admin = (
        request.user.is_superuser
        or request.user.groups.filter(name='Admin').exists()
    )

    if not (is_lecturer or is_admin):
        raise PermissionDenied

    requests_list = InternshipRequest.objects.select_related(
        'student'
    ).all()

    context = {
        'requests_list': requests_list,
    }

    return render(
        request,
        'accounts/lecturer_dashboard.html',
        context
    )


# ==================================================
# CHALLENGE D: CREATE INTERNSHIP REQUEST
# ==================================================

@login_required
def request_create(request):

    if request.user.role_label != 'Student':
        raise PermissionDenied

    if request.method == 'POST':
        form = InternshipRequestForm(request.POST)

        if form.is_valid():
            internship_request = form.save(commit=False)

            internship_request.student = request.user
            internship_request.save()

            messages.success(
                request,
                'Your internship request has been submitted.'
            )

            return redirect('dashboard')

    else:
        form = InternshipRequestForm()

    return render(
        request,
        'accounts/request_form.html',
        {'form': form}
    )


# ==================================================
# INTERNSHIP REQUEST DETAILS
# ==================================================

@login_required
def request_detail(request, request_id):

    internship_request = get_object_or_404(
        InternshipRequest.objects.select_related(
            'student',
            'reviewed_by'
        ),
        pk=request_id
    )

    # Students can only view their own requests
    if (
        request.user.role_label == 'Student'
        and internship_request.student_id != request.user.id
    ):
        raise PermissionDenied

    # Only recognized roles can access this page
    if request.user.role_label not in (
        'Student',
        'Lecturer',
        'Admin'
    ):
        raise PermissionDenied

    context = {
        'request_obj': internship_request,
    }

    return render(
        request,
        'accounts/request_detail.html',
        context
    )


# ==================================================
# LECTURER: APPROVE OR REJECT INTERNSHIP REQUEST
# ==================================================

@login_required
def review_request(request, request_id):

    is_lecturer = request.user.groups.filter(
        name='Lecturer'
    ).exists()

    is_admin = (
        request.user.is_superuser
        or request.user.groups.filter(name='Admin').exists()
    )

    if not (is_lecturer or is_admin):
        raise PermissionDenied

    internship_request = get_object_or_404(
        InternshipRequest,
        pk=request_id
    )

    if request.method == 'POST':

        action = request.POST.get('action')
        note = request.POST.get('reviewer_note', '').strip()

        if action in (
            InternshipRequest.STATUS_APPROVED,
            InternshipRequest.STATUS_REJECTED
        ):

            internship_request.status = action
            internship_request.reviewed_by = request.user
            internship_request.reviewed_at = timezone.now()
            internship_request.reviewer_note = note

            internship_request.save()

            messages.success(
                request,
                f'Request marked {action.lower()}.'
            )

        else:
            messages.error(
                request,
                'Invalid review action.'
            )

    return redirect('lecturer_dashboard')
