from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from .forms import (
    LoginForm,
    ProfileForm,
    RegistrationForm,
    StyledPasswordChangeForm,
)
from .models import Skill, User


def register(request):
    if request.user.is_authenticated:
        return redirect("projects:list")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("users:login")
    return render(request, "users/register.html", {"form": form})


def login(request):
    if request.user.is_authenticated:
        return redirect("projects:list")
    form = LoginForm(request, request.POST or None)
    if request.method == "POST" and form.is_valid():
        auth_login(request, form.get_user())
        next_url = request.GET.get("next")
        if next_url and url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}
        ):
            return redirect(next_url)
        return redirect("projects:list")
    return render(request, "users/login.html", {"form": form})


@login_required
@require_GET
def logout(request):
    auth_logout(request)
    return redirect("projects:list")


def participant_list(request):
    participants = (
        User.objects.filter(is_active=True)
        .prefetch_related("skills")
        .order_by("-date_joined", "-id")
    )
    active_skill = request.GET.get("skill", "").strip()
    if active_skill:
        participants = participants.filter(skills__name=active_skill).distinct()
    paginator = Paginator(participants, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "users/participants.html",
        {
            "participants": page_obj,
            "page_obj": page_obj,
            "all_skills": Skill.objects.order_by("name"),
            "active_skill": active_skill,
        },
    )


def user_detail(request, pk):
    profile_user = get_object_or_404(
        User.objects.prefetch_related("skills", "owned_projects__participants"),
        pk=pk,
    )
    return render(
        request,
        "users/user-details.html",
        {"user": profile_user, "profile_user": profile_user},
    )


@login_required
def edit_profile(request):
    form = ProfileForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("users:detail", pk=request.user.pk)
    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    form = StyledPasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        return redirect("users:detail", pk=request.user.pk)
    return render(request, "users/change_password.html", {"form": form})


def skill_autocomplete(request):
    query = request.GET.get("q", "").strip()
    skills = Skill.objects.filter(name__istartswith=query).order_by("name")[:10]
    return JsonResponse(list(skills.values("id", "name")), safe=False)


@login_required
@require_POST
def skill_add(request, pk):
    profile_user = get_object_or_404(User, pk=pk)
    if request.user != profile_user:
        return JsonResponse(
            {"status": "error", "message": "Недостаточно прав."}, status=403
        )

    skill_id = request.POST.get("skill_id")
    name = request.POST.get("name", "").strip()
    if skill_id:
        skill = get_object_or_404(Skill, pk=skill_id)
        created = False
    else:
        if not name:
            return JsonResponse(
                {"status": "error", "message": "Введите название навыка."}, status=400
            )
        if len(name) > 124:
            return JsonResponse(
                {"status": "error", "message": "Название навыка слишком длинное."},
                status=400,
            )
        with transaction.atomic():
            skill, created = Skill.objects.get_or_create(
                name__iexact=name, defaults={"name": name}
            )

    added = not profile_user.skills.filter(pk=skill.pk).exists()
    profile_user.skills.add(skill)
    return JsonResponse(
        {"skill_id": skill.pk, "created": created, "added": added}
    )


@login_required
@require_POST
def skill_remove(request, pk, skill_pk):
    profile_user = get_object_or_404(User, pk=pk)
    if request.user != profile_user:
        return JsonResponse(
            {"status": "error", "message": "Недостаточно прав."}, status=403
        )
    skill = get_object_or_404(Skill, pk=skill_pk)
    if not profile_user.skills.filter(pk=skill.pk).exists():
        return JsonResponse(
            {"status": "error", "message": "Этого навыка нет в профиле."}, status=404
        )
    profile_user.skills.remove(skill)
    return JsonResponse({"status": "ok", "skill_id": skill.pk, "removed": True})
