from django.contrib import admin

from .models import MessageLog, MessageProvider, PaymentIntent

admin.site.register(MessageProvider)
admin.site.register(MessageLog)
admin.site.register(PaymentIntent)
