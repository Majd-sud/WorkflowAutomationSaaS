from rest_framework import viewsets, permissions
from django_filters.rest_framework import DjangoFilterBackend
from .models import Approval
from .serializers import ApprovalSerializer
from organizations.permissions import IsOrganizationMember
from organizations.models import OrganizationMembership
from django.db.models import Q


class ApprovalViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ApprovalSerializer
    queryset = Approval.objects.all()
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status", "request", "workflow_step"]

    def get_permissions(self):
        return [permissions.IsAuthenticated(), IsOrganizationMember()]

    def get_queryset(self):
        user = self.request.user
        memberships = OrganizationMembership.objects.filter(user=user)

        q_filter = Q(request__pk__in=[])

        for m in memberships:
            org = m.organization
            if m.role == OrganizationMembership.Role.EMPLOYEE:
                q_filter |= Q(
                    request__organization=org, request__requester=user
                )
            else:
                q_filter |= Q(request__organization=org)

        return Approval.objects.filter(q_filter).distinct()
