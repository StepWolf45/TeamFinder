from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "",
        RedirectView.as_view(url="/project/list/", permanent=False),
        name="home",
    ),
    path("users/", include("users.urls")),
    path("projects/", include("projects.urls")),
    path("project/list/", include("projects.urls_list")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
