from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ApprovalViewSet,
    EstimateLineViewSet,
    EstimateViewSet,
    WarrantyViewSet,
    delivery,
    delivery_send,
    entry_qr,
    my_cases,
    passport,
    vehicle_qr,
)

router = DefaultRouter()
router.register("estimates", EstimateViewSet, basename="estimate")
router.register("estimate-lines", EstimateLineViewSet, basename="estimate-line")
router.register("approvals", ApprovalViewSet, basename="approval")
router.register("warranties", WarrantyViewSet, basename="warranty")

urlpatterns = [
    path("passport/", passport, name="passport"),
    path("my-cases/", my_cases, name="my-cases"),
    path("delivery/", delivery, name="delivery"),
    path("delivery/send/", delivery_send, name="delivery-send"),
    path("qr/", entry_qr, name="entry-qr"),
    path("vehicle-qr/", vehicle_qr, name="vehicle-qr"),
    path("", include(router.urls)),
]
