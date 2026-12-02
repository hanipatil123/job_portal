# CareerConnect - Online Job Portal

CareerConnect is a web-based job portal developed as a group project for our Python Full Stack Development course at Linkcode Technologies. The main purpose of this project is to connect job seekers with employers and manage the recruitment process online.

## Technologies Used

- Python
- Django
- HTML
- CSS
- JavaScript
- SQLite3
- Git and GitHub

## Project Modules

We divided the project into three modules, with one team member working on each module.

|  Member  |     Module |                      Work                                 |
| -------- | ---------- | --- ------------------------------------------------------|
| khushi   | Job Seeker | Registration, profile, resume upload and job applications |
| Hani     |   Employer | Company profile, job posting and applicant management     |
| Piyusha  |      Admin | Employer approval, categories, job management and reports |

### 1. Job Seeker Module

- User registration and login
- Create and update profile
- Upload resume
- Search and filter jobs
- View job details
- Apply for jobs
- Check application status

### 2. Employer Module

- Employer registration and login
- Manage company profile
- Post jobs after admin approval
- Edit and delete job postings
- View job applicants
- View applicant resumes
- Shortlist or reject applications

### 3. Admin Module

- Admin login and dashboard
- View registered users
- Approve or reject employers
- Add, edit and delete job categories
- Manage job postings
- Activate or close jobs
- View reports

## Project Structure

```
job_portal/
├── config/
├── job_seeker/
├── employer/
├── portal_admin/
├── templates/
├── static/
├── manage.py
├── requirements.txt
├── .gitignore
└── README.md
```

## How to Run the Project

Make sure Python and Git are installed on your system.

### 1. Clone the repository

```bash
git clone https://github.com/hanipatil123/job_portal.git
cd job_portal
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install requirements

```bash
pip install -r requirements.txt
```

### 5. Apply migrations

```bash
python manage.py migrate
```

### 6. Create a superuser

```bash
python manage.py createsuperuser
```

### 7. Run the server

```bash
python manage.py runserver
```

## Application Links

| Module | URL |
| --- | --- |
| Job Seeker | http://127.0.0.1:8000/ |
| Employer Registration | http://127.0.0.1:8000/employer/register/ |
| Employer Login | http://127.0.0.1:8000/employer/login/ |
| Admin Login | http://127.0.0.1:8000/portal-admin/login/ |

## How the Project Works

1. Admin logs in and creates job categories.
2. Employer registers on the website.
3. Admin approves the employer account.
4. Employer logs in and posts a job.
5. Job seeker registers and completes the profile.
6. Job seeker searches and applies for a job.
7. Employer views the applications and updates their status.
8. Job seeker checks the updated application status.

## Database

We used SQLite3 as the database for this project. User details, employer profiles, job seeker profiles, job categories, job postings and applications are stored using Django models.

All three modules are connected to the same database.

The db.sqlite3 file is automatically created after running migrations.

For a fresh installation, job categories, employers and jobs need to be added before testing the complete workflow.

## Team Collaboration

We developed this project as a team of three members. Each member was responsible for developing their assigned module.

We used GitHub for task assignment, code management, commits and pull requests. After completing our individual modules, we integrated them into a single Django project.

## Conclusion

Through this project, we learned how to develop a full-stack web application using Django, connect frontend and backend, manage a SQLite database and work together using Git and GitHub.

This project is developed for our Python Full Stack Development course and local demonstration.
