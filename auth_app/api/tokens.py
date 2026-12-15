"""Provide a token generator for email-based account activation."""

from django.contrib.auth.tokens import PasswordResetTokenGenerator


class ActivationTokenGenerator(PasswordResetTokenGenerator):
    """Generate time-limited account activation tokens."""

    key_salt = "auth_app.tokens.ActivationTokenGenerator"

    def _make_hash_value(self, user, timestamp):
        """Bind the token to the account's current activation status."""
        base_hash_value = super()._make_hash_value(user, timestamp)
        return f"{base_hash_value}:{user.is_active}"


activation_token_generator = ActivationTokenGenerator()