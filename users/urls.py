from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    path("list/", views.participant_list, name="list"),
    path("register/", views.register, name="register"),
    path("login/", views.login, name="login"),
    path("logout/", views.logout, name="logout"),
    path("edit-profile/", views.edit_profile, name="edit-profile"),
    path("change-password/", views.change_password, name="change-password"),
    path("skills/", views.skill_suggestions, name="skill-suggestions"),
    path("<int:pk>/", views.user_detail, name="detail"),
    path("<int:pk>/skills/add/", views.add_skill, name="add-skill"),
    path(
        "<int:pk>/skills/<int:skill_pk>/remove/",
        views.remove_skill,
        name="remove-skill",
    ),
]
