from django.contrib import admin
from django.urls import include, path

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)


urlpatterns = [
    path(
        "admin/",
        admin.site.urls,
    ),

    path(
        "api/auth/",
        include("accounts.urls"),
    ),

    path(
        "api/",
        include("organizations.urls"),
    ),

    path(
        "api/",
        include("workflows.urls"),
    ),

    path(
        "api/",
        include("requests_app.urls"),
    ),

    path(
        "api/",
        include("approvals.urls"),
    ),

    path(
        "api/auth/login/",
        TokenObtainPairView.as_view(),
        name="login",
    ),

    path(
        "api/auth/refresh/",
        TokenRefreshView.as_view(),
        name="token-refresh",
    ),

    path(
        "api/auth/verify/",
        TokenVerifyView.as_view(),
        name="token-verify",
    ),
]