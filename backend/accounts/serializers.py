from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import (
    validate_password,
)

from rest_framework import serializers


User = get_user_model()


class UserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User

        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "date_joined",
        ]

        read_only_fields = [
            "id",
            "email",
            "date_joined",
        ]


class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    password_confirm = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    class Meta:
        model = User

        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "password",
            "password_confirm",
        ]

        read_only_fields = [
            "id",
        ]

    def validate_email(self, value):
        return value.lower()

    def validate(self, attrs):

        password = attrs.get(
            "password",
        )

        password_confirm = attrs.get(
            "password_confirm",
        )

        if password != password_confirm:
            raise serializers.ValidationError(
                {
                    "password_confirm":
                        "Passwords do not match."
                }
            )

        user = User(
            email=attrs.get("email"),
            first_name=attrs.get(
                "first_name",
                "",
            ),
            last_name=attrs.get(
                "last_name",
                "",
            ),
        )

        validate_password(
            password,
            user=user,
        )

        return attrs

    def create(self, validated_data):

        validated_data.pop(
            "password_confirm",
        )

        password = validated_data.pop(
            "password",
        )

        user = User.objects.create_user(
            password=password,
            **validated_data,
        )

        return user