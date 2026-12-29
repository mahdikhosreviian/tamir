from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import FindingViewSet, InspectionItemViewSet, InspectionViewSet

router = DefaultRouter()
router.register("inspections", InspectionViewSet, basename="inspection")
router.register("items", InspectionItemViewSet, basename="inspection-item")
router.register("findings", FindingViewSet, basename="finding")

urlpatterns = [path("", include(router.urls))]
