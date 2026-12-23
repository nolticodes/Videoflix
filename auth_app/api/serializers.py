"""Validate requests for registration, login, and password reset."""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    """Validate registration data and create an inactive user."""

    email = serializers.EmailField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirmed_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate_email(self, value):
        """Lowercase the email and check its availability as an email and username."""
        email = value.lower()

        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "Diese E-Mail-Adresse ist bereits registriert."
            )

        if User.objects.filter(username__iexact=email).exists():
            raise serializers.ValidationError(
                "Für diese E-Mail-Adresse ist bereits ein Benutzername belegt."
            )

        return email

    def validate(self, attrs):
        """Check that the passwords match and enforce Django's password rules."""
        if attrs["password"] != attrs["confirmed_password"]:
            raise serializers.ValidationError(
                {"confirmed_password": "Die Passwörter stimmen nicht überein."}
            )

        candidate = User(username=attrs["email"], email=attrs["email"])

        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                {"password": exc.messages}
            ) from exc

        return attrs

    def create(self, validated_data):
        """Create an inactive user with the email as username and a hashed password."""
        email = validated_data["email"]

        try:
            with transaction.atomic():
                return User.objects.create_user(
                    username=email,
                    email=email,
                    password=validated_data["password"],
                    is_active=False,
                )
        except IntegrityError as exc:
            if User.objects.filter(username=email).exists():
                raise serializers.ValidationError(
                    {"email": "Diese E-Mail-Adresse ist bereits registriert."}
                ) from exc
            raise


class PasswordResetRequestSerializer(serializers.Serializer):
    """Validate the email address submitted for a password reset."""

    email = serializers.EmailField(max_length=254)


class PasswordConfirmSerializer(serializers.Serializer):
    """Validate the new password and its confirmation."""

    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )
    confirm_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        """Check that the passwords match and validate them for the user in context."""
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "The passwords do not match."}
            )

        try:
            validate_password(
                attrs["new_password"],
                user=self.context["user"],
            )
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                {"new_password": exc.messages}
            ) from exc

        return attrs


class LoginSerializer(serializers.Serializer):
    """Validate the email address and password submitted at login."""

    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)