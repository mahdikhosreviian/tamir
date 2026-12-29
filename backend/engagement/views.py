from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from accounts.permissions import OwnerOnly

from .models import (
    Campaign,
    CampaignRecipient,
    LoyaltyAccount,
    LoyaltyLevel,
    LoyaltyTransaction,
    ReferralCode,
    ReferralEvent,
    Segment,
)
from .serializers import (
    CampaignRecipientSerializer,
    CampaignSerializer,
    LoyaltyAccountSerializer,
    LoyaltyLevelSerializer,
    LoyaltyTransactionSerializer,
    ReferralCodeSerializer,
    ReferralEventSerializer,
    SegmentSerializer,
)


class LoyaltyLevelViewSet(viewsets.ModelViewSet):
    queryset = LoyaltyLevel.objects.all()
    serializer_class = LoyaltyLevelSerializer
    permission_classes = [OwnerOnly]


class LoyaltyAccountViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LoyaltyAccount.objects.select_related("customer").all()
    serializer_class = LoyaltyAccountSerializer
    permission_classes = [OwnerOnly]


class LoyaltyTransactionViewSet(viewsets.ModelViewSet):
    queryset = LoyaltyTransaction.objects.select_related("account").all()
    serializer_class = LoyaltyTransactionSerializer
    permission_classes = [OwnerOnly]
    http_method_names = ["get", "post", "head", "options"]

    def perform_create(self, serializer):
        # امتیازدهی idempotent: تکرار همان ref همان رکورد را برمی‌گرداند.
        ref = (serializer.validated_data.get("ref") or "").strip()
        if ref:
            existing = LoyaltyTransaction.objects.filter(
                account=serializer.validated_data["account"], ref=ref
            ).first()
            if existing:
                serializer.instance = existing
                return
        try:
            serializer.save()
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})


class ReferralCodeViewSet(viewsets.ModelViewSet):
    queryset = ReferralCode.objects.select_related("customer").all()
    serializer_class = ReferralCodeSerializer
    permission_classes = [OwnerOnly]
    http_method_names = ["get", "post", "head", "options"]


class ReferralEventViewSet(viewsets.ModelViewSet):
    queryset = ReferralEvent.objects.select_related("referrer", "referred").all()
    serializer_class = ReferralEventSerializer
    permission_classes = [OwnerOnly]
    http_method_names = ["get", "post", "head", "options"]

    def perform_create(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})

    @action(detail=True, methods=["post"], url_path="qualify")
    def qualify(self, request, pk=None):
        event = self.get_object()
        try:
            points = int(request.data.get("points", 100))
        except (TypeError, ValueError):
            return Response({"detail": "امتیاز نامعتبر است."}, status=status.HTTP_400_BAD_REQUEST)
        if points <= 0 or points > 10000:
            return Response({"detail": "امتیاز باید بین ۱ تا ۱۰۰۰۰ باشد."}, status=status.HTTP_400_BAD_REQUEST)
        rewarded = event.qualify(points=points)
        return Response({"rewarded": rewarded, "points": event.reward_points})


class SegmentViewSet(viewsets.ModelViewSet):
    queryset = Segment.objects.all()
    serializer_class = SegmentSerializer
    permission_classes = [OwnerOnly]

    @action(detail=True, methods=["get"], url_path="evaluate")
    def evaluate(self, request, pk=None):
        segment = self.get_object()
        qs = segment.evaluate()
        return Response({"count": qs.count(), "sample": list(qs.values_list("id", flat=True)[:10])})


class CampaignViewSet(viewsets.ModelViewSet):
    queryset = Campaign.objects.select_related("segment").all()
    serializer_class = CampaignSerializer
    permission_classes = [OwnerOnly]

    @action(detail=True, methods=["post"], url_path="build-audience")
    def build_audience(self, request, pk=None):
        campaign = self.get_object()
        return Response({"added": campaign.build_audience()})

    @action(detail=True, methods=["get"], url_path="funnel")
    def funnel(self, request, pk=None):
        return Response(self.get_object().funnel())


class CampaignRecipientViewSet(viewsets.ModelViewSet):
    queryset = CampaignRecipient.objects.select_related("campaign", "customer").all()
    serializer_class = CampaignRecipientSerializer
    permission_classes = [OwnerOnly]
