from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ConsumeView,
    InventoryTransactionViewSet,
    PartCategoryViewSet,
    PartPriceHistoryViewSet,
    PartViewSet,
    PurchaseItemViewSet,
    PurchaseOrderViewSet,
    SupplierViewSet,
    TradePriceItemViewSet,
    TradePriceListViewSet,
)

router = DefaultRouter()
router.register("categories", PartCategoryViewSet, basename="part-category")
router.register("parts", PartViewSet, basename="part")
router.register("suppliers", SupplierViewSet, basename="supplier")
router.register("orders", PurchaseOrderViewSet, basename="purchase-order")
router.register("order-items", PurchaseItemViewSet, basename="purchase-item")
router.register("transactions", InventoryTransactionViewSet, basename="transaction")
router.register("price-history", PartPriceHistoryViewSet, basename="price-history")
router.register("trade-lists", TradePriceListViewSet, basename="trade-list")
router.register("trade-items", TradePriceItemViewSet, basename="trade-item")
router.register("consume", ConsumeView, basename="consume")

urlpatterns = [path("", include(router.urls))]
