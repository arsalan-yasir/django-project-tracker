from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, F, Prefetch, Q
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Membership, Organization, Project, Task
from .permissions import OrganizationRolePermission
from .serializers import OrganizationMemberSerializer, OrganizationSerializer, ProjectSerializer, TaskSerializer


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "tracker/dashboard.html"


class OrganizationListView(generics.ListAPIView):
    serializer_class = OrganizationSerializer

    def get_queryset(self):
        return (
            Organization.objects.filter(memberships__user=self.request.user)
            .annotate(role=F("memberships__role"))
            .order_by("name")
        )


class OrganizationScopedMixin:
    permission_classes = (OrganizationRolePermission,)
    _membership = False

    def get_organization(self):
        if not hasattr(self, "_organization"):
            self._organization = get_object_or_404(
                Organization.objects.all(), pk=self.kwargs["organization_pk"]
            )
        return self._organization

    def get_membership(self):
        if self._membership is False:
            self._membership = Membership.objects.filter(
                organization=self.get_organization(), user=self.request.user
            ).only("id", "role").first()
        return self._membership


class ProjectListCreateView(OrganizationScopedMixin, generics.ListCreateAPIView):
    serializer_class = ProjectSerializer
    write_roles = (Membership.Role.ADMIN,)

    def get_queryset(self):
        assigned_tasks = (
            Task.objects.exclude(assigned_to=None)
            .select_related("assigned_to")
            .only("project_id", "assigned_to_id", "assigned_to__username")
        )
        return (
            Project.objects.filter(organization=self.get_organization())
            .annotate(open_task_count=Count("tasks", filter=Q(tasks__status=Task.Status.OPEN)))
            .prefetch_related(Prefetch("tasks", queryset=assigned_tasks, to_attr="assigned_task_rows"))
        )

    def perform_create(self, serializer):
        serializer.save(organization=self.get_organization())


class OrganizationMemberListView(OrganizationScopedMixin, generics.ListAPIView):
    serializer_class = OrganizationMemberSerializer

    def get_queryset(self):
        return (
            Membership.objects.filter(organization=self.get_organization())
            .select_related("user")
            .order_by("user__username")
        )


class ProjectScopedMixin(OrganizationScopedMixin):
    def get_project(self):
        if not hasattr(self, "_project"):
            self._project = get_object_or_404(
                Project.objects.select_related("organization"),
                pk=self.kwargs["project_pk"],
                organization_id=self.kwargs["organization_pk"],
            )
        return self._project


class TaskListCreateView(ProjectScopedMixin, generics.ListCreateAPIView):
    serializer_class = TaskSerializer

    def get_queryset(self):
        queryset = Task.objects.filter(project=self.get_project()).select_related("assigned_to")
        task_status = self.request.query_params.get("status")
        assignee = self.request.query_params.get("assignee")
        if task_status:
            if task_status not in Task.Status.values:
                raise ValidationError({"status": f"Choose one of: {', '.join(Task.Status.values)}."})
            queryset = queryset.filter(status=task_status)
        if assignee:
            try:
                queryset = queryset.filter(assigned_to_id=int(assignee))
            except ValueError as exc:
                raise ValidationError({"assignee": "Must be a user ID."}) from exc
        return queryset

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "project": self.get_project()}

    def perform_create(self, serializer):
        serializer.save(project=self.get_project())


class TaskDetailView(ProjectScopedMixin, generics.RetrieveUpdateAPIView):
    serializer_class = TaskSerializer
    lookup_url_kwarg = "task_pk"

    def get_queryset(self):
        return Task.objects.filter(project=self.get_project()).select_related("assigned_to")

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "project": self.get_project()}


class TaskDoneView(ProjectScopedMixin, APIView):
    def post(self, request, *args, **kwargs):
        task = get_object_or_404(Task, pk=kwargs["task_pk"], project=self.get_project())
        task.status = Task.Status.DONE
        task.save(update_fields=("status",))
        serializer = TaskSerializer(task, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)
