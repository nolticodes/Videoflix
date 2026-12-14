from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RegisterSerializer
from .tokens import activation_token_generator


class RegisterView(APIView):
    """Register a user and send an activation email."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    @transaction.atomic
    def post(self, request):
        """Create an inactive account and return HTTP 201."""
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = activation_token_generator.make_token(user)
        activation_url = settings.ACCOUNT_ACTIVATION_URL.format(
            uid=uid,
            token=token,
        )

        send_mail(
            subject="Aktiviere dein Videoflix-Konto",
            message=(
                "Öffne diesen Link, um dein Konto zu aktivieren:\n"
                f"{activation_url}"
            ),
            from_email=None,
            recipient_list=[user.email],
        )

        response_data = {"user": {"id": user.pk, "email": user.email}}
        if settings.DEBUG:
            response_data["token"] = token

        return Response(response_data, status=status.HTTP_201_CREATED)