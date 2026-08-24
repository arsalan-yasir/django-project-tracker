from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Membership, Organization, Project, Task

User = get_user_model()


class OrganizationSerializer(serializers.ModelSerializer):
    role = serializers.CharField(read_only=True)

    class Meta:
        model = Organization
        fields = ("id", "name", "role", "created_at")


class OrganizationMemberSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="user_id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Membership
        fields = ("id", "username", "role")


class ProjectSerializer(serializers.ModelSerializer):
    open_task_count = serializers.IntegerField(read_only=True)
    assignees = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = ("id", "organization", "name", "is_active", "created_at", "open_task_count", "assignees")
        read_only_fields = ("organization", "created_at", "open_task_count", "assignees")

    def get_assignees(self, obj):
        tasks = getattr(obj, "assigned_task_rows", ())
        return sorted({task.assigned_to.username for task in tasks if task.assigned_to_id})


class AssigneeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username")


class TaskSerializer(serializers.ModelSerializer):
    assigned_to_detail = AssigneeSerializer(source="assigned_to", read_only=True)

    class Meta:
        model = Task
        fields = (
            "id",
            "project",
            "title",
            "description",
            "assigned_to",
            "assigned_to_detail",
            "status",
            "due_date",
            "created_at",
        )
        read_only_fields = ("project", "created_at")

    def validate_assigned_to(self, user):
        project = self.context.get("project") or getattr(self.instance, "project", None)
        if (
            project
            and user
            and not Membership.objects.filter(
                organization=project.organization,
                user=user,
            ).exists()
        ):
            raise serializers.ValidationError("Assignee must belong to the project's organization.")
        return user

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Title cannot be blank.")
        return value
