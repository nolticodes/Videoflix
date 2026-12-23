"""Handle account registration, activation, authentication, and password reset."""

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
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.contrib.auth import authenticate

from .serializers import RegisterSerializer, LoginSerializer, PasswordResetRequestSerializer, PasswordConfirmSerializer
from .tokens import activation_token_generator

from auth_app.transactional_mail import send_videoflix_email


class RegisterView(APIView):
    """Register a user and send an activation email."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    @transaction.atomic
    def post(self, request):
        """Create an inactive account, send its activation link, and return HTTP 201."""
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = activation_token_generator.make_token(user)
        activation_url = settings.ACCOUNT_ACTIVATION_URL.format(
            uid=uid,
            token=token,
        )

        send_videoflix_email(
            subject="Aktiviere dein Videoflix-Konto",
            message=(
                "Öffne diesen Link, um dein Konto zu aktivieren:\n"
                f"{activation_url}"
            ),
            from_email=None,
            recipient_list=[user.email],
            template_name="auth_app/emails/confirm_email.html",
            context={"activation_url": activation_url},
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
        """Decode the user ID, verify the token, and activate the account."""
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
        """Blacklist the token from the refresh cookie and clear both cookies."""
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
        """Verify the refresh token and return a new access token and cookie."""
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


class PasswordResetRequestView(APIView):
    """Send reset links to active accounts with usable passwords."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    def post(self, request):
        """Email eligible accounts and return the same response for any valid address."""
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        User = get_user_model()
        email = serializer.validated_data["email"]
        users = User.objects.filter(email__iexact=email, is_active=True)

        for user in users:
            if not user.has_usable_password():
                continue

            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = settings.PASSWORD_RESET_URL.format(
                uid=uid,
                token=token,
            )

            send_videoflix_email(
                subject="Setze dein Videoflix-Passwort zurück",
                message=(
                    "Öffne diesen Link, um dein Passwort zurückzusetzen:\n"
                    f"{reset_url}"
                ),
                from_email=None,
                recipient_list=[user.email],
                template_name="auth_app/emails/password_reset.html",
                context={"reset_url": reset_url},
            )

        return Response(
            {"detail": "An email has been sent to reset your password."},
            status=status.HTTP_200_OK,
        )


class PasswordConfirmView(APIView):
    """Reset an active user's password using the token sent by email."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    @transaction.atomic
    def post(self, request, uidb64, token):
        """Validate the reset link and store the hash of the new password."""
        User = get_user_model()
        invalid_link = {"detail": "Invalid or expired password reset link."}

        try:
            user_id = int(force_str(urlsafe_base64_decode(uidb64)))
        except (ValueError, OverflowError):
            return Response(invalid_link, status=status.HTTP_400_BAD_REQUEST)

        user = (
            User.objects.select_for_update()
            .filter(pk=user_id, is_active=True)
            .first()
        )

        if user is None or not default_token_generator.check_token(user, token):
            return Response(invalid_link, status=status.HTTP_400_BAD_REQUEST)

        serializer = PasswordConfirmSerializer(
            data=request.data,
            context={"user": user},
        )
        serializer.is_valid(raise_exception=True)

        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])

        return Response(
            {"detail": "Your Password has been successfully reset."},
            status=status.HTTP_200_OK,
        )


class LoginView(APIView):
    """Authenticate an active user and issue JWTs in HttpOnly cookies."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    def post(self, request):
        """Check the credentials, return user details, and set both JWT cookies."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        User = get_user_model()
        email = serializer.validated_data["email"]

        try:
            account = User.objects.get(email__iexact=email)
        except (User.DoesNotExist, User.MultipleObjectsReturned):
            account = None

        user = None
        if account is not None:
            user = authenticate(
                request=request,
                username=account.get_username(),
                password=serializer.validated_data["password"],
            )

        if user is None or not user.is_active:
            return Response(
                {"detail": "Invalid credentials or inactive account."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        refresh = RefreshToken.for_user(user)

        refresh = RefreshToken.for_user(user)

        response = Response(
            {
                "detail": "Login successful",
                "user": {
                    "id": user.pk,
                    "username": user.get_username(),
                },
            },
            status=status.HTTP_200_OK,
        )

        cookie_options = {
            "httponly": True,
            "secure": not settings.DEBUG,
            "samesite": "Lax",
            "path": "/api/",
        }

        response.set_cookie(
            "access_token",
            str(refresh.access_token),
            max_age=int(jwt_settings.ACCESS_TOKEN_LIFETIME.total_seconds()),
            **cookie_options,
        )
        response.set_cookie(
            "refresh_token",
            str(refresh),
            max_age=int(jwt_settings.REFRESH_TOKEN_LIFETIME.total_seconds()),
            **cookie_options,
        )

        return response
