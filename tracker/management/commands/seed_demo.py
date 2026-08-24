from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from tracker.models import Membership, Organization, Project, Task


class Command(BaseCommand):
    help = "Create an idempotent demo workspace (login: demo / demo-pass)"

    @transaction.atomic
    def handle(self, *args, **options):
        user, _ = get_user_model().objects.get_or_create(username="demo")
        user.set_password("demo-pass")
        user.save(update_fields=("password",))
        organization, _ = Organization.objects.get_or_create(name="Acme Studio")
        Membership.objects.update_or_create(
            user=user, organization=organization, defaults={"role": Membership.Role.ADMIN}
        )
        teammate, _ = get_user_model().objects.get_or_create(username="maya")
        Membership.objects.get_or_create(
            user=teammate, organization=organization, defaults={"role": Membership.Role.MEMBER}
        )
        project, _ = Project.objects.get_or_create(organization=organization, name="Customer portal")
        Task.objects.get_or_create(
            project=project,
            title="Review onboarding flow",
            defaults={"assigned_to": teammate, "due_date": date.today() + timedelta(days=5)},
        )
        Task.objects.get_or_create(
            project=project,
            title="Finalize navigation",
            defaults={"assigned_to": user, "status": Task.Status.IN_PROGRESS},
        )
        Project.objects.get_or_create(organization=organization, name="Analytics refresh")
        self.stdout.write(self.style.SUCCESS("Demo ready — sign in with demo / demo-pass"))

