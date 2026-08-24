from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import Membership


class OrganizationRolePermission(BasePermission):
    """Authorize against the membership attached by the scoped view."""

    message = "Your organization role does not permit this action."

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        membership = view.get_membership()
        if membership is None:
            return False
        if request.method in SAFE_METHODS:
            return True
        allowed_roles = getattr(view, "write_roles", (Membership.Role.ADMIN, Membership.Role.MEMBER))
        return membership.role in allowed_roles

