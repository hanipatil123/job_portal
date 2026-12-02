from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from portal_admin.models import JobCategory
from .models import Application, EmployerProfile, Job


class EmployerValidationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user(username='review_employer', email='review@example.com')
        cls.profile = EmployerProfile.objects.create(
            user=cls.user, company_name='Review Company',
            company_email='company@example.com', company_phone='9876543210',
            is_approved=True,
        )
        cls.candidate = User.objects.create_user(username='review_candidate')
        cls.category = JobCategory.objects.create(name='Engineering')

    def setUp(self):
        self.client.force_login(self.user)

    def job_data(self, **changes):
        data = {
            'title': 'Python Developer', 'company_name': 'Review Company',
            'category': self.category.pk, 'location': 'Pune',
            'job_type': 'Full Time', 'salary': '30000', 'vacancies': 1,
            'description': 'Develop web applications', 'requirements': 'Python',
        }
        data.update(changes)
        return data

    def create_job(self):
        return Job.objects.create(
            employer=self.profile, title='Existing Job', category=self.category,
            company_name='Review Company', location='Pune',
            description='Development', requirements='Python',
        )

    def test_past_deadline_is_rejected(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        response = self.client.post(reverse('employer:add_job'),
                                    self.job_data(application_deadline=yesterday.isoformat()))
        self.assertEqual(response.status_code, 200)
        self.assertIn('application_deadline', response.context['form'].errors)
        self.assertFalse(Job.objects.filter(employer=self.profile).exists())

    def test_today_and_future_deadlines_are_saved(self):
        for days in (0, 7):
            with self.subTest(days=days):
                deadline = timezone.localdate() + timedelta(days=days)
                response = self.client.post(reverse('employer:add_job'), self.job_data(
                    title=f'Job {days}', application_deadline=deadline.isoformat()))
                self.assertRedirects(response, reverse('employer:dashboard'))
                job = Job.objects.get(employer=self.profile, title=f'Job {days}')
                self.assertEqual(job.application_deadline, deadline)
                self.assertEqual(job.category_id, self.category.pk)

    def test_blank_deadline_is_allowed(self):
        response = self.client.post(reverse('employer:add_job'), self.job_data(application_deadline=''))
        self.assertRedirects(response, reverse('employer:dashboard'))
        self.assertIsNone(Job.objects.get(employer=self.profile).application_deadline)

    def test_zero_and_negative_vacancies_are_rejected(self):
        for vacancies in (0, -1):
            with self.subTest(vacancies=vacancies):
                response = self.client.post(reverse('employer:add_job'), self.job_data(vacancies=vacancies))
                self.assertEqual(response.status_code, 200)
                self.assertIn('vacancies', response.context['form'].errors)
                self.assertFalse(Job.objects.filter(employer=self.profile).exists())

    def test_duplicate_email_is_rejected_case_insensitively(self):
        self.client.logout()
        response = self.client.post(reverse('employer:register'), {
            'username': 'duplicate_review', 'email': 'REVIEW@example.com',
            'company_name': 'Another Company', 'company_email': 'other@example.com',
            'company_phone': '9876543211', 'password1': 'CareerTest@1234',
            'password2': 'CareerTest@1234',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['form'].errors)
        self.assertFalse(get_user_model().objects.filter(username='duplicate_review').exists())

    def test_rejected_employer_cannot_post(self):
        self.profile.is_approved = False
        self.profile.is_rejected = True
        self.profile.save()
        response = self.client.post(reverse('employer:add_job'), self.job_data())
        self.assertRedirects(response, reverse('employer:dashboard'))
        self.assertFalse(Job.objects.filter(employer=self.profile).exists())

    def test_invalid_application_status_does_not_change_database(self):
        job = self.create_job()
        application = Application.objects.create(job=job, applicant=self.candidate)
        response = self.client.post(reverse('employer:update_status', args=[application.pk]),
                                    {'status': 'unknown'})
        self.assertRedirects(response, reverse('employer:applicants', args=[job.pk]))
        application.refresh_from_db()
        self.assertEqual(application.status, 'pending')

    def test_cannot_update_another_employers_application(self):
        job = self.create_job()
        application = Application.objects.create(job=job, applicant=self.candidate)
        other = get_user_model().objects.create_user(username='other_review_employer')
        EmployerProfile.objects.create(user=other, company_name='Other Company',
                                       company_email='other@example.com', company_phone='9876543211',
                                       is_approved=True)
        self.client.force_login(other)
        response = self.client.post(reverse('employer:update_status', args=[application.pk]),
                                    {'status': 'shortlisted'})
        self.assertEqual(response.status_code, 404)
        application.refresh_from_db()
        self.assertEqual(application.status, 'pending')

    def test_application_status_requires_post(self):
        job = self.create_job()
        application = Application.objects.create(job=job, applicant=self.candidate)
        response = self.client.get(reverse('employer:update_status', args=[application.pk]))
        self.assertEqual(response.status_code, 405)
        application.refresh_from_db()
        self.assertEqual(application.status, 'pending')

    def test_non_employer_cannot_access_dashboard(self):
        self.client.force_login(self.candidate)
        response = self.client.get(reverse('employer:dashboard'))
        self.assertEqual(response.status_code, 404)
