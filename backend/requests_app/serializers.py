from rest_framework import serializers
from .models import Request
from accounts.serializers import UserSerializer
from workflows.serializers import WorkflowSerializer, WorkflowStepSerializer
from organizations.models import OrganizationMembership


class RequestSerializer(serializers.ModelSerializer):
    requester_details = UserSerializer(source="requester", read_only=True)
    assignee_details = UserSerializer(source="assignee", read_only=True)
    workflow_details = WorkflowSerializer(source="workflow", read_only=True)
    current_step_details = WorkflowStepSerializer(
        source="current_step", read_only=True
    )
    organization_name = serializers.CharField(
        source="organization.name", read_only=True
    )

    class Meta:
        model = Request
        fields = [
            "id",
            "organization",
            "organization_name",
            "requester",
            "requester_details",
            "assignee",
            "assignee_details",
            "workflow",
            "workflow_details",
            "current_step",
            "current_step_details",
            "title",
            "description",
            "category",
            "priority",
            "status",
            "created_at",
            "updated_at",
            "submitted_at",
            "completed_at",
        ]
        read_only_fields = [
            "id",
            "requester",
            "requester_details",
            "assignee",
            "assignee_details",
            "current_step",
            "current_step_details",
            "status",
            "created_at",
            "updated_at",
            "submitted_at",
            "completed_at",
        ]

    def create(self, validated_data):
        request = self.context.get("request")
        if request and request.user:
            validated_data["requester"] = request.user

        org = validated_data.get("organization")
        if not OrganizationMembership.objects.filter(
            organization=org, user=request.user
        ).exists():
            raise serializers.ValidationError(
                "You must be a member of the organization to create a request."
            )

        return super().create(validated_data)
