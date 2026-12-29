from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from accounts.permissions import IsStaffMember, OwnerOnly

from .models import (
    InventoryTransaction,
    Part,
    PartCategory,
    PartPriceHistory,
    PurchaseItem,
    PurchaseOrder,
    Supplier,
    TradePriceItem,
    TradePriceList,
)
from .serializers import (
    ApprenticePartSerializer,
    InventoryTransactionSerializer,
    PartCategorySerializer,
    PartPriceHistorySerializer,
    PartSerializer,
    PurchaseItemSerializer,
    PurchaseOrderSerializer,
    SupplierSerializer,
    TradePriceItemSerializer,
    TradePriceListSerializer,
)


class PartCategoryViewSet(viewsets.ModelViewSet):
    queryset = PartCategory.objects.all()
    serializer_class = PartCategorySerializer
    permission_classes = [IsStaffMember]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name"]


class PartViewSet(viewsets.ModelViewSet):
    queryset = Part.objects.select_related("category").all()
    serializer_class = PartSerializer
    permission_classes = [IsStaffMember]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "part_number", "brand"]
    ordering_fields = ["created_at"]

    def get_serializer_class(self):
        user = self.request.user
        if getattr(user, "user_type", None) == "apprentice" and not user.is_superuser:
            return ApprenticePartSerializer
        return PartSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get("low") == "1":
            qs = [p for p in qs if p.stock <= p.min_stock]
            return Part.objects.filter(pk__in=[p.pk for p in qs])
        return qs

    def _block_apprentice_prices(self):
        user = self.request.user
        if getattr(user, "user_type", None) == "apprentice" and not user.is_superuser:
            if any(k in (self.request.data or {}) for k in ("purchase_price", "sale_price", "trade_price")):
                raise PermissionDenied("تغییر قیمت فقط با مجوز مالک است.")

    def perform_create(self, serializer):
        self._block_apprentice_prices()
        serializer.save()

    def perform_update(self, serializer):
        self._block_apprentice_prices()
        serializer.save()


class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [OwnerOnly]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name", "phone"]


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.select_related("supplier").prefetch_related("items").all()
    serializer_class = PurchaseOrderSerializer
    permission_classes = [OwnerOnly]

    @action(detail=True, methods=["post"], url_path="receive")
    def receive(self, request, pk=None):
        from django.db import transaction

        order = self.get_object()
        if order.status == PurchaseOrder.CANCELLED:
            return Response({"detail": "سفارش لغو شده است."}, status=status.HTTP_400_BAD_REQUEST)
        lines = request.data.get("lines", [])
        try:
            with transaction.atomic():
                for line in lines:
                    try:
                        item = PurchaseItem.objects.select_for_update().get(order=order, pk=line.get("item_id"))
                    except PurchaseItem.DoesNotExist:
                        raise DjangoValidationError("قلم سفارش یافت نشد.")
                    qty = int(line.get("qty", 0))
                    if qty <= 0 or item.received_qty + qty > item.qty:
                        raise DjangoValidationError("مقدار تحویل نامعتبر است.")
                    InventoryTransaction.apply(
                        item.part, "purchase_in", qty, user=request.user,
                        reason="تحویل خرید", ref=f"PO-{order.pk}",
                    )
                    item.received_qty += qty
                    item.save(update_fields=["received_qty"])
                order.refresh_status()
        except DjangoValidationError as e:
            return Response({"detail": e.messages}, status=status.HTTP_400_BAD_REQUEST)
        return Response(PurchaseOrderSerializer(order).data)


class PurchaseItemViewSet(viewsets.ModelViewSet):
    queryset = PurchaseItem.objects.select_related("order", "part").all()
    serializer_class = PurchaseItemSerializer
    permission_classes = [OwnerOnly]


class InventoryTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """گردش موجودی (فقط خواندنی، کارکنان)."""

    queryset = InventoryTransaction.objects.select_related("part", "user").all()
    serializer_class = InventoryTransactionSerializer
    permission_classes = [IsStaffMember]

    def get_queryset(self):
        qs = super().get_queryset()
        for key, field in (("ref", "ref"), ("part", "part_id"), ("kind", "kind")):
            value = self.request.query_params.get(key)
            if value:
                qs = qs.filter(**{field: value})
        return qs


class PartPriceHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    """سوابق تغییر قیمت (فقط خواندنی، فقط مالک)."""

    queryset = PartPriceHistory.objects.select_related("part").all()
    serializer_class = PartPriceHistorySerializer
    permission_classes = [OwnerOnly]


class TradePriceListViewSet(viewsets.ModelViewSet):
    """فهرست صنفی هر خودرو: خواندن برای همه احرازهویت‌شده‌ها، مدیریت فقط مالک."""

    queryset = TradePriceList.objects.prefetch_related("items").all()
    serializer_class = TradePriceListSerializer
    permission_classes = [IsStaffMember]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name"]
    ordering_fields = ["created_at", "name", "origin"]

    def get_queryset(self):
        qs = TradePriceList.objects.prefetch_related("items").all()
        origin = self.request.query_params.get("origin")
        if origin in dict(TradePriceList.ORIGIN_CHOICES):
            qs = qs.filter(origin=origin)
        user = self.request.user
        is_staff = user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")
        if not is_staff:
            # مشتری فقط خودروهای فعال (منتشرشده) را می‌بیند.
            qs = qs.filter(is_active=True)
        return qs

    def get_permissions(self):
        from rest_framework.permissions import IsAuthenticated

        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return [OwnerOnly()]


class TradePriceItemViewSet(viewsets.ModelViewSet):
    queryset = TradePriceItem.objects.select_related("price_list").all()
    serializer_class = TradePriceItemSerializer
    permission_classes = [IsStaffMember]

    def get_queryset(self):
        qs = TradePriceItem.objects.select_related("price_list").all()
        user = self.request.user
        is_staff = user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")
        if not is_staff:
            qs = qs.filter(price_list__is_active=True)
        return qs

    def get_permissions(self):
        from rest_framework.permissions import IsAuthenticated

        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return [OwnerOnly()]


class ConsumeView(viewsets.ViewSet):
    permission_classes = [IsStaffMember]

    def create(self, request):
        try:
            part = Part.objects.get(pk=request.data.get("part"))
        except Part.DoesNotExist:
            return Response({"detail": "قطعه یافت نشد."}, status=status.HTTP_404_NOT_FOUND)
        try:
            qty = int(request.data.get("qty", 0))
        except (TypeError, ValueError):
            return Response({"detail": "مقدار نامعتبر است."}, status=status.HTTP_400_BAD_REQUEST)
        if qty <= 0:
            return Response({"detail": "مقدار باید مثبت باشد."}, status=status.HTTP_400_BAD_REQUEST)
        reason = (request.data.get("reason") or "").strip()
        override = bool(request.data.get("override", False))
        if override:
            # موجودی منفی فقط با مجوز مالک (شاگرد نمی‌تواند انبار را خالی کند).
            if not (request.user.is_superuser or getattr(request.user, "user_type", None) == "owner"):
                return Response(
                    {"detail": "Override موجودی فقط با مجوز مالک است."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            if not reason:
                return Response(
                    {"detail": "برای Override باید دلیل ثبت شود."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        try:
            txn = InventoryTransaction.apply(
                part, "use_out", -qty, user=request.user,
                reason=reason or "مصرف در تعمیر",
                ref=request.data.get("ref", ""),
                override=override,
            )
        except DjangoValidationError as e:
            return Response({"detail": e.messages}, status=status.HTTP_400_BAD_REQUEST)
        if override:
            from accounts.models import audit

            audit(
                request.user, "inventory.override",
                f"part:{part.pk}", f"qty={qty} reason={reason} stock={txn.after}",
            )
        return Response({"part": part.pk, "stock": txn.after}, status=status.HTTP_201_CREATED)
