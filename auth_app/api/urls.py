"""Define URL routes for registration, activation, login, logout, token refresh, and password reset."""

from django.urls import path

from .views import ActivateAccountView, RegisterView, LoginView, LogoutView, RefreshAccessTokenView, PasswordResetRequestView, PasswordConfirmView

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path(
        "activate/<str:uidb64>/<str:token>/",
        ActivateAccountView.as_view(),
        name="activate-account",
    ),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("token/refresh/", RefreshAccessTokenView.as_view(), name="token-refresh"),
    path(
        "password_reset/",
        PasswordResetRequestView.as_view(),
        name="password-reset",
    ),
    path(
        "password_confirm/<str:uidb64>/<str:token>/",
        PasswordConfirmView.as_view(),
        name="password-confirm",
    ),
]