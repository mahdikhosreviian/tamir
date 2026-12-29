from django.contrib import admin

from .models import RepairOrder


@admin.register(RepairOrder)
class RepairOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "number", "title", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("number", "title")
