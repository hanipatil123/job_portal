from functools import wraps

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import JobSeekerProfile
from .forms import RegisterForm, LoginForm, ProfileForm

from employer.models import (
    EmployerProfile,
    Job as EmployerJob,
    Application as EmployerApplication
)


# User role

def get_user_role(user):

    if user.is_staff or user.is_superuser:
        return "admin"

    if EmployerProfile.objects.filter(user=user).exists():
        return "employer"

    return "job_seeker"


def role_dashboard(user):

    role = get_user_role(user)

    if role == "admin":
        return "portal_admin:dashboard"

    if role == "employer":
        return "employer:dashboard"

    return "dashboard"


# Role-based access

def seeker_required(view_func):

    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if get_user_role(request.user) != "job_seeker":

            messages.warning(
                request,
                "Please use your assigned dashboard."
            )

            return redirect(role_dashboard(request.user))

        return view_func(request, *args, **kwargs)

    return wrapper


# Available jobs

def available_jobs():

    return EmployerJob.objects.filter(
        employer__is_approved=True,
        employer__is_rejected=False,
        status="active"
    ).filter(
        Q(application_deadline__isnull=True) |
        Q(application_deadline__gte=timezone.localdate())
    ).select_related(
        "employer"
    ).order_by("-created_at")


# Home page

def home(request):

    jobs = available_jobs()

    context = {
        "jobs": jobs[:6],

        "job_count": jobs.count(),

        "company_count": jobs.order_by().values(
            "employer_id"
        ).distinct().count(),

        "successful_applications":
            EmployerApplication.objects.count(),

        "job_types": EmployerJob.JOB_TYPE_CHOICES,
    }

    return render(
        request,
        "job_seeker/home.html",
        context
    )


# Registration

def register_view(request):

    if request.user.is_authenticated:
        return redirect(role_dashboard(request.user))

    form = RegisterForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        user = form.save()

        JobSeekerProfile.objects.get_or_create(
            user=user
        )

        login(request, user)

        messages.success(
            request,
            "Welcome! Complete your profile."
        )

        return redirect("profile")

    return render(
        request,
        "job_seeker/auth.html",
        {
            "form": form,
            "mode": "register",
        }
    )


# Login

def login_view(request):

    if request.user.is_authenticated:
        return redirect(role_dashboard(request.user))

    form = LoginForm(
        request,
        data=request.POST or None
    )

    if request.method == "POST" and form.is_valid():

        user = form.get_user()

        login(request, user)

        return redirect(role_dashboard(user))

    return render(
        request,
        "job_seeker/auth.html",
        {
            "form": form,
            "mode": "login",
        }
    )


# Logout

@require_POST
def logout_view(request):

    logout(request)

    return redirect("home")


# Job listing and search

def jobs(request):

    qs = available_jobs()

    q = request.GET.get("q", "").strip()
    loc = request.GET.get("location", "").strip()
    kind = request.GET.get("type", "").strip()

    if q:

        qs = qs.filter(
            Q(title__icontains=q)
            | Q(company_name__icontains=q)
            | Q(employer__company_name__icontains=q)
            | Q(description__icontains=q)
            | Q(skills_required__icontains=q)
        )

    if loc:

        qs = qs.filter(
            location__icontains=loc
        )

    if kind:

        qs = qs.filter(
            job_type=kind
        )

    return render(
        request,
        "job_seeker/jobs.html",
        {
            "jobs": qs,
            "q": q,
            "location": loc,
            "selected_type": kind,
            "types": EmployerJob.JOB_TYPE_CHOICES,
        }
    )


# Job details

def job_detail(request, pk):

    job = get_object_or_404(
        available_jobs(),
        pk=pk
    )

    applied = False

    if request.user.is_authenticated:

        applied = EmployerApplication.objects.filter(
            job=job,
            applicant=request.user
        ).exists()

    return render(
        request,
        "job_seeker/detail.html",
        {
            "job": job,
            "applied": applied,
        }
    )


# Job seeker dashboard

@seeker_required
def dashboard(request):

    apps = EmployerApplication.objects.filter(
        applicant=request.user
    ).select_related(
        "job",
        "job__employer"
    ).order_by("-applied_at")

    recommendations = available_jobs()[:3]

    context = {
        "apps": apps[:5],

        "total": apps.count(),

        "pending": apps.filter(
            status="pending"
        ).count(),

        "shortlisted": apps.filter(
            status="shortlisted"
        ).count(),

        "rejected": apps.filter(
            status="rejected"
        ).count(),

        "recommendations": recommendations,
    }

    return render(
        request,
        "job_seeker/dashboard.html",
        context
    )


# Profile management

@seeker_required
def profile(request):

    obj, _ = JobSeekerProfile.objects.get_or_create(
        user=request.user
    )

    form = ProfileForm(
        request.POST or None,
        request.FILES or None,
        instance=obj
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Profile updated successfully."
        )

        return redirect("profile")

    return render(
        request,
        "job_seeker/profile.html",
        {
            "form": form,
            "profile": obj,
        }
    )


# Apply for job

@seeker_required
def apply(request, pk):

    job = get_object_or_404(
        available_jobs(),
        pk=pk
    )

    if EmployerApplication.objects.filter(
        job=job,
        applicant=request.user
    ).exists():

        messages.info(
            request,
            "You have already applied for this job."
        )

        return redirect("applications")

    profile, _ = JobSeekerProfile.objects.get_or_create(
        user=request.user
    )

    if not profile.resume:

        messages.warning(
            request,
            "Please upload your resume before applying."
        )

        return redirect("profile")

    if request.method == "POST":

        application, created = (
            EmployerApplication.objects.get_or_create(
                job=job,
                applicant=request.user,
                defaults={
                    "resume": profile.resume.name
                }
            )
        )

        if created:

            messages.success(
                request,
                "Application submitted successfully!"
            )

        else:

            messages.info(
                request,
                "You have already applied."
            )

        return redirect("applications")

    return render(
        request,
        "job_seeker/apply.html",
        {
            "job": job,
            "profile": profile,
        }
    )


# My applications

@seeker_required
def applications(request):

    apps = EmployerApplication.objects.filter(
        applicant=request.user
    ).select_related(
        "job",
        "job__employer"
    ).order_by("-applied_at")

    return render(
        request,
        "job_seeker/applications.html",
        {
            "apps": apps,
        }
    )