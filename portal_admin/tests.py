from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from .models import JobCategory
from employer.models import EmployerProfile, Job


class AdminModuleTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        cls.admin_user = User.objects.create_superuser(
            username="testadmin",
            email="admin@example.com",
            password="TestPass123!"
        )

        cls.normal_user = User.objects.create_user(
            username="testuser",
            password="TestPass123!"
        )

        cls.employer_user = User.objects.create_user(
            username="testemployer",
            password="TestPass123!"
        )

        cls.category = JobCategory.objects.create(
            name="IT & Software",
            description="Software development jobs"
        )

        cls.employer = EmployerProfile.objects.create(
            user=cls.employer_user,
            company_name="Test Company",
            company_email="company@example.com",
            company_phone="9876543210",
            company_address="Pune",
            company_description="Software company",
            is_approved=False,
            is_rejected=False
        )

    def create_job(self):
        return Job.objects.create(
            employer=self.employer,
            category=self.category,
            title="Python Developer",
            company_name="Test Company",
            location="Pune",
            job_type="Full Time",
            salary="40000",
            description="Python development",
            requirements="Python and Django",
            vacancies=1,
            status="active"
        )

    def job_data(self, title="Django Developer"):
        return {
            "employer": self.employer.pk,
            "category": self.category.pk,
            "title": title,
            "company_name": "Test Company",
            "location": "Pune",
            "job_type": "Full Time",
            "salary": "40000",
            "experience": "Fresher",
            "vacancies": 2,
            "qualification": "Any Graduate",
            "skills_required": "Python, Django",
            "description": "Software development",
            "requirements": "Basic Python knowledge",
            "status": "active"
        }

    # Admin authentication

    def test_admin_login_page(self):
        response = self.client.get(
            reverse("portal_admin:login")
        )
        self.assertEqual(response.status_code, 200)

    def test_admin_dashboard(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(
            reverse("portal_admin:dashboard")
        )
        self.assertEqual(response.status_code, 200)

    def test_normal_user_cannot_access_dashboard(self):
        self.client.force_login(self.normal_user)

        response = self.client.get(
            reverse("portal_admin:dashboard")
        )
        self.assertEqual(response.status_code, 302)

    def test_normal_user_cannot_access_users(self):
        self.client.force_login(self.normal_user)

        response = self.client.get(
            reverse("portal_admin:users")
        )
        self.assertEqual(response.status_code, 302)

    def test_guest_cannot_access_jobs(self):
        response = self.client.get(
            reverse("portal_admin:jobs")
        )
        self.assertEqual(response.status_code, 302)

    # Category management

    def test_category_list(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(
            reverse("portal_admin:categories")
        )
        self.assertEqual(response.status_code, 200)

    def test_add_category(self):
        self.client.force_login(self.admin_user)

        response = self.client.post(
            reverse("portal_admin:category_add"),
            {
                "name": "Finance",
                "description": "Finance jobs"
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            JobCategory.objects.filter(
                name="Finance"
            ).exists()
        )

    def test_edit_category(self):
        self.client.force_login(self.admin_user)

        response = self.client.post(
            reverse(
                "portal_admin:category_edit",
                args=[self.category.pk]
            ),
            {
                "name": "Software Development",
                "description": "Updated category"
            }
        )

        self.assertEqual(response.status_code, 302)

        self.category.refresh_from_db()

        self.assertEqual(
            self.category.name,
            "Software Development"
        )

    def test_delete_category(self):
        self.client.force_login(self.admin_user)

        response = self.client.post(
            reverse(
                "portal_admin:category_delete",
                args=[self.category.pk]
            )
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            JobCategory.objects.filter(
                pk=self.category.pk
            ).exists()
        )

    def test_category_delete_requires_post(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(
            reverse(
                "portal_admin:category_delete",
                args=[self.category.pk]
            )
        )

        self.assertEqual(response.status_code, 405)

        self.assertTrue(
            JobCategory.objects.filter(
                pk=self.category.pk
            ).exists()
        )

    # Employer management

    def test_approve_employer(self):
        self.client.force_login(self.admin_user)

        response = self.client.post(
            reverse(
                "portal_admin:approve_employer",
                args=[self.employer.pk]
            )
        )

        self.assertEqual(response.status_code, 302)

        self.employer.refresh_from_db()

        self.assertTrue(self.employer.is_approved)
        self.assertFalse(self.employer.is_rejected)

    def test_reject_employer(self):
        self.client.force_login(self.admin_user)

        response = self.client.post(
            reverse(
                "portal_admin:reject_employer",
                args=[self.employer.pk]
            )
        )

        self.assertEqual(response.status_code, 302)

        self.employer.refresh_from_db()

        self.assertFalse(self.employer.is_approved)
        self.assertTrue(self.employer.is_rejected)

    def test_employer_approval_requires_post(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(
            reverse(
                "portal_admin:approve_employer",
                args=[self.employer.pk]
            )
        )

        self.assertEqual(response.status_code, 405)

        self.employer.refresh_from_db()

        self.assertFalse(self.employer.is_approved)
        self.assertFalse(self.employer.is_rejected)

    # Job management

    def test_jobs_page(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(
            reverse("portal_admin:jobs")
        )

        self.assertEqual(response.status_code, 200)

    def test_add_job(self):
        self.client.force_login(self.admin_user)

        self.employer.is_approved = True
        self.employer.save()

        response = self.client.post(
            reverse("portal_admin:job_add"),
            self.job_data()
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Job.objects.filter(
                title="Django Developer",
                employer=self.employer
            ).exists()
        )

    def test_edit_job(self):
        self.client.force_login(self.admin_user)

        self.employer.is_approved = True
        self.employer.save()

        job = self.create_job()

        response = self.client.post(
            reverse(
                "portal_admin:job_edit",
                args=[job.pk]
            ),
            self.job_data("Senior Python Developer")
        )

        self.assertEqual(response.status_code, 302)

        job.refresh_from_db()

        self.assertEqual(
            job.title,
            "Senior Python Developer"
        )

    def test_delete_job(self):
        self.client.force_login(self.admin_user)

        job = self.create_job()
        job_id = job.pk

        response = self.client.post(
            reverse(
                "portal_admin:job_delete",
                args=[job_id]
            )
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            Job.objects.filter(pk=job_id).exists()
        )

    def test_close_job(self):
        self.client.force_login(self.admin_user)

        job = self.create_job()

        response = self.client.post(
            reverse(
                "portal_admin:job_change_status",
                args=[job.pk]
            ),
            {"status": "closed"}
        )

        self.assertEqual(response.status_code, 302)

        job.refresh_from_db()

        self.assertEqual(job.status, "closed")

    def test_activate_job(self):
        self.client.force_login(self.admin_user)

        job = self.create_job()
        job.status = "closed"
        job.save()

        response = self.client.post(
            reverse(
                "portal_admin:job_change_status",
                args=[job.pk]
            ),
            {"status": "active"}
        )

        self.assertEqual(response.status_code, 302)

        job.refresh_from_db()

        self.assertEqual(job.status, "active")

    # Reports

    def test_reports_page(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(
            reverse("portal_admin:reports")
        )

        self.assertEqual(response.status_code, 200)

    # Issue #10: AI-assisted regression tests

    def test_admin_login_with_valid_credentials(self):
        response = self.client.post(reverse("portal_admin:login"), {
            "username": self.admin_user.username,
            "password": "TestPass123!",
        })
        self.assertRedirects(response, reverse("portal_admin:dashboard"))
        self.assertEqual(self.client.session.get("_auth_user_id"),
                         str(self.admin_user.pk))

    def test_admin_login_rejects_non_staff_credentials(self):
        response = self.client.post(reverse("portal_admin:login"), {
            "username": self.normal_user.username,
            "password": "TestPass123!",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["error"],
                         "Invalid credentials or admin access denied.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_admin_logout_requires_post(self):
        self.client.force_login(self.admin_user)
        url = reverse("portal_admin:logout")
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)
        self.assertRedirects(self.client.post(url), reverse("portal_admin:login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_non_staff_cannot_create_category(self):
        self.client.force_login(self.normal_user)
        response = self.client.post(reverse("portal_admin:category_add"), {
            "name": "Unauthorized Category", "description": "Test",
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(JobCategory.objects.filter(name="Unauthorized Category").exists())

    def test_guest_cannot_delete_category(self):
        response = self.client.post(reverse("portal_admin:category_delete", args=[self.category.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(JobCategory.objects.filter(pk=self.category.pk).exists())

    def test_employer_cannot_approve_own_profile(self):
        self.client.force_login(self.employer_user)
        response = self.client.post(reverse("portal_admin:approve_employer", args=[self.employer.pk]))
        self.assertEqual(response.status_code, 302)
        self.employer.refresh_from_db()
        self.assertFalse(self.employer.is_approved)
        self.assertFalse(self.employer.is_rejected)

    def test_non_staff_cannot_delete_job(self):
        job = self.create_job()
        self.client.force_login(self.normal_user)
        response = self.client.post(reverse("portal_admin:job_delete", args=[job.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Job.objects.filter(pk=job.pk).exists())

    def test_invalid_job_status_does_not_change_job(self):
        job = self.create_job()
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse("portal_admin:job_change_status", args=[job.pk]),
                                    {"status": "invalid-status"})
        self.assertRedirects(response, reverse("portal_admin:jobs"))
        job.refresh_from_db()
        self.assertEqual(job.status, "active")

    def test_approval_after_rejection_clears_rejected_flag(self):
        self.employer.is_rejected = True
        self.employer.save(update_fields=["is_rejected"])
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse("portal_admin:approve_employer", args=[self.employer.pk]))
        self.assertRedirects(response, reverse("portal_admin:employers"))
        self.employer.refresh_from_db()
        self.assertTrue(self.employer.is_approved)
        self.assertFalse(self.employer.is_rejected)

    def test_rejection_after_approval_clears_approved_flag(self):
        self.employer.is_approved = True
        self.employer.save(update_fields=["is_approved"])
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse("portal_admin:reject_employer", args=[self.employer.pk]))
        self.assertRedirects(response, reverse("portal_admin:employers"))
        self.employer.refresh_from_db()
        self.assertFalse(self.employer.is_approved)
        self.assertTrue(self.employer.is_rejected)

    # Issue #10: AI-assisted cross-module integration regression tests

    def test_admin_job_category_persists_on_create_and_edit(self):
        self.client.force_login(self.admin_user)
        self.employer.is_approved = True
        self.employer.save(update_fields=["is_approved"])
        response = self.client.post(reverse("portal_admin:job_add"), self.job_data())
        self.assertRedirects(response, reverse("portal_admin:jobs"))
        job = Job.objects.get(title="Django Developer", employer=self.employer)
        self.assertEqual(job.category_id, self.category.pk)

        other = JobCategory.objects.create(name="QA Engineering")
        data = self.job_data("Updated Django Developer")
        data["category"] = other.pk
        response = self.client.post(reverse("portal_admin:job_edit", args=[job.pk]), data)
        self.assertRedirects(response, reverse("portal_admin:jobs"))
        job.refresh_from_db()
        self.assertEqual(job.category_id, other.pk)
        self.assertEqual(job.title, "Updated Django Developer")

    def test_admin_job_form_only_offers_eligible_employers(self):
        self.client.force_login(self.admin_user)
        url = reverse("portal_admin:job_add")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["form"].fields["employer"].queryset.filter(
            pk=self.employer.pk).exists())

        self.client.post(reverse("portal_admin:approve_employer", args=[self.employer.pk]))
        response = self.client.get(url)
        self.assertTrue(response.context["form"].fields["employer"].queryset.filter(
            pk=self.employer.pk).exists())

        self.client.post(reverse("portal_admin:reject_employer", args=[self.employer.pk]))
        response = self.client.get(url)
        self.assertFalse(response.context["form"].fields["employer"].queryset.filter(
            pk=self.employer.pk).exists())
        response = self.client.post(url, self.job_data())
        self.assertEqual(response.status_code, 200)
        self.assertIn("employer", response.context["form"].errors)
        self.assertFalse(Job.objects.filter(employer=self.employer).exists())

    def test_admin_category_is_available_to_employer_and_saved(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse("portal_admin:category_add"), {
            "name": "QA Shared Category", "description": "Integration test",
        })
        self.assertRedirects(response, reverse("portal_admin:categories"))
        category = JobCategory.objects.get(name="QA Shared Category")
        response = self.client.post(reverse("portal_admin:approve_employer", args=[self.employer.pk]))
        self.assertRedirects(response, reverse("portal_admin:employers"))

        self.client.force_login(self.employer_user)
        url = reverse("employer:add_job")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].fields["category"].queryset.filter(
            pk=category.pk).exists())
        data = self.job_data("Employer Integration Job")
        data.pop("employer")
        data.pop("status")
        data["category"] = category.pk
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse("employer:dashboard"))
        job = Job.objects.get(title="Employer Integration Job", employer=self.employer)
        self.assertEqual(job.category_id, category.pk)

    def test_admin_approval_and_rejection_change_public_job_availability(self):
        job = self.create_job()
        detail = reverse("job_detail", args=[job.pk])
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse("portal_admin:approve_employer", args=[self.employer.pk]))
        self.assertRedirects(response, reverse("portal_admin:employers"))
        self.client.logout()
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.assertIn(job, self.client.get(reverse("jobs")).context["jobs"])

        self.client.force_login(self.admin_user)
        response = self.client.post(reverse("portal_admin:reject_employer", args=[self.employer.pk]))
        self.assertRedirects(response, reverse("portal_admin:employers"))
        self.client.logout()
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertNotIn(job, self.client.get(reverse("jobs")).context["jobs"])

    def test_admin_close_and_reopen_change_public_job_availability(self):
        self.employer.is_approved = True
        self.employer.save(update_fields=["is_approved"])
        job = self.create_job()
        detail = reverse("job_detail", args=[job.pk])
        status_url = reverse("portal_admin:job_change_status", args=[job.pk])
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.client.force_login(self.admin_user)
        self.assertRedirects(self.client.post(status_url, {"status": "closed"}),
                             reverse("portal_admin:jobs"))
        self.client.logout()
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertNotIn(job, self.client.get(reverse("jobs")).context["jobs"])

        self.client.force_login(self.admin_user)
        self.assertRedirects(self.client.post(status_url, {"status": "active"}),
                             reverse("portal_admin:jobs"))
        self.client.logout()
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.assertIn(job, self.client.get(reverse("jobs")).context["jobs"])

    def test_deleting_shared_category_preserves_employer_job(self):
        job = self.create_job()
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse("portal_admin:category_delete", args=[self.category.pk]))
        self.assertRedirects(response, reverse("portal_admin:categories"))
        self.assertFalse(JobCategory.objects.filter(pk=self.category.pk).exists())
        job.refresh_from_db()
        self.assertIsNone(job.category_id)
