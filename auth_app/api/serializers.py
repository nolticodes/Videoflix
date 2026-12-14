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
        """Normalize the email address and check whether it is already in use."""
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
        """Save an inactive user with a hashed password."""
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