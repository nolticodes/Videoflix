from django.urls import path

from .views import ActivateAccountView, RegisterView, LogoutView, RefreshAccessTokenView

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path(
        "activate/<str:uidb64>/<str:token>/",
        ActivateAccountView.as_view(),
        name="activate-account",
    ),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("token/refresh/", RefreshAccessTokenView.as_view(), name="token-refresh"),
]