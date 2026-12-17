from django.urls import path

from . import views

app_name = "projects"

urlpatterns = [
    path("list/", views.project_list, name="list"),
    path("create-project/", views.project_create, name="create"),
    path("<int:pk>/", views.project_detail, name="detail"),
    path("<int:pk>/edit/", views.project_edit, name="edit"),
    path(
        "<int:pk>/complete/",
        views.ProjectViewSet.as_view({"post": "complete"}),
        name="complete",
    ),
    path(
        "<int:pk>/toggle-participate/",
        views.ProjectViewSet.as_view({"post": "toggle_participate"}),
        name="toggle-participate",
    ),
]
