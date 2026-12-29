from django.contrib import admin

from .models import DiagnosticSession, DTC, ECU, OBDDevice

admin.site.register(OBDDevice)
admin.site.register(DiagnosticSession)
admin.site.register(ECU)
admin.site.register(DTC)
