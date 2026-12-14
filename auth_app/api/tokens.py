from django.contrib.auth.tokens import PasswordResetTokenGenerator


class ActivationTokenGenerator(PasswordResetTokenGenerator):
    """Generate time-limited tokens for account activation."""

    key_salt = "auth_app.tokens.ActivationTokenGenerator"

    def _make_hash_value(self, user, timestamp):
        """Include the account's activation status in the token hash."""
        base_hash_value = super()._make_hash_value(user, timestamp)
        return f"{base_hash_value}:{user.is_active}"


activation_token_generator = ActivationTokenGenerator()