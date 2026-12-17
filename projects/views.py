from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status as api_status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import (
    AllowAny,
    BasePermission,
    IsAdminUser,
    IsAuthenticated,
)
from rest_framework.response import Response

from .forms import ProjectForm
from .models import Project
from .serializers import (
    ProjectParticipationSerializer,
    ProjectSerializer,
    ProjectStatusSerializer,
)


class IsOwnerOrStaff(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.user.is_staff or obj.owner_id == request.user.id


class ProjectPagination(PageNumberPagination):
    page_size = 12


class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.select_related("owner").prefetch_related("participants")
    serializer_class = ProjectSerializer
    pagination_class = ProjectPagination

    def get_permissions(self):
        if self.action == "destroy":
            permissions = [IsAdminUser()]
        elif self.action in {"update", "partial_update"}:
            permissions = [IsAuthenticated(), IsOwnerOrStaff()]
        elif self.action in {"create", "complete", "toggle_participate"}:
            permissions = [IsAuthenticated()]
        else:
            permissions = [AllowAny()]
        return permissions

    def perform_create(self, serializer):
        project = serializer.save(owner=self.request.user)
        project.participants.add(self.request.user)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def complete(self, request, pk=None):
        project = self.get_object()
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
        return Response(
            {"status": "ok", "project_status": serializer.data["status"]}
        )

    @action(
        detail=True,
        methods=["post"],
        url_path="toggle-participate",
        permission_classes=[IsAuthenticated],
    )
    def toggle_participate(self, request, pk=None):
        project = self.get_object()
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


project_detail_api = ProjectViewSet.as_view({"get": "retrieve"})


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
    if request.GET.get("format") == "json":
        return project_detail_api(request, pk=pk)
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related("participants"),
        pk=pk,
    )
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
