from rest_framework import serializers

from .models import Finding, Inspection, InspectionItem


class InspectionItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InspectionItem
        fields = ["id", "inspection", "category", "title", "status", "measurement", "note"]


class FindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Finding
        fields = ["id", "inspection", "item", "title", "severity", "suggested_repair", "status", "created_at"]
        read_only_fields = ["created_at"]


class InspectionSerializer(serializers.ModelSerializer):
    items = InspectionItemSerializer(many=True, read_only=True)
    findings = FindingSerializer(many=True, read_only=True)

    class Meta:
        model = Inspection
        fields = ["id", "vehicle", "reception", "mechanic", "note", "created_at", "items", "findings"]
        read_only_fields = ["created_at"]
