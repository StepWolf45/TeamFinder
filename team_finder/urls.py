from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "",
        RedirectView.as_view(pattern_name="projects:list", permanent=False),
        name="home",
    ),
    path("projects/", include("projects.urls")),
    path("users/", include("users.urls")),
    path(
        "project/list/",
        RedirectView.as_view(pattern_name="projects:list", permanent=False),
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
