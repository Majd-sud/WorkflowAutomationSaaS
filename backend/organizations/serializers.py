from rest_framework import serializers
from .models import Organization, OrganizationMembership
from django.contrib.auth import get_user_model
from accounts.serializers import UserSerializer

User = get_user_model()


class OrganizationSerializer(serializers.ModelSerializer):
    created_by_details = UserSerializer(source="created_by", read_only=True)

    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "created_by",
            "created_by_details",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def create(self, validated_data):
        request = self.context.get("request")
        if request and request.user:
            validated_data["created_by"] = request.user
        return super().create(validated_data)


class OrganizationMembershipSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(write_only=True, required=False)
    user_details = UserSerializer(source="user", read_only=True)
    organization_name = serializers.CharField(
        source="organization.name", read_only=True
    )

    class Meta:
        model = OrganizationMembership
        fields = [
            "id",
            "organization",
            "organization_name",
            "user",
            "user_email",
            "user_details",
            "role",
            "joined_at",
        ]
        read_only_fields = ["id", "joined_at", "user"]

    def validate(self, attrs):
        org = attrs.get("organization")
        user = attrs.get("user")
        user_email = attrs.get("user_email")

        if not user and user_email:
            try:
                user = User.objects.get(email=user_email)
                attrs["user"] = user
            except User.DoesNotExist:
                raise serializers.ValidationError(
                    {"user_email": "User with this email does not exist."}
                )
        elif not user:
            raise serializers.ValidationError({"user": "User is required."})

        # Check duplicate
        if OrganizationMembership.objects.filter(
            organization=org, user=user
        ).exists():
            raise serializers.ValidationError(
                "This user is already a member of the organization."
            )

        return attrs
