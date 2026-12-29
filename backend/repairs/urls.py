from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import RepairOrderViewSet

router = DefaultRouter()
router.register("", RepairOrderViewSet, basename="repair-order")

urlpatterns = [path("", include(router.urls))]
