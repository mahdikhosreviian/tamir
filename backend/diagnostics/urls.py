from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import DiagnosticSessionViewSet, DTCViewSet, ECUViewSet, OBDDeviceViewSet

router = DefaultRouter()
router.register("devices", OBDDeviceViewSet, basename="obd-device")
router.register("sessions", DiagnosticSessionViewSet, basename="diag-session")
router.register("ecus", ECUViewSet, basename="ecu")
router.register("dtcs", DTCViewSet, basename="dtc")

urlpatterns = [path("", include(router.urls))]
