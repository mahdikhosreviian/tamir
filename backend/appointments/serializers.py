from rest_framework import serializers

from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    customer_mobile = serializers.CharField(source="customer.mobile", read_only=True)

    class Meta:
        model = Appointment
        fields = [
            "id", "customer", "customer_name", "customer_mobile",
            "vehicle", "service", "date", "time",
            "note", "status", "mechanic", "created_at",
        ]
        read_only_fields = ["created_at"]
        extra_kwargs = {"customer": {"required": False}}
