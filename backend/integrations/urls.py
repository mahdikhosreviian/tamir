from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import BotWebhookView, MessageLogViewSet, MessageProviderViewSet, PaymentIntentViewSet

router = DefaultRouter()
router.register("providers", MessageProviderViewSet, basename="msg-provider")
router.register("logs", MessageLogViewSet, basename="msg-log")
router.register("intents", PaymentIntentViewSet, basename="pay-intent")

urlpatterns = [
    path("bots/<str:kind>/<str:secret>/webhook/", BotWebhookView.as_view(), name="bot-webhook"),
    path("", include(router.urls)),
]
