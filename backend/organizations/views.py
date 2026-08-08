from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from .models import Organization, OrganizationMembership
from .serializers import (
    OrganizationSerializer,
    OrganizationMembershipSerializer,
)
from .permissions import IsOrganizationMember, IsOrgAdminOrOwner


class OrganizationViewSet(viewsets.ModelViewSet):
    serializer_class = OrganizationSerializer
    queryset = Organization.objects.all()

    def get_permissions(self):
        if self.action == "create":
            return [permissions.IsAuthenticated()]
        elif self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated(), IsOrganizationMember()]
        return [permissions.IsAuthenticated(), IsOrgAdminOrOwner()]

    def get_queryset(self):
        return Organization.objects.filter(
            memberships__user=self.request.user
        ).distinct()

    def perform_create(self, serializer):
        with transaction.atomic():
            org = serializer.save()
            OrganizationMembership.objects.create(
                organization=org,
                user=self.request.user,
                role=OrganizationMembership.Role.OWNER,
            )


class OrganizationMembershipViewSet(viewsets.ModelViewSet):
    serializer_class = OrganizationMembershipSerializer
    queryset = OrganizationMembership.objects.all()

    def get_permissions(self):
        return [permissions.IsAuthenticated(), IsOrganizationMember()]

    def get_queryset(self):
        org_id = self.request.query_params.get("organization")
        qs = OrganizationMembership.objects.filter(
            organization__memberships__user=self.request.user
        ).distinct()
        if org_id:
            qs = qs.filter(organization_id=org_id)
        return qs

    def perform_create(self, serializer):
        org = serializer.validated_data["organization"]
        requesting_membership = OrganizationMembership.objects.filter(
            organization=org, user=self.request.user
        ).first()

        if not requesting_membership or requesting_membership.role not in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN,
        ]:
            raise PermissionDenied(
                "Only organization owners or admins can add members."
            )

        serializer.save()

    def perform_update(self, serializer):
        org = serializer.instance.organization
        requesting_membership = OrganizationMembership.objects.filter(
            organization=org, user=self.request.user
        ).first()

        if not requesting_membership or requesting_membership.role not in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN,
        ]:
            raise PermissionDenied(
                "Only organization owners or admins can update roles."
            )

        if serializer.instance.user == self.request.user:
            raise PermissionDenied(
                "You cannot change your own organization role."
            )

        serializer.save()

    def perform_destroy(self, instance):
        org = instance.organization
        requesting_membership = OrganizationMembership.objects.filter(
            organization=org, user=self.request.user
        ).first()

        if not requesting_membership:
            raise PermissionDenied("Not a member of this organization.")

        if (
            instance.user != self.request.user
            and requesting_membership.role
            not in [
                OrganizationMembership.Role.OWNER,
                OrganizationMembership.Role.ADMIN,
            ]
        ):
            raise PermissionDenied(
                "Only organization owners, admins, or the user themselves can remove a membership."
            )

        if instance.role == OrganizationMembership.Role.OWNER:
            owner_count = OrganizationMembership.objects.filter(
                organization=org, role=OrganizationMembership.Role.OWNER
            ).count()
            if owner_count <= 1:
                raise ValidationError(
                    "Cannot remove the only owner of the organization."
                )

        instance.delete()
