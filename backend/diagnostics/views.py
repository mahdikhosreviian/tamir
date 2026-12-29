from rest_framework import viewsets

from accounts.permissions import IsStaffMember

from .models import DiagnosticSession, DTC, ECU, OBDDevice
from .serializers import DiagnosticSessionSerializer, DTCSerializer, ECUSerializer, OBDDeviceSerializer


class OBDDeviceViewSet(viewsets.ModelViewSet):
    queryset = OBDDevice.objects.all()
    serializer_class = OBDDeviceSerializer
    permission_classes = [IsStaffMember]


class DiagnosticSessionViewSet(viewsets.ModelViewSet):
    queryset = DiagnosticSession.objects.select_related("vehicle", "device").prefetch_related("ecus__dtcs").all()
    serializer_class = DiagnosticSessionSerializer
    permission_classes = [IsStaffMember]

    def get_queryset(self):
        qs = super().get_queryset()
        vehicle_id = self.request.query_params.get("vehicle")
        if vehicle_id:
            qs = qs.filter(vehicle_id=vehicle_id)
        return qs


class ECUViewSet(viewsets.ModelViewSet):
    queryset = ECU.objects.select_related("session").prefetch_related("dtcs").all()
    serializer_class = ECUSerializer
    permission_classes = [IsStaffMember]


class DTCViewSet(viewsets.ModelViewSet):
    queryset = DTC.objects.select_related("ecu", "ecu__session").all()
    serializer_class = DTCSerializer
    permission_classes = [IsStaffMember]

    def get_queryset(self):
        qs = super().get_queryset()
        vehicle_id = self.request.query_params.get("vehicle")
        if vehicle_id:
            qs = qs.filter(ecu__session__vehicle_id=vehicle_id)
        code = self.request.query_params.get("code")
        if code:
            qs = qs.filter(code=code)
        return qs
