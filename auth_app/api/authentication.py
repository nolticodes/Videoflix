"""Authenticate API requests using JWTs stored in cookies."""

from rest_framework_simplejwt.authentication import JWTAuthentication


class CookieJWTAuthentication(JWTAuthentication):
    """Authenticate requests using the JWT access cookie."""

    def authenticate(self, request):
        """Return the user and validated token, or None if the cookie is absent."""
        raw_token = request.COOKIES.get("access_token")
        if not raw_token:
            return None

        validated_token = self.get_validated_token(raw_token)
        return self.get_user(validated_token), validated_token