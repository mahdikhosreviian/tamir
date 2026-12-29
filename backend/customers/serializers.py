from rest_framework import serializers

from vehicles.models import Vehicle

from .models import Customer


class CustomerVehicleSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Vehicle
        fields = [
            "id", "brand", "model", "year", "color", "plate", "vin",
            "current_km", "status", "status_label",
        ]


class CustomerSerializer(serializers.ModelSerializer):
    code = serializers.ReadOnlyField()
    vehicles = CustomerVehicleSerializer(many=True, read_only=True)

    class Meta:
        model = Customer
        fields = [
            "id", "code", "user", "shop", "name", "mobile", "mobile2", "address",
            "note", "loyalty_points", "is_active", "created_at",
            "telegram_chat_id", "bale_chat_id", "vehicles",
        ]
        read_only_fields = ["loyalty_points", "created_at", "telegram_chat_id", "bale_chat_id"]
