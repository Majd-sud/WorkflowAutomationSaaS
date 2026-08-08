from rest_framework import serializers
from .models import Approval
from accounts.serializers import UserSerializer
from workflows.serializers import WorkflowStepSerializer


class ApprovalSerializer(serializers.ModelSerializer):
    approver_details = UserSerializer(source="approver", read_only=True)
    workflow_step_details = WorkflowStepSerializer(
        source="workflow_step", read_only=True
    )

    class Meta:
        model = Approval
        fields = [
            "id",
            "request",
            "workflow_step",
            "workflow_step_details",
            "approver",
            "approver_details",
            "status",
            "comment",
            "decided_at",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "request",
            "workflow_step",
            "workflow_step_details",
            "approver",
            "approver_details",
            "status",
            "decided_at",
            "created_at",
        ]
