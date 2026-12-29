from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AuditLogViewSet,
    MeView,
    OtpRequestView,
    OtpVerifyView,
    PublicShopView,
    RegisterView,
    SetPasswordView,
    ShopViewSet,
    TokenLoginView,
    UserManageViewSet,
)

router = DefaultRouter()
router.register("audit", AuditLogViewSet, basename="audit")
router.register("shops", ShopViewSet, basename="shop")
router.register("users", UserManageViewSet, basename="user")

urlpatterns = [
    path("me/", MeView.as_view(), name="me"),
    path("token/", TokenLoginView.as_view(), name="token"),
    path("register/", RegisterView.as_view(), name="register"),
    path("password/", SetPasswordView.as_view(), name="password"),
    path("otp/request/", OtpRequestView.as_view(), name="otp-request"),
    path("otp/verify/", OtpVerifyView.as_view(), name="otp-verify"),
    path("shop/", PublicShopView.as_view(), name="public-shop"),
    path("", include(router.urls)),
]
