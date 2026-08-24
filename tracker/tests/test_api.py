from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from tracker.models import Membership, Organization, Project, Task


class TrackerAPITests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user("admin", password="password")
        self.viewer = user_model.objects.create_user("viewer", password="password")
        self.outsider = user_model.objects.create_user("outsider", password="password")
        self.organization = Organization.objects.create(name="Acme")
        Membership.objects.create(user=self.admin, organization=self.organization, role=Membership.Role.ADMIN)
        Membership.objects.create(user=self.viewer, organization=self.organization, role=Membership.Role.VIEWER)
        self.project = Project.objects.create(organization=self.organization, name="Launch")
        self.client = APIClient()

    def project_list_url(self):
        return reverse("tracker:project-list", args=(self.organization.pk,))

    def test_viewer_cannot_create_project(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(self.project_list_url(), {"name": "Forbidden"}, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Project.objects.filter(name="Forbidden").exists())

    def test_project_summary_has_fixed_query_count_and_correct_aggregates(self):
        Task.objects.create(project=self.project, title="One", assigned_to=self.admin)
        Task.objects.create(project=self.project, title="Two", assigned_to=self.admin, status=Task.Status.DONE)
        self.client.force_authenticate(self.admin)
        with self.assertNumQueries(4):  # organization, membership, aggregate projects, assignee prefetch
            response = self.client.get(self.project_list_url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]["open_task_count"], 1)
        self.assertEqual(response.data[0]["assignees"], ["admin"])

    def test_task_create_and_filter(self):
        self.client.force_authenticate(self.admin)
        url = reverse("tracker:task-list", args=(self.organization.pk, self.project.pk))
        created = self.client.post(url, {"title": "Ship API", "status": "open", "assigned_to": self.admin.pk}, format="json")
        self.assertEqual(created.status_code, 201)
        response = self.client.get(url, {"status": "open", "assignee": self.admin.pk})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([task["title"] for task in response.data], ["Ship API"])

    def test_outsider_cannot_access_tenant(self):
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.project_list_url()).status_code, 403)

    def test_members_endpoint_is_tenant_scoped(self):
        self.client.force_authenticate(self.admin)
        url = reverse("tracker:member-list", args=(self.organization.pk,))
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual({member["username"] for member in response.data}, {"admin", "viewer"})
        self.assertNotIn("outsider", {member["username"] for member in response.data})


class TaskValidationTests(TestCase):
    def test_assignee_must_belong_to_project_organization(self):
        user = get_user_model().objects.create_user("outsider")
        organization = Organization.objects.create(name="Acme")
        project = Project.objects.create(organization=organization, name="Launch")
        task = Task(project=project, title="Invalid assignment", assigned_to=user)
        with self.assertRaisesMessage(ValidationError, "Assignee must belong"):
            task.full_clean()
