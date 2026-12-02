from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from portal_admin.models import JobCategory
from .models import EmployerProfile, Job, Application


class EmployerTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        cls.password = 'CareerTest@1234'

        cls.user = User.objects.create_user(
            username='testemployer',
            password=cls.password
        )

        cls.profile = EmployerProfile.objects.create(
            user=cls.user,
            company_name='Test Company',
            company_email='company@example.com',
            company_phone='9876543210'
        )

        cls.candidate = User.objects.create_user(
            username='candidate',
            password=cls.password
        )

        cls.category = JobCategory.objects.create(
            name='IT & Software'
        )

    def job_data(self):
        return {
            'title': 'Python Developer',
            'company_name': 'Test Company',
            'category': self.category.pk,
            'location': 'Pune',
            'job_type': 'Full Time',
            'salary': '30000',
            'experience': 'Fresher',
            'vacancies': 2,
            'qualification': 'Graduate',
            'skills_required': 'Python, Django',
            'description': 'Develop web applications',
            'requirements': 'Basic Python knowledge'
        }

    def approve_employer(self):
        self.profile.is_approved = True
        self.profile.save()
        self.client.force_login(self.user)

    def create_job(self):
        data = self.job_data()
        data['category'] = self.category

        return Job.objects.create(
            employer=self.profile,
            **data
        )

    # Employer registration

    def test_registration(self):
        response = self.client.post(
            reverse('employer:register'),
            {
                'username': 'newemployer',
                'email': 'new@example.com',
                'company_name': 'New Company',
                'company_email': 'newcompany@example.com',
                'company_phone': '9876543211',
                'password1': self.password,
                'password2': self.password
            }
        )

        self.assertRedirects(
            response,
            reverse('employer:login')
        )

        profile = EmployerProfile.objects.get(
            user__username='newemployer'
        )

        self.assertFalse(profile.is_approved)

    # Employer login

    def test_login(self):
        response = self.client.post(
            reverse('employer:login'),
            {
                'username': self.user.username,
                'password': self.password
            }
        )

        self.assertRedirects(
            response,
            reverse('employer:dashboard')
        )

    # Dashboard

    def test_dashboard(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse('employer:dashboard')
        )

        self.assertEqual(response.status_code, 200)

    # Update company profile

    def test_update_profile(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('employer:profile'),
            {
                'company_name': 'Updated Company',
                'company_email': 'company@example.com',
                'company_phone': '9876543210',
                'company_address': 'Pune',
                'company_description': 'Software company'
            }
        )

        self.assertRedirects(
            response,
            reverse('employer:dashboard')
        )

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.company_name,
            'Updated Company'
        )

    # Employer approval validation

    def test_unapproved_employer_cannot_post_job(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('employer:add_job'),
            self.job_data()
        )

        self.assertRedirects(
            response,
            reverse('employer:dashboard')
        )

        self.assertFalse(
            Job.objects.filter(
                employer=self.profile
            ).exists()
        )

    # Post new job

    def test_add_job(self):
        self.approve_employer()

        response = self.client.post(
            reverse('employer:add_job'),
            self.job_data()
        )

        self.assertRedirects(
            response,
            reverse('employer:dashboard')
        )

        job = Job.objects.get(
            employer=self.profile
        )

        self.assertEqual(
            job.title,
            'Python Developer'
        )

        self.assertEqual(
            job.category,
            self.category
        )

    # Edit job

    def test_edit_job(self):
        self.approve_employer()

        job = self.create_job()

        data = self.job_data()
        data['title'] = 'Django Developer'

        response = self.client.post(
            reverse(
                'employer:edit_job',
                args=[job.pk]
            ),
            data
        )

        self.assertRedirects(
            response,
            reverse('employer:dashboard')
        )

        job.refresh_from_db()

        self.assertEqual(
            job.title,
            'Django Developer'
        )

    # Delete job

    def test_delete_job(self):
        self.approve_employer()

        job = self.create_job()

        response = self.client.post(
            reverse(
                'employer:delete_job',
                args=[job.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse('employer:dashboard')
        )

        self.assertFalse(
            Job.objects.filter(
                pk=job.pk
            ).exists()
        )

    # View applicants

    def test_view_applicants(self):
        self.approve_employer()

        job = self.create_job()

        Application.objects.create(
            job=job,
            applicant=self.candidate
        )

        response = self.client.get(
            reverse(
                'employer:applicants',
                args=[job.pk]
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            self.candidate.username
        )

    # Shortlist and reject applicants

    def test_update_application_status(self):
        self.approve_employer()

        job = self.create_job()

        application = Application.objects.create(
            job=job,
            applicant=self.candidate
        )

        for status in ['shortlisted', 'rejected']:

            response = self.client.post(
                reverse(
                    'employer:update_status',
                    args=[application.pk]
                ),
                {'status': status}
            )

            self.assertRedirects(
                response,
                reverse(
                    'employer:applicants',
                    args=[job.pk]
                )
            )

            application.refresh_from_db()

            self.assertEqual(
                application.status,
                status
            )

    # Job ownership validation

    def test_cannot_edit_another_employers_job(self):
        job = self.create_job()

        EmployerProfile.objects.create(
            user=self.candidate,
            company_name='Other Company',
            company_email='other@example.com',
            company_phone='9876543212',
            is_approved=True
        )

        self.client.force_login(self.candidate)

        response = self.client.get(
            reverse(
                'employer:edit_job',
                args=[job.pk]
            )
        )

        self.assertEqual(response.status_code, 404)

    # Logout

    def test_logout(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('employer:logout')
        )

        self.assertRedirects(
            response,
            reverse('employer:login')
        )

        self.assertNotIn(
            '_auth_user_id',
            self.client.session
        )