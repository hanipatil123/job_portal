
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Django Default Admin
    path("admin/", admin.site.urls),

    # Piyusha Custom Admin Module
    path("portal-admin/", include("portal_admin.urls")),

    # Job Seeker Module
    path("", include("job_seeker.urls")),

    # Employer Module
    path("employer/", include("employer.urls")),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
