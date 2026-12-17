from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status as api_status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .forms import ProjectForm
from .models import Project
from .serializers import (
    ProjectParticipationSerializer,
    ProjectSerializer,
    ProjectStatusSerializer,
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
@api_view(["GET"])
@permission_classes([AllowAny])
def project_detail(request, pk):
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related("participants"),
        pk=pk,
    )
    if request.query_params.get("format") == "json":
        return Response(ProjectSerializer(project).data)
    return render(
        request._request, "projects/project-details.html", {"project": project}
    )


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


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def project_complete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.user != project.owner:
        return Response(
            {"status": "error", "message": "Недостаточно прав."},
            status=api_status.HTTP_403_FORBIDDEN,
        )
    if project.status != Project.Status.OPEN:
        return Response(
            {"status": "error", "message": "Проект уже завершён."},
            status=api_status.HTTP_400_BAD_REQUEST,
        )
    serializer = ProjectStatusSerializer(
        project,
        data={"status": Project.Status.CLOSED},
        partial=True,
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"status": "ok", "project_status": serializer.data["status"]})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def project_toggle_participate(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.user == project.owner:
        return Response(
            {"status": "error", "message": "Автор уже участвует в проекте."},
            status=api_status.HTTP_400_BAD_REQUEST,
        )
    participating = project.participants.filter(pk=request.user.pk).exists()
    if participating:
        project.participants.remove(request.user)
    else:
        if project.status != Project.Status.OPEN:
            return Response(
                {
                    "status": "error",
                    "message": "Нельзя присоединиться к завершённому проекту.",
                },
                status=api_status.HTTP_400_BAD_REQUEST,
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
    return Response(payload)
