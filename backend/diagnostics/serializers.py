from rest_framework import serializers

from .models import DiagnosticSession, DTC, ECU, OBDDevice


class OBDDeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = OBDDevice
        fields = ["id", "name", "connection", "is_active"]


class DTCSerializer(serializers.ModelSerializer):
    class Meta:
        model = DTC
        fields = ["id", "ecu", "code", "description", "status", "freeze_frame", "mechanic_note", "created_at"]
        read_only_fields = ["created_at"]


class ECUSerializer(serializers.ModelSerializer):
    dtcs = DTCSerializer(many=True, read_only=True)

    class Meta:
        model = ECU
        fields = ["id", "session", "name", "protocol", "dtcs"]


class DiagnosticSessionSerializer(serializers.ModelSerializer):
    ecus = ECUSerializer(many=True, read_only=True)

    class Meta:
        model = DiagnosticSession
        fields = ["id", "vehicle", "device", "protocol", "mileage", "note", "started_at", "ended_at", "ecus"]
        read_only_fields = ["started_at"]
