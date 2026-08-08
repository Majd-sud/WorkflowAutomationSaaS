from rest_framework import permissions
from .models import Organization, OrganizationMembership


def get_user_org_membership(user, org):
    if not user or not user.is_authenticated or not org:
        return None
    try:
        return OrganizationMembership.objects.filter(
            organization=org, user=user
        ).first()
    except Exception:
        return None


class IsOrganizationMember(permissions.BasePermission):
    """
    Checks if a user belongs to the target organization.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        # If we specify organization in query parameter, check it
        org_id = request.query_params.get("organization")
        if org_id:
            return OrganizationMembership.objects.filter(
                organization_id=org_id, user=request.user
            ).exists()
        return True

    def has_object_permission(self, request, view, obj):
        org = (
            obj
            if isinstance(obj, Organization)
            else getattr(obj, "organization", None)
        )
        if not org:
            return False
        return OrganizationMembership.objects.filter(
            organization=org, user=request.user
        ).exists()


class IsOrgAdminOrOwner(permissions.BasePermission):
    """
    Checks if the user has owner or admin role in the target organization.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        org_id = request.query_params.get("organization")
        if org_id:
            membership = OrganizationMembership.objects.filter(
                organization_id=org_id, user=request.user
            ).first()
            return membership is not None and membership.role in [
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN,
            ]
        return True

    def has_object_permission(self, request, view, obj):
        org = (
            obj
            if isinstance(obj, Organization)
            else getattr(obj, "organization", None)
        )
        if not org:
            return False
        membership = OrganizationMembership.objects.filter(
            organization=org, user=request.user
        ).first()
        return membership is not None and membership.role in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN,
        ]


class IsOrgManagerOrAbove(permissions.BasePermission):
    """
    Checks if the user has owner, admin, or manager role in the target organization.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        org_id = request.query_params.get("organization")
        if org_id:
            membership = OrganizationMembership.objects.filter(
                organization_id=org_id, user=request.user
            ).first()
            return membership is not None and membership.role in [
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN,
                OrganizationMembership.Role.MANAGER,
            ]
        return True

    def has_object_permission(self, request, view, obj):
        org = (
            obj
            if isinstance(obj, Organization)
            else getattr(obj, "organization", None)
        )
        if not org:
            return False
        membership = OrganizationMembership.objects.filter(
            organization=org, user=request.user
        ).first()
        return membership is not None and membership.role in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN,
            OrganizationMembership.Role.MANAGER,
        ]


class IsOrgAgentOrAbove(permissions.BasePermission):
    """
    Checks if the user has owner, admin, manager, or agent role in the target organization.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        org_id = request.query_params.get("organization")
        if org_id:
            membership = OrganizationMembership.objects.filter(
                organization_id=org_id, user=request.user
            ).first()
            return membership is not None and membership.role in [
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN,
                OrganizationMembership.Role.MANAGER,
                OrganizationMembership.Role.AGENT,
            ]
        return True

    def has_object_permission(self, request, view, obj):
        org = (
            obj
            if isinstance(obj, Organization)
            else getattr(obj, "organization", None)
        )
        if not org:
            return False
        membership = OrganizationMembership.objects.filter(
            organization=org, user=request.user
        ).first()
        return membership is not None and membership.role in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN,
            OrganizationMembership.Role.MANAGER,
            OrganizationMembership.Role.AGENT,
        ]
