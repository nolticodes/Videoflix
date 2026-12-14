from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.contrib.auth import get_user_model
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.settings import api_settings as jwt_settings
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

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


class ActivateAccountView(APIView):
    """Activate an inactive account using the token sent by email."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    @transaction.atomic
    def get(self, request, uidb64, token):
        """Validate the activation link and mark the account as active."""
        User = get_user_model()
        error_message = {"message": "Account activation failed."}

        try:
            user_id = int(force_str(urlsafe_base64_decode(uidb64)))
        except (ValueError, OverflowError):
            return Response(error_message, status=status.HTTP_400_BAD_REQUEST)

        user = (
            User.objects.select_for_update()
            .filter(pk=user_id, is_active=False)
            .first()
        )

        if user is None or not activation_token_generator.check_token(user, token):
            return Response(error_message, status=status.HTTP_400_BAD_REQUEST)

        user.is_active = True
        user.save(update_fields=["is_active"])

        return Response(
            {"message": "Account successfully activated."},
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    """Revoke the refresh token and clear the authentication cookies."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    def post(self, request):
        """Read the refresh cookie, blacklist its token, and log out."""
        refresh_token = request.COOKIES.get("refresh_token")

        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            return Response(
                {"detail": "Refresh token is invalid or expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response = Response(
            {
                "detail": (
                    "Logout successful! All tokens will be deleted. "
                    "Refresh token is now invalid."
                )
            },
            status=status.HTTP_200_OK,
        )

        response.delete_cookie("access_token", path="/api/", samesite="Lax")
        response.delete_cookie("refresh_token", path="/api/", samesite="Lax")
        return response


class RefreshAccessTokenView(APIView):
    """Issue a new access token using the refresh token cookie."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    def post(self, request):
        """Validate the refresh token and replace the access token cookie."""
        refresh_token = request.COOKIES.get("refresh_token")

        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            refresh = RefreshToken(refresh_token)
            user = JWTAuthentication().get_user(refresh)

            if not user.is_active:
                raise AuthenticationFailed("User account is inactive.")

            access_token = str(refresh.access_token)
        except (TokenError, AuthenticationFailed):
            return Response(
                {"detail": "Refresh token is invalid or expired."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        response = Response(
            {
                "detail": "Token refreshed",
                "access": access_token,
            },
            status=status.HTTP_200_OK,
        )
        response.set_cookie(
            "access_token",
            access_token,
            max_age=int(jwt_settings.ACCESS_TOKEN_LIFETIME.total_seconds()),
            httponly=True,
            secure=not settings.DEBUG,
            samesite="Lax",
            path="/api/",
        )
        return response