from django.contrib import admin

from .models import MileageEvent, Vehicle


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("id", "brand", "model", "plate", "status")
    list_filter = ("status",)
    search_fields = ("brand", "model", "plate")


@admin.register(MileageEvent)
class MileageEventAdmin(admin.ModelAdmin):
    list_display = ("id", "vehicle", "km", "source", "created_at")
    list_filter = ("source",)
