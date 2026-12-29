from django.contrib import admin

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

admin.site.register(LoyaltyLevel)
admin.site.register(LoyaltyAccount)
admin.site.register(LoyaltyTransaction)
admin.site.register(ReferralCode)
admin.site.register(ReferralEvent)
admin.site.register(Segment)
admin.site.register(Campaign)
admin.site.register(CampaignRecipient)
