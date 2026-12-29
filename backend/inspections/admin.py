from django.contrib import admin

from .models import Finding, Inspection, InspectionItem

admin.site.register(Inspection)
admin.site.register(InspectionItem)
admin.site.register(Finding)
