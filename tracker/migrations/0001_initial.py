import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="Organization",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=200)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ("name",)},
        ),
        migrations.CreateModel(
            name="Membership",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("role", models.CharField(choices=[("admin", "Admin"), ("member", "Member"), ("viewer", "Viewer")], default="viewer", max_length=10)),
                ("joined_at", models.DateTimeField(auto_now_add=True)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="memberships", to="tracker.organization")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="memberships", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddField(
            model_name="organization",
            name="users",
            field=models.ManyToManyField(related_name="organizations", through="tracker.Membership", to=settings.AUTH_USER_MODEL),
        ),
        migrations.CreateModel(
            name="Project",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=200)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="projects", to="tracker.organization")),
            ],
            options={"ordering": ("-created_at",)},
        ),
        migrations.CreateModel(
            name="Task",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=250)),
                ("description", models.TextField(blank=True)),
                ("status", models.CharField(choices=[("open", "Open"), ("in_progress", "In progress"), ("done", "Done")], default="open", max_length=20)),
                ("due_date", models.DateField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("assigned_to", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="assigned_tasks", to=settings.AUTH_USER_MODEL)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="tasks", to="tracker.project")),
            ],
            options={"ordering": ("status", "due_date", "-created_at")},
        ),
        migrations.AddConstraint(model_name="membership", constraint=models.UniqueConstraint(fields=("user", "organization"), name="unique_organization_membership")),
        migrations.AddIndex(model_name="membership", index=models.Index(fields=["organization", "role"], name="membership_org_role_idx")),
        migrations.AddConstraint(model_name="project", constraint=models.UniqueConstraint(fields=("organization", "name"), name="unique_project_name_per_org")),
        migrations.AddIndex(model_name="project", index=models.Index(fields=["organization", "is_active"], name="project_org_active_idx")),
        migrations.AddConstraint(model_name="task", constraint=models.CheckConstraint(condition=~models.Q(title=""), name="task_title_not_empty")),
        migrations.AddIndex(model_name="task", index=models.Index(fields=["project", "status"], name="task_project_status_idx")),
        migrations.AddIndex(model_name="task", index=models.Index(fields=["project", "assigned_to"], name="task_project_assignee_idx")),
    ]

