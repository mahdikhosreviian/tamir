from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    CampaignRecipientViewSet,
    CampaignViewSet,
    LoyaltyAccountViewSet,
    LoyaltyLevelViewSet,
    LoyaltyTransactionViewSet,
    ReferralCodeViewSet,
    ReferralEventViewSet,
    SegmentViewSet,
)

router = DefaultRouter()
router.register("levels", LoyaltyLevelViewSet, basename="loyalty-level")
router.register("accounts", LoyaltyAccountViewSet, basename="loyalty-account")
router.register("transactions", LoyaltyTransactionViewSet, basename="loyalty-txn")
router.register("codes", ReferralCodeViewSet, basename="referral-code")
router.register("events", ReferralEventViewSet, basename="referral-event")
router.register("segments", SegmentViewSet, basename="segment")
router.register("campaigns", CampaignViewSet, basename="campaign")
router.register("recipients", CampaignRecipientViewSet, basename="campaign-recipient")

urlpatterns = [path("", include(router.urls))]
