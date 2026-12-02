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