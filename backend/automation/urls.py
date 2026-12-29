from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AutomationExecutionViewSet,
    AutomationRuleViewSet,
    DigestView,
    MonthlyInspectionView,
    NotificationPreferenceViewSet,
    NotificationViewSet,
    ReminderViewSet,
)

router = DefaultRouter()
router.register("notifications", NotificationViewSet, basename="notification")
router.register("prefs", NotificationPreferenceViewSet, basename="notif-pref")
router.register("reminders", ReminderViewSet, basename="reminder")
router.register("rules", AutomationRuleViewSet, basename="auto-rule")
router.register("executions", AutomationExecutionViewSet, basename="auto-execution")

urlpatterns = [
    path("digest/send/", DigestView.as_view(), name="digest-send"),
    path("inspection/send/", MonthlyInspectionView.as_view(), name="inspection-send"),
    path("", include(router.urls)),
]
