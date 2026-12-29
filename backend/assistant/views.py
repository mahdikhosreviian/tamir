from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import Shop

from .engine import DISCLAIMER, analyze, mechanic_summary
from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer


def shop_context():
    shop = (
        Shop.objects.filter(is_active=True).order_by("id").first()
        or Shop.objects.order_by("id").first()
    )
    if not shop:
        return {}
    return {"name": shop.name, "phone": shop.phone, "address": shop.address}


def scope_conversations(user):
    qs = Conversation.objects.prefetch_related("messages").all()
    if user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice"):
        return qs
    customer = getattr(user, "customer_profile", None)
    if customer:
        return qs.filter(customer=customer)
    return qs.none()


class ConversationViewSet(viewsets.ModelViewSet):
    queryset = Conversation.objects.prefetch_related("messages").all()
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        return scope_conversations(self.request.user)

    def perform_create(self, serializer):
        from rest_framework.exceptions import PermissionDenied

        user = self.request.user
        customer = getattr(user, "customer_profile", None)
        if customer and not (user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")):
            vehicle = serializer.validated_data.get("vehicle")
            if vehicle and vehicle.customer_id != customer.id:
                raise PermissionDenied("این خودرو متعلق به شما نیست.")
            serializer.save(customer=customer)
        else:
            serializer.save()

    @action(detail=True, methods=["post"], url_path="ask")
    def ask(self, request, pk=None):
        conversation = self.get_object()
        text = (request.data.get("text") or "").strip()
        if not text:
            return Response({"detail": "متن خالی است."}, status=status.HTTP_400_BAD_REQUEST)
        Message.objects.create(conversation=conversation, role=Message.USER, text=text)
        context = {"shop": shop_context()}
        if conversation.vehicle:
            context["vehicle"] = f"{conversation.vehicle.brand} {conversation.vehicle.model}"
            context["km"] = conversation.vehicle.current_km
            latest = conversation.vehicle.receptions.order_by("-id").first()
            if latest:
                context["status"] = latest.get_status_display()
        result = analyze(text, context)
        reply = Message.objects.create(
            conversation=conversation, role=Message.ASSISTANT, text=result["reply"],
            urgency=result["urgency"], safety=result["safety"],
        )
        return Response(MessageSerializer(reply).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="summary")
    def summary(self, request, pk=None):
        conversation = self.get_object()
        first = conversation.messages.filter(role=Message.USER).first()
        history = {}
        if conversation.vehicle:
            v = conversation.vehicle
            history = {
                "receptions": v.receptions.count(),
                "repairs": v.repair_orders.count(),
                "current_km": v.current_km,
            }
        vehicle = None
        if conversation.vehicle:
            vehicle = f"{conversation.vehicle.brand} {conversation.vehicle.model}"
        return Response(mechanic_summary(first.text if first else "", vehicle, history))

    @action(detail=False, methods=["get"], url_path="disclaimer")
    def disclaimer(self, request):
        return Response({"disclaimer": DISCLAIMER})
