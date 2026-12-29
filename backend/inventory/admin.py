from django.contrib import admin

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

admin.site.register(PartCategory)
admin.site.register(Supplier)
admin.site.register(PurchaseOrder)
admin.site.register(PurchaseItem)
admin.site.register(InventoryTransaction)
admin.site.register(PartPriceHistory)
admin.site.register(TradePriceList)
admin.site.register(TradePriceItem)


@admin.register(Part)
class PartAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "brand", "sale_price", "min_stock")
    search_fields = ("name", "brand", "part_number")
