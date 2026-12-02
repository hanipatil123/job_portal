from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import user_passes_test
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.db.models import Count, Q
from django import forms

from .models import JobCategory
from .forms import JobCategoryForm

from employer.models import EmployerProfile, Job as EmployerJob


# Admin access validation

def admin_required(view_func):

    return user_passes_test(
        lambda user: (
            user.is_authenticated
            and user.is_active
            and user.is_staff
        ),
        login_url="portal_admin:login"
    )(view_func)


# Admin job form

class AdminEmployerJobForm(forms.ModelForm):

    class Meta:

        model = EmployerJob

        fields = [
            "employer",
            "title",
            "company_name",
            "category",
            "description",
            "location",
            "job_type",
            "salary",
            "experience",
            "vacancies",
            "qualification",
            "skills_required",
            "application_deadline",
            "requirements",
        ]

        widgets = {
            "application_deadline": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"type": "date"}
            )
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["category"].queryset = (
            JobCategory.objects.order_by("name")
        )

        self.fields["category"].empty_label = (
            "Select Job Category"
        )

        allowed = Q(
            is_approved=True,
            is_rejected=False
        )

        if self.instance.pk and self.instance.employer_id:

            allowed |= Q(
                pk=self.instance.employer_id
            )

        self.fields["employer"].queryset = (
            EmployerProfile.objects.filter(
                allowed
            ).distinct()
        )


# Admin login

def admin_login(request):

    if (
        request.user.is_authenticated
        and request.user.is_active
        and request.user.is_staff
    ):

        return redirect("portal_admin:dashboard")

    error = None

    if request.method == "POST":

        username = request.POST.get(
            "username", ""
        ).strip()

        password = request.POST.get(
            "password", ""
        )

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if (
            user is not None
            and user.is_active
            and user.is_staff
        ):

            login(request, user)

            return redirect("portal_admin:dashboard")

        error = "Invalid credentials or admin access denied."

    return render(
        request,
        "portal_admin/login.html",
        {"error": error}
    )


# Admin logout

@require_POST
def admin_logout(request):

    logout(request)

    return redirect("portal_admin:login")


# Admin dashboard

@admin_required
def dashboard(request):

    User = get_user_model()

    context = {

        "total_users": User.objects.count(),

        "total_categories": JobCategory.objects.count(),

        "total_employers": EmployerProfile.objects.count(),

        "total_jobs": EmployerJob.objects.count(),

        "active_jobs": EmployerJob.objects.filter(
            status="active"
        ).count(),

        "pending_employers": EmployerProfile.objects.filter(
            is_approved=False,
            is_rejected=False
        ).count(),

        "approved_employers": EmployerProfile.objects.filter(
            is_approved=True,
            is_rejected=False
        ).count(),

        "rejected_employers": EmployerProfile.objects.filter(
            is_rejected=True
        ).count(),
    }

    return render(
        request,
        "portal_admin/dashboard.html",
        context
    )


# Registered users

@admin_required
def user_list(request):

    User = get_user_model()

    users = User.objects.all().order_by(
        "-date_joined"
    )

    return render(
        request,
        "portal_admin/users.html",
        {"users": users}
    )


# Job categories

@admin_required
def category_list(request):

    categories = JobCategory.objects.all().order_by(
        "name"
    )

    return render(
        request,
        "portal_admin/categories.html",
        {"categories": categories}
    )


# Add category

@admin_required
def category_add(request):

    form = JobCategoryForm(
        request.POST or None
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Category added successfully."
        )

        return redirect("portal_admin:categories")

    return render(
        request,
        "portal_admin/category_form.html",
        {
            "form": form,
            "title": "Add Job Category"
        }
    )


# Edit category

@admin_required
def category_edit(request, pk):

    category = get_object_or_404(
        JobCategory,
        pk=pk
    )

    form = JobCategoryForm(
        request.POST or None,
        instance=category
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Category updated successfully."
        )

        return redirect("portal_admin:categories")

    return render(
        request,
        "portal_admin/category_form.html",
        {
            "form": form,
            "title": "Edit Job Category"
        }
    )


# Delete category

@admin_required
@require_POST
def category_delete(request, pk):

    category = get_object_or_404(
        JobCategory,
        pk=pk
    )

    category.delete()

    messages.success(
        request,
        "Category deleted successfully."
    )

    return redirect("portal_admin:categories")


# Employers list

@admin_required
def employer_list(request):

    employers = EmployerProfile.objects.select_related(
        "user"
    ).order_by("-id")

    return render(
        request,
        "portal_admin/employers.html",
        {"employers": employers}
    )


# Approve employer

@admin_required
@require_POST
def approve_employer(request, pk):

    employer = get_object_or_404(
        EmployerProfile,
        pk=pk
    )

    employer.is_approved = True

    employer.is_rejected = False

    employer.save(
        update_fields=[
            "is_approved",
            "is_rejected"
        ]
    )

    messages.success(
        request,
        "Employer approved successfully."
    )

    return redirect("portal_admin:employers")


# Reject employer

@admin_required
@require_POST
def reject_employer(request, pk):

    employer = get_object_or_404(
        EmployerProfile,
        pk=pk
    )

    employer.is_approved = False

    employer.is_rejected = True

    employer.save(
        update_fields=[
            "is_approved",
            "is_rejected"
        ]
    )

    messages.success(
        request,
        "Employer rejected successfully."
    )

    return redirect("portal_admin:employers")


# All job postings

@admin_required
def job_list(request):

    jobs = EmployerJob.objects.select_related(
        "employer"
    ).annotate(
        applicant_count=Count("applications")
    ).order_by("-created_at")

    return render(
        request,
        "portal_admin/jobs.html",
        {"jobs": jobs}
    )


# Add new job

@admin_required
def job_add(request):

    form = AdminEmployerJobForm(
        request.POST or None
    )

    if request.method == "POST" and form.is_valid():

        job = form.save(commit=False)

        if not job.company_name:

            job.company_name = job.employer.company_name

        job.status = "active"

        job.save()

        messages.success(
            request,
            "Job added successfully."
        )

        return redirect("portal_admin:jobs")

    return render(
        request,
        "portal_admin/job_form.html",
        {
            "form": form,
            "title": "Add New Job"
        }
    )


# Edit job

@admin_required
def job_edit(request, pk):

    job = get_object_or_404(
        EmployerJob,
        pk=pk
    )

    form = AdminEmployerJobForm(
        request.POST or None,
        instance=job
    )

    if request.method == "POST" and form.is_valid():

        updated_job = form.save(commit=False)

        if not updated_job.company_name:

            updated_job.company_name = (
                updated_job.employer.company_name
            )

        updated_job.save()

        messages.success(
            request,
            "Job updated successfully."
        )

        return redirect("portal_admin:jobs")

    return render(
        request,
        "portal_admin/job_form.html",
        {
            "form": form,
            "title": "Edit Job"
        }
    )


# Activate or close job

@admin_required
@require_POST
def job_change_status(request, pk):

    job = get_object_or_404(
        EmployerJob,
        pk=pk
    )

    new_status = request.POST.get(
        "status", ""
    ).strip().lower()

    if new_status not in ["active", "closed"]:

        messages.error(
            request,
            "Invalid job status."
        )

        return redirect("portal_admin:jobs")

    job.status = new_status

    job.save(update_fields=["status"])

    job.refresh_from_db()

    messages.success(
        request,
        f"Job status updated to {job.status}."
    )

    return redirect("portal_admin:jobs")


# Delete job

@admin_required
@require_POST
def job_delete(request, pk):

    job = get_object_or_404(
        EmployerJob,
        pk=pk
    )

    title = job.title

    job.delete()

    messages.success(
        request,
        f"Job '{title}' deleted successfully."
    )

    return redirect("portal_admin:jobs")


# Admin reports

@admin_required
def reports(request):

    User = get_user_model()

    context = {

        "total_users": User.objects.count(),

        "total_employers": EmployerProfile.objects.count(),

        "total_categories": JobCategory.objects.count(),

        "total_jobs": EmployerJob.objects.count(),

        "pending_employers": EmployerProfile.objects.filter(
            is_approved=False,
            is_rejected=False
        ).count(),

        "approved_employers": EmployerProfile.objects.filter(
            is_approved=True,
            is_rejected=False
        ).count(),

        "rejected_employers": EmployerProfile.objects.filter(
            is_rejected=True
        ).count(),

        "active_jobs": EmployerJob.objects.filter(
            status="active"
        ).count(),

        "closed_jobs": EmployerJob.objects.filter(
            status="closed"
        ).count(),
    }

    return render(
        request,
        "portal_admin/reports.html",
        context
    )