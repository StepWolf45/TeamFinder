from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.login, name="login"),
    path("logout/", views.logout, name="logout"),
    path("list/", views.participant_list, name="list"),
    path("skills/", views.skill_autocomplete, name="skill_autocomplete"),
    path("edit-profile/", views.edit_profile, name="edit_profile"),
    path("edit/", views.edit_profile, name="edit_profile_alias"),
    path("change-password/", views.change_password, name="change_password"),
    path("<int:pk>/", views.user_detail, name="detail"),
    path("<int:pk>/skills/add", views.skill_add, name="skill_add"),
    path(
        "<int:pk>/skills/<int:skill_pk>/remove/",
        views.skill_remove,
        name="skill_remove",
    ),
]
