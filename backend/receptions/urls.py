from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ReceptionPhotoViewSet, ReceptionViewSet

router = DefaultRouter()
router.register("", ReceptionViewSet, basename="reception")

# نکته: photos جدا و قبل از router (detail-regex خالی "photos" را می‌قاپید → 405).
photo_list = ReceptionPhotoViewSet.as_view({"get": "list", "post": "create"})
photo_detail = ReceptionPhotoViewSet.as_view({"get": "retrieve", "delete": "destroy"})

urlpatterns = [
    path("photos/", photo_list, name="reception-photo-list"),
    path("photos/<int:pk>/", photo_detail, name="reception-photo-detail"),
    path("", include(router.urls)),
]
