from rest_framework import serializers
from .models import AuditEvent
from accounts.serializers import UserSerializer


class AuditEventSerializer(serializers.ModelSerializer):
    actor_details = UserSerializer(source="actor", read_only=True)

    class Meta:
        model = AuditEvent
        fields = [
            "id",
            "organization",
            "actor",
            "actor_details",
            "request",
            "action",
            "metadata",
            "created_at",
        ]
