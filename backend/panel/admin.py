from django.contrib import admin

from .models import Approval, Estimate, EstimateLine, Warranty

admin.site.register(Estimate)
admin.site.register(EstimateLine)
admin.site.register(Approval)
admin.site.register(Warranty)
