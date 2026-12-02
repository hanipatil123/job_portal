from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from employer.models import EmployerProfile, Job, Application
from portal_admin.models import JobCategory
from .models import JobSeekerProfile

User = get_user_model()


@override_settings(PASSWORD_HASHERS=[
    'django.contrib.auth.hashers.MD5PasswordHasher'
])
class JobSeekerTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.password = 'CareerTest@1234'

        cls.user = User.objects.create_user(
            username='testseeker',
            email='seeker@example.com',
            password=cls.password
        )

        cls.profile = JobSeekerProfile.objects.create(
            user=cls.user
        )

        employer_user = User.objects.create_user(
            username='testcompany'
        )

        cls.employer = EmployerProfile.objects.create(
            user=employer_user,
            company_name='Test Company',
            company_email='company@example.com',
            company_phone='9876543210',
            is_approved=True
        )

        cls.category = JobCategory.objects.create(
            name='IT & Software'
        )

        cls.job = Job.objects.create(
            employer=cls.employer,
            category=cls.category,
            title='Python Developer',
            company_name='Test Company',
            location='Pune',
            job_type='Full Time',
            salary='30000',
            description='Develop web applications',
            requirements='Python and Django'
        )

    # Homepage

    def test_homepage(self):

        response = self.client.get(
            reverse('home')
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.job.title)

    # User registration

    def test_registration(self):

        response = self.client.post(
            reverse('register'),
            {
                'first_name': 'New',
                'last_name': 'Candidate',
                'username': 'newcandidate',
                'email': 'new@example.com',
                'password1': self.password,
                'password2': self.password
            }
        )

        self.assertRedirects(
            response,
            reverse('profile')
        )

        self.assertTrue(
            JobSeekerProfile.objects.filter(
                user__username='newcandidate'
            ).exists()
        )

    # User login

    def test_login(self):

        response = self.client.post(
            reverse('login'),
            {
                'username': self.user.username,
                'password': self.password
            }
        )

        self.assertRedirects(
            response,
            reverse('dashboard')
        )

    # Dashboard authentication

    def test_dashboard_requires_login(self):

        response = self.client.get(
            reverse('dashboard')
        )

        self.assertRedirects(
            response,
            reverse('login') + '?next=/dashboard/'
        )

    # Dashboard

    def test_dashboard(self):

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('dashboard')
        )

        self.assertEqual(response.status_code, 200)

    # Profile update and resume upload

    def test_profile_and_resume_upload(self):

        self.client.force_login(self.user)

        with TemporaryDirectory() as media:

            with self.settings(MEDIA_ROOT=media):

                resume = SimpleUploadedFile(
                    'resume.pdf',
                    b'%PDF-1.4 test',
                    content_type='application/pdf'
                )

                response = self.client.post(
                    reverse('profile'),
                    {
                        'first_name': 'Test',
                        'last_name': 'Candidate',
                        'email': self.user.email,
                        'phone': '9876543211',
                        'location': 'Pune',
                        'headline': 'Python Developer',
                        'skills': 'Python, Django',
                        'experience': 'Fresher',
                        'bio': 'Looking for a job',
                        'resume': resume
                    }
                )

                self.assertRedirects(
                    response,
                    reverse('profile')
                )

                self.profile.refresh_from_db()

                self.assertEqual(
                    self.profile.skills,
                    'Python, Django'
                )

                self.assertTrue(
                    self.profile.resume.storage.exists(
                        self.profile.resume.name
                    )
                )

    # Search jobs

    def test_job_search(self):

        response = self.client.get(
            reverse('jobs'),
            {
                'q': 'Python',
                'location': 'Pune'
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            list(response.context['jobs']),
            [self.job]
        )

        response = self.client.get(
            reverse('jobs'),
            {'q': 'Accountant'}
        )

        self.assertEqual(
            response.context['jobs'].count(),
            0
        )

    # Job details

    def test_job_detail(self):

        response = self.client.get(
            reverse(
                'job_detail',
                args=[self.job.pk]
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['job'],
            self.job
        )

    # Resume required before applying

    def test_apply_without_resume(self):

        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                'apply',
                args=[self.job.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse('profile')
        )

        self.assertFalse(
            Application.objects.filter(
                applicant=self.user
            ).exists()
        )

    # Apply for job and prevent duplicate application

    def test_apply_and_prevent_duplicate(self):

        self.client.force_login(self.user)

        self.profile.resume = 'resumes/test.pdf'
        self.profile.save()

        url = reverse(
            'apply',
            args=[self.job.pk]
        )

        for _ in range(2):

            response = self.client.post(url)

            self.assertRedirects(
                response,
                reverse('applications')
            )

        apps = Application.objects.filter(
            job=self.job,
            applicant=self.user
        )

        self.assertEqual(apps.count(), 1)

        self.assertEqual(
            apps.get().resume.name,
            self.profile.resume.name
        )

        self.assertEqual(
            apps.get().status,
            'pending'
        )

    # Application status

    def test_application_status(self):

        application = Application.objects.create(
            job=self.job,
            applicant=self.user
        )

        self.client.force_login(self.employer.user)

        response = self.client.post(
            reverse(
                'employer:update_status',
                args=[application.pk]
            ),
            {'status': 'shortlisted'}
        )

        self.assertEqual(response.status_code, 302)

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('applications')
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['apps'][0].status,
            'shortlisted'
        )

    # Closed job should not be available

    def test_closed_job_not_available(self):

        self.job.status = 'closed'
        self.job.save()

        response = self.client.get(
            reverse('jobs')
        )

        self.assertNotIn(
            self.job,
            response.context['jobs']
        )

        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                'apply',
                args=[self.job.pk]
            )
        )

        self.assertEqual(response.status_code, 404)

    # Unapproved employer jobs should not be visible

    def test_unapproved_employer_job_not_available(self):

        self.employer.is_approved = False
        self.employer.save()

        response = self.client.get(
            reverse('jobs')
        )

        self.assertNotIn(
            self.job,
            response.context['jobs']
        )

        response = self.client.get(
            reverse(
                'job_detail',
                args=[self.job.pk]
            )
        )

        self.assertEqual(response.status_code, 404)

    # Logout

    def test_logout(self):

        self.client.force_login(self.user)

        response = self.client.post(
            reverse('logout')
        )

        self.assertRedirects(
            response,
            reverse('home')
        )

        self.assertNotIn(
            '_auth_user_id',
            self.client.session
        )


    # Regression coverage for integration review (issue #8).
    def test_expired_job_not_available(self):
        from datetime import timedelta
        from django.utils import timezone

        self.job.application_deadline = timezone.localdate() - timedelta(days=1)
        self.job.save()
        self.assertNotIn(self.job, self.client.get(reverse('jobs')).context['jobs'])
        self.assertEqual(self.client.get(reverse('job_detail', args=[self.job.pk])).status_code, 404)
        self.client.force_login(self.user)
        self.profile.resume = 'resumes/test.pdf'
        self.profile.save()
        self.assertEqual(self.client.post(reverse('apply', args=[self.job.pk])).status_code, 404)
        self.assertFalse(Application.objects.filter(job=self.job, applicant=self.user).exists())

    def test_deadline_today_job_available(self):
        from django.utils import timezone

        self.job.application_deadline = timezone.localdate()
        self.job.save()
        self.assertIn(self.job, self.client.get(reverse('jobs')).context['jobs'])
        self.client.force_login(self.user)
        self.profile.resume = 'resumes/test.pdf'
        self.profile.save()
        self.assertRedirects(self.client.post(reverse('apply', args=[self.job.pk])), reverse('applications'))
        self.assertTrue(Application.objects.filter(job=self.job, applicant=self.user).exists())

    def test_rejected_employer_job_not_available(self):
        self.employer.is_rejected = True
        self.employer.save()
        self.assertNotIn(self.job, self.client.get(reverse('jobs')).context['jobs'])
        self.assertEqual(self.client.get(reverse('job_detail', args=[self.job.pk])).status_code, 404)
        self.client.force_login(self.user)
        self.profile.resume = 'resumes/test.pdf'
        self.profile.save()
        self.assertEqual(self.client.post(reverse('apply', args=[self.job.pk])).status_code, 404)
        self.assertFalse(Application.objects.filter(job=self.job, applicant=self.user).exists())

    def test_dashboard_application_counters(self):
        Application.objects.create(job=self.job, applicant=self.user, status='pending')
        for status in ('shortlisted', 'rejected'):
            job = Job.objects.create(employer=self.employer, title=status, location='Pune',
                                     description='Test', requirements='Test')
            Application.objects.create(job=job, applicant=self.user, status=status)
        other = User.objects.create_user(username='otherseeker')
        Application.objects.create(job=self.job, applicant=other, status='pending')
        self.client.force_login(self.user)
        response = self.client.get(reverse('dashboard'))
        for key, expected in {'total': 3, 'pending': 1, 'shortlisted': 1, 'rejected': 1}.items():
            self.assertEqual(response.context[key], expected)
        self.assertEqual(len(response.context['apps']), 3)

    def test_company_name_on_job_listing(self):
        self.assertContains(self.client.get(reverse('jobs')), self.employer.company_name)

    def test_company_name_on_job_detail(self):
        self.assertContains(self.client.get(reverse('job_detail', args=[self.job.pk])), self.employer.company_name)

    def test_company_name_on_applications(self):
        Application.objects.create(job=self.job, applicant=self.user)
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse('applications')), self.employer.company_name)

    def test_job_type_filter(self):
        self.assertIn(self.job, self.client.get(reverse('jobs'), {'type': 'Full Time'}).context['jobs'])
        self.assertNotIn(self.job, self.client.get(reverse('jobs'), {'type': 'Internship'}).context['jobs'])
