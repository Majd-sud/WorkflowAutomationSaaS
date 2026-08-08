from rest_framework import viewsets, permissions
from .models import Workflow, WorkflowStep
from .serializers import WorkflowSerializer, WorkflowStepSerializer
from organizations.permissions import IsOrganizationMember, IsOrgAdminOrOwner


class WorkflowViewSet(viewsets.ModelViewSet):
    serializer_class = WorkflowSerializer
    queryset = Workflow.objects.all()

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated(), IsOrganizationMember()]
        return [permissions.IsAuthenticated(), IsOrgAdminOrOwner()]

    def get_queryset(self):
        # Users can only see workflows for organizations they belong to
        org_id = self.request.query_params.get("organization")
        qs = Workflow.objects.filter(
            organization__memberships__user=self.request.user
        ).distinct()
        if org_id:
            qs = qs.filter(organization_id=org_id)
        return qs


class WorkflowStepViewSet(viewsets.ModelViewSet):
    serializer_class = WorkflowStepSerializer
    queryset = WorkflowStep.objects.all()

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated(), IsOrganizationMember()]
        return [permissions.IsAuthenticated(), IsOrgAdminOrOwner()]

    def get_queryset(self):
        # Filter workflow steps based on organizations the user belongs to
        workflow_id = self.request.query_params.get("workflow")
        qs = WorkflowStep.objects.filter(
            workflow__organization__memberships__user=self.request.user
        ).distinct()
        if workflow_id:
            qs = qs.filter(workflow_id=workflow_id)
        return qs
