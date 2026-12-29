from rest_framework import serializers

from .models import MileageEvent, Vehicle


class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = [
            "id", "customer", "brand", "model", "year", "color",
            "plate", "vin", "current_km", "status", "created_at",
        ]
        read_only_fields = ["created_at"]


class MileageEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = MileageEvent
        fields = ["id", "vehicle", "km", "source", "created_at"]
        read_only_fields = ["created_at"]
