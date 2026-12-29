from django.contrib import admin

from .models import Reception, ReceptionPhoto


@admin.register(Reception)
class ReceptionAdmin(admin.ModelAdmin):
    list_display = ("id", "number", "customer", "vehicle", "status", "created_at")
    list_filter = ("status", "priority", "visit_type")
    search_fields = ("number",)


@admin.register(ReceptionPhoto)
class ReceptionPhotoAdmin(admin.ModelAdmin):
    list_display = ("id", "reception", "kind", "caption", "created_at")
    list_filter = ("kind",)
