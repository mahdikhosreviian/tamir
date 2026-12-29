from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated

from .models import Customer
from .serializers import CustomerSerializer


def _is_staff(user):
    return user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.prefetch_related("vehicles").all()
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "mobile", "vehicles__plate", "vehicles__vin"]
    ordering_fields = ["created_at", "name"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if _is_staff(user):
            return qs
        profile = getattr(user, "customer_profile", None)
        if profile:
            return qs.filter(pk=profile.pk)
        return qs.none()

    def _require_staff(self):
        if not _is_staff(self.request.user):
            raise PermissionDenied("فقط کارکنان مشتری ثبت/ویرایش می‌کنند.")

    def perform_create(self, serializer):
        self._require_staff()
        serializer.save()

    def perform_update(self, serializer):
        self._require_staff()
        serializer.save()

    def perform_destroy(self, instance):
        self._require_staff()
        instance.delete()
