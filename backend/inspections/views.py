from rest_framework import viewsets

from accounts.permissions import IsStaffMember

from .models import Finding, Inspection, InspectionItem
from .serializers import FindingSerializer, InspectionItemSerializer, InspectionSerializer


class InspectionViewSet(viewsets.ModelViewSet):
    queryset = Inspection.objects.select_related("vehicle", "reception").prefetch_related("items", "findings").all()
    serializer_class = InspectionSerializer
    permission_classes = [IsStaffMember]

    def get_queryset(self):
        qs = super().get_queryset()
        vehicle_id = self.request.query_params.get("vehicle")
        if vehicle_id:
            qs = qs.filter(vehicle_id=vehicle_id)
        return qs


class InspectionItemViewSet(viewsets.ModelViewSet):
    queryset = InspectionItem.objects.select_related("inspection").all()
    serializer_class = InspectionItemSerializer
    permission_classes = [IsStaffMember]

    def get_queryset(self):
        qs = super().get_queryset()
        inspection_id = self.request.query_params.get("inspection")
        if inspection_id:
            qs = qs.filter(inspection_id=inspection_id)
        return qs


class FindingViewSet(viewsets.ModelViewSet):
    queryset = Finding.objects.select_related("inspection", "item").all()
    serializer_class = FindingSerializer
    permission_classes = [IsStaffMember]

    def get_queryset(self):
        qs = super().get_queryset()
        for key in ("severity", "status", "inspection"):
            v = self.request.query_params.get(key)
            if v:
                qs = qs.filter(**{key: v} if key != "inspection" else {"inspection_id": v})
        return qs
