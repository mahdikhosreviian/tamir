from django.contrib import admin

from .models import (
    AutomationExecution,
    AutomationRule,
    Notification,
    NotificationPreference,
    Reminder,
)

admin.site.register(Notification)
admin.site.register(NotificationPreference)
admin.site.register(Reminder)
admin.site.register(AutomationRule)
admin.site.register(AutomationExecution)
