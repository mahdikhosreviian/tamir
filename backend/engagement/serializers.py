from rest_framework import serializers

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


class LoyaltyLevelSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoyaltyLevel
        fields = ["id", "name", "threshold", "order"]


class LoyaltyAccountSerializer(serializers.ModelSerializer):
    points = serializers.ReadOnlyField()
    level = serializers.ReadOnlyField()

    class Meta:
        model = LoyaltyAccount
        fields = ["id", "customer", "points", "level"]


class LoyaltyTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoyaltyTransaction
        fields = ["id", "account", "delta", "reason", "ref", "created_at"]
        read_only_fields = ["created_at"]


class ReferralCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReferralCode
        fields = ["id", "customer", "code"]
        read_only_fields = ["code"]


class ReferralEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReferralEvent
        fields = ["id", "referrer", "referred", "reward_points", "rewarded", "created_at"]
        read_only_fields = ["reward_points", "rewarded", "created_at"]


class SegmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Segment
        fields = ["id", "name", "rule"]


class CampaignSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campaign
        fields = ["id", "title", "description", "segment", "channel", "offer", "status", "created_at"]


class CampaignRecipientSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampaignRecipient
        fields = ["id", "campaign", "customer", "sent", "delivered", "engaged", "booked", "revenue"]
