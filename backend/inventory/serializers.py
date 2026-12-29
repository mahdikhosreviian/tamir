from rest_framework import serializers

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


class PartCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PartCategory
        fields = ["id", "name"]


class PartSerializer(serializers.ModelSerializer):
    stock = serializers.ReadOnlyField()
    is_low = serializers.ReadOnlyField()

    class Meta:
        model = Part
        fields = [
            "id", "name", "category", "brand", "part_number", "unit",
            "purchase_price", "sale_price", "trade_price", "min_stock",
            "location", "notes", "stock", "is_low", "created_at",
        ]
        read_only_fields = ["created_at"]
        extra_kwargs = {"purchase_price": {"write_only": True}}


class ApprenticePartSerializer(serializers.ModelSerializer):
    """شاگرد: بدون قیمت خرید و صنفی (نه مشاهده، نه تغییر)."""

    stock = serializers.ReadOnlyField()
    is_low = serializers.ReadOnlyField()

    class Meta:
        model = Part
        fields = [
            "id", "name", "category", "brand", "part_number", "unit",
            "sale_price", "min_stock", "location", "notes", "stock", "is_low",
        ]
        read_only_fields = ["sale_price", "min_stock"]


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = ["id", "name", "phone", "address", "notes"]


class PurchaseItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseItem
        fields = ["id", "order", "part", "qty", "purchase_price", "received_qty"]
        read_only_fields = ["received_qty"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    items = PurchaseItemSerializer(many=True, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = ["id", "supplier", "status", "expected_date", "created_at", "items"]
        read_only_fields = ["created_at"]


class TradePriceItemSerializer(serializers.ModelSerializer):
    origin_label = serializers.CharField(source="get_origin_display", read_only=True)

    class Meta:
        model = TradePriceItem
        fields = [
            "id", "price_list", "kind", "origin", "origin_label",
            "title", "vehicle_type", "unit", "price", "notes",
        ]

    def create(self, validated_data):
        price_list = validated_data["price_list"]
        # Item-e jadid tavasot-e form-e khodroi ersal mishe; agar origin nadasht,
        # az khodro (price_list) erth migire ta gheymat-e chinij/irani gom nashe.
        if "origin" not in self.initial_data:
            validated_data["origin"] = price_list.origin
        if "vehicle_type" not in self.initial_data:
            validated_data["vehicle_type"] = price_list.name
        return super().create(validated_data)


class TradePriceListSerializer(serializers.ModelSerializer):
    items = TradePriceItemSerializer(many=True, read_only=True)
    origin_label = serializers.CharField(source="get_origin_display", read_only=True)
    item_count = serializers.SerializerMethodField()

    class Meta:
        model = TradePriceList
        fields = [
            "id", "name", "origin", "origin_label", "version", "effective_from",
            "is_active", "notes", "created_at", "items", "item_count",
        ]
        read_only_fields = ["created_at"]

    def get_item_count(self, obj):
        return len(obj.items.all())


class InventoryTransactionSerializer(serializers.ModelSerializer):
    part_name = serializers.CharField(source="part.name", read_only=True, default="")
    username = serializers.CharField(source="user.username", read_only=True, default="")

    class Meta:
        model = InventoryTransaction
        fields = ["id", "part", "part_name", "kind", "qty", "before", "after", "user", "username", "reason", "ref", "override", "created_at"]
        read_only_fields = ["id", "part_name", "username", "created_at"]


class PartPriceHistorySerializer(serializers.ModelSerializer):
    part_name = serializers.CharField(source="part.name", read_only=True, default="")

    class Meta:
        model = PartPriceHistory
        fields = ["id", "part", "part_name", "purchase_price", "sale_price", "trade_price", "created_at"]
        read_only_fields = ["id", "part_name", "created_at"]
