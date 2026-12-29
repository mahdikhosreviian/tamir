from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health(_request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health, name="health"),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/customers/", include("customers.urls")),
    path("api/v1/", include("vehicles.urls")),
    path("api/v1/receptions/", include("receptions.urls")),
    path("api/v1/", include("inspections.urls")),
    path("api/v1/repair-orders/", include("repairs.urls")),
    path("api/v1/diag/", include("diagnostics.urls")),
    path("api/v1/inventory/", include("inventory.urls")),
    path("api/v1/finance/", include("finance.urls")),
    path("api/v1/panel/", include("panel.urls")),
    path("api/v1/engage/", include("engagement.urls")),
    path("api/v1/auto/", include("automation.urls")),
    path("api/v1/integrate/", include("integrations.urls")),
    path("api/v1/ai/", include("assistant.urls")),
    path("api/v1/appointments/", include("appointments.urls")),
    path("api/v1/reports/", include("reports.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
