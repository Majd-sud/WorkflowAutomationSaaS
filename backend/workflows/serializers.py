from rest_framework import serializers
from .models import Workflow, WorkflowStep
from accounts.serializers import UserSerializer


class WorkflowStepSerializer(serializers.ModelSerializer):

    class Meta:
        model = WorkflowStep
        fields = [
            "id",
            "workflow",
            "name",
            "description",
            "order",
            "step_type",
            "required_role",
            "is_required",
        ]
        read_only_fields = ["id"]


class WorkflowSerializer(serializers.ModelSerializer):
    steps = WorkflowStepSerializer(many=True, read_only=True)
    created_by_details = UserSerializer(source="created_by", read_only=True)

    class Meta:
        model = Workflow
        fields = [
            "id",
            "organization",
            "name",
            "description",
            "is_active",
            "created_by",
            "created_by_details",
            "created_at",
            "updated_at",
            "steps",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def create(self, validated_data):
        request = self.context.get("request")
        if request and request.user:
            validated_data["created_by"] = request.user
        return super().create(validated_data)
