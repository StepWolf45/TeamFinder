import json
from urllib.parse import urlencode

from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .forms import LoginForm, ProfileForm, RegistrationForm, StyledPasswordChangeForm
from .models import Skill, User


def register(request):
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Регистрация завершена. Теперь вы можете войти.")
        return redirect("users:login")
    return render(request, "users/register.html", {"form": form})


def login(request):
    if request.user.is_authenticated:
        return redirect("projects:list")
    form = LoginForm(request, request.POST or None)
    if request.method == "POST" and form.is_valid():
        auth_login(request, form.get_user())
        return redirect("projects:list")
    return render(request, "users/login.html", {"form": form})


@require_GET
def logout(request):
    auth_logout(request)
    return redirect("projects:list")


@login_required
def edit_profile(request):
    form = ProfileForm(
        request.POST or None,
        request.FILES or None,
        instance=request.user,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Профиль обновлён.")
        return redirect("users:detail", pk=request.user.pk)
    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    form = StyledPasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Пароль изменён.")
        return redirect("users:detail", pk=request.user.pk)
    return render(request, "users/change_password.html", {"form": form})


@ensure_csrf_cookie
def user_detail(request, pk):
    profile = get_object_or_404(
        User.objects.prefetch_related(
            "skills",
            "owned_projects__participants",
            "participated_projects__participants",
        ),
        pk=pk,
    )
    active_tab = request.GET.get("tab", "owned")
    if active_tab not in {"owned", "participating"}:
        active_tab = "owned"
    projects = (
        profile.participated_projects.all()
        if active_tab == "participating"
        else profile.owned_projects.all()
    )
    return render(
        request,
        "users/user-details.html",
        {"user": profile, "projects": projects, "active_tab": active_tab},
    )


def participant_list(request):
    participants = User.objects.prefetch_related("skills")
    active_skill = request.GET.get("skill", "").strip()
    if active_skill:
        participants = participants.filter(skills__name=active_skill).distinct()
    paginator = Paginator(participants, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    query_prefix = ""
    if active_skill:
        query_prefix = f"{urlencode({'skill': active_skill})}&"
    context = {
        "participants": page_obj.object_list,
        "page_obj": page_obj,
        "all_skills": Skill.objects.order_by("name").values_list("name", flat=True),
        "active_skill": active_skill,
        "query_prefix": query_prefix,
    }
    return render(request, "users/participants.html", context)


@require_GET
def skill_suggestions(request):
    query = request.GET.get("q", "").strip()
    skills = Skill.objects.none()
    if query:
        skills = Skill.objects.filter(name__istartswith=query).order_by("name")[:10]
    return JsonResponse(list(skills.values("id", "name")), safe=False)


def _skill_request_data(request):
    if request.content_type == "application/json":
        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None
        return data if isinstance(data, dict) else None
    return request.POST


@login_required
@require_POST
def add_skill(request, pk):
    profile = get_object_or_404(User, pk=pk)
    if request.user != profile:
        return JsonResponse(
            {"status": "error", "message": "Недостаточно прав."}, status=403
        )
    data = _skill_request_data(request)
    if data is None:
        return JsonResponse(
            {"status": "error", "message": "Некорректный JSON."}, status=400
        )
    skill_id = data.get("skill_id")
    name = (data.get("name") or "").strip()
    created = False
    if skill_id:
        try:
            skill = get_object_or_404(Skill, pk=int(skill_id))
        except (TypeError, ValueError):
            return JsonResponse(
                {"status": "error", "message": "Некорректный id навыка."}, status=400
            )
    elif name:
        if len(name) > 124:
            return JsonResponse(
                {"status": "error", "message": "Название навыка слишком длинное."},
                status=400,
            )
        try:
            with transaction.atomic():
                skill = Skill.objects.filter(name__iexact=name).first()
                if skill is None:
                    skill = Skill.objects.create(name=name)
                    created = True
        except IntegrityError:
            skill = get_object_or_404(Skill, name__iexact=name)
    else:
        return JsonResponse(
            {"status": "error", "message": "Передайте skill_id или name."}, status=400
        )
    added = not profile.skills.filter(pk=skill.pk).exists()
    if added:
        profile.skills.add(skill)
    return JsonResponse(
        {
            "id": skill.pk,
            "name": skill.name,
            "skill_id": skill.pk,
            "created": created,
            "added": added,
        }
    )


@login_required
@require_POST
def remove_skill(request, pk, skill_pk):
    profile = get_object_or_404(User, pk=pk)
    if request.user != profile:
        return JsonResponse(
            {"status": "error", "message": "Недостаточно прав."}, status=403
        )
    skill = get_object_or_404(Skill, pk=skill_pk)
    if not profile.skills.filter(pk=skill.pk).exists():
        return JsonResponse(
            {"status": "error", "message": "Этот навык не добавлен в профиль."},
            status=404,
        )
    profile.skills.remove(skill)
    return JsonResponse({"status": "ok", "removed": True, "skill_id": skill.pk})
