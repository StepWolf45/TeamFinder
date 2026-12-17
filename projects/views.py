from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from .forms import ProjectForm
from .models import Project
from .serializers import (
    ProjectCompleteSerializer,
    ProjectParticipationSerializer,
    ProjectSerializer,
)


def project_list(request):
    projects = Project.objects.select_related("owner").prefetch_related("participants")
    paginator = Paginator(projects, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "projects/project_list.html",
        {"projects": page_obj.object_list, "page_obj": page_obj, "query_prefix": ""},
    )


@ensure_csrf_cookie
def project_detail(request, pk):
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related("participants"),
        pk=pk,
    )
    if request.GET.get("format") == "json":
        return JsonResponse(ProjectSerializer(project).data)
    return render(request, "projects/project-details.html", {"project": project})


@login_required
def project_create(request):
    return _project_form(request)


@login_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.user != project.owner and not request.user.is_staff:
        raise PermissionDenied
    return _project_form(request, project)


def _project_form(request, project=None):
    is_edit = project is not None
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        saved_project = form.save(commit=False)
        if not is_edit:
            saved_project.owner = request.user
        saved_project.save()
        form.save_m2m()
        if not is_edit:
            saved_project.participants.add(request.user)
        return redirect("projects:detail", pk=saved_project.pk)
    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": is_edit, "project": project},
    )


@login_required
@require_POST
def project_complete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.user != project.owner:
        return JsonResponse(
            {"status": "error", "message": "Недостаточно прав."}, status=403
        )
    if project.status != Project.Status.OPEN:
        return JsonResponse(
            {"status": "error", "message": "Проект уже завершён."}, status=400
        )
    project.status = Project.Status.CLOSED
    project.save(update_fields=("status",))
    payload = ProjectCompleteSerializer(
        {"status": "ok", "project_status": project.status}
    ).data
    return JsonResponse(payload)


@login_required
@require_POST
def project_toggle_participate(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.user == project.owner:
        return JsonResponse(
            {"status": "error", "message": "Автор уже участвует в проекте."},
            status=400,
        )
    participating = project.participants.filter(pk=request.user.pk).exists()
    if participating:
        project.participants.remove(request.user)
    else:
        if project.status != Project.Status.OPEN:
            return JsonResponse(
                {
                    "status": "error",
                    "message": "Нельзя присоединиться к завершённому проекту.",
                },
                status=400,
            )
        project.participants.add(request.user)
    participating = not participating
    payload = ProjectParticipationSerializer(
        {
            "status": "ok",
            "participant": participating,
            "participating": participating,
            "participants_count": project.participants.count(),
        }
    ).data
    return JsonResponse(payload)
