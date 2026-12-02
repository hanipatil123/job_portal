from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.db import transaction

from employer.models import EmployerProfile, Job
from portal_admin.models import JobCategory

User = get_user_model()


class Command(BaseCommand):

    help = "Create sample jobs for local project demonstration"

    @transaction.atomic
    def handle(self, *args, **kwargs):

        categories = [
            "IT & Software",
            "Finance",
            "Human Resources",
            "Marketing",
            "Data Entry"
        ]

        for name in categories:
            JobCategory.objects.get_or_create(name=name)

        user, created = User.objects.get_or_create(
            username="careerconnect_demo_employer",
            defaults={"email": "demo@example.com"}
        )

        if created:
            user.set_unusable_password()
            user.save()

        employer, _ = EmployerProfile.objects.get_or_create(
            user=user,
            defaults={
                "company_name": "CareerConnect Demo Company",
                "company_email": "demo@example.com",
                "company_phone": "0000000000",
                "company_address": "Pune",
                "company_description": "Sample company for demonstration",
                "is_approved": True,
                "is_rejected": False
            }
        )

        if not employer.is_approved or employer.is_rejected:
            raise CommandError("Demo employer is not approved.")

        entries = [
            (
                "Python Developer",
                "IT & Software",
                "Pune",
                "Full Time",
                "30000 per month",
                "Develop web applications using Python and Django.",
                "Python, Django, SQLite"
            ),
            (
                "Frontend Developer",
                "IT & Software",
                "Mumbai",
                "Full Time",
                "35000 per month",
                "Design responsive websites and interfaces.",
                "HTML, CSS, JavaScript"
            ),
            (
                "HR Intern",
                "Human Resources",
                "Pune",
                "Internship",
                "15000 per month",
                "Assist with recruitment and candidate management.",
                "Communication and recruitment skills"
            ),
            (
                "Digital Marketing Executive",
                "Marketing",
                "Mumbai",
                "Full Time",
                "25000 per month",
                "Manage digital marketing campaigns.",
                "SEO and social media"
            ),
            (
                "Data Entry Operator",
                "Data Entry",
                "Pune",
                "Part Time",
                "12000 per month",
                "Maintain and update company records.",
                "MS Excel and typing skills"
            ),
            (
                "Junior Accountant",
                "Finance",
                "Nashik",
                "Full Time",
                "22000 per month",
                "Maintain accounts and financial records.",
                "Accounting and Excel"
            )
        ]

        count = 0

        for title, category, location, kind, salary, description, skills in entries:

            job_category = JobCategory.objects.get(
                name=category
            )

            job, created = Job.objects.get_or_create(
                title=title,
                employer=employer,
                defaults={
                    "company_name": employer.company_name,
                    "category": job_category,
                    "location": location,
                    "job_type": kind,
                    "salary": salary,
                    "description": description,
                    "requirements": skills,
                    "skills_required": skills,
                    "experience": "Fresher",
                    "qualification": "Graduate",
                    "vacancies": 2,
                    "status": "active"
                }
            )

            if created:
                count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Created {count} sample jobs successfully."
            )
        )