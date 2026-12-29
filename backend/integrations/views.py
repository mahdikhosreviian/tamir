from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import OwnerOnly

from .models import MessageLog, MessageProvider, PaymentIntent, send_message
from .serializers import MessageLogSerializer, MessageProviderSerializer, PaymentIntentSerializer


class MessageProviderViewSet(viewsets.ModelViewSet):
    queryset = MessageProvider.objects.all()
    serializer_class = MessageProviderSerializer
    permission_classes = [OwnerOnly]

    @action(detail=True, methods=["post"], url_path="webhook")
    def setup_webhook(self, request, pk=None):
        """کلید وبهوک می‌سازد (age nabashe) + setWebhook be samte bot.

        Niaz: BACKEND_PUBLIC_URL (env) + bot_token dar config.
        Response: {webhook_url, api_ok} — hame chiz server-side mimanad.
        """
        import secrets

        from django.conf import settings

        from .bot import api_base
        from .models import _http_post_json

        provider = self.get_object()
        if provider.kind not in ("telegram", "bale"):
            return Response({"detail": "فقط تلگرام/بله."}, status=status.HTTP_400_BAD_REQUEST)
        cfg = dict(provider.config or {})
        token = str(cfg.get("bot_token") or "")
        if not token:
            return Response({"detail": "اول توکن ربات را ذخیره کنید."}, status=status.HTTP_400_BAD_REQUEST)
        base = str(getattr(settings, "BACKEND_PUBLIC_URL", "") or "").rstrip("/")
        if not base:
            return Response(
                {"detail": "BACKEND_PUBLIC_URL تنظیم نشده است (env backend)."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not cfg.get("webhook_secret"):
            cfg["webhook_secret"] = secrets.token_urlsafe(24)
            provider.config = cfg
            provider.save(update_fields=["config"])
        url = f"{base}/api/v1/integrate/bots/{provider.kind}/{cfg['webhook_secret']}/webhook/"
        try:
            st, data = _http_post_json(f"{api_base(provider.kind, token)}/setWebhook", {"url": url})
            ok = st == 200 and bool(data.get("ok"))
        except Exception as e:
            return Response({"detail": f"اتصال به API ربات ممکن نشد: {e}"[:200], "webhook_url": url})
        return Response({"webhook_url": url, "api_ok": ok, "api_response": data})


class MessageLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MessageLog.objects.select_related("provider", "customer").all()
    serializer_class = MessageLogSerializer
    permission_classes = [OwnerOnly]

    @action(detail=False, methods=["post"], url_path="send")
    def send(self, request):
        from customers.models import Customer

        customer = None
        if request.data.get("customer"):
            try:
                customer = Customer.objects.get(pk=request.data["customer"])
            except Customer.DoesNotExist:
                return Response({"detail": "مشتری یافت نشد."}, status=status.HTTP_404_NOT_FOUND)
        log = send_message(
            request.data.get("channel", "sms"),
            request.data.get("body", ""),
            customer=customer,
            to=request.data.get("to", ""),
        )
        return Response(MessageLogSerializer(log).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="retry")
    def retry(self, request, pk=None):
        from .models import _deliver

        log = self.get_object()
        if log.status == "sent":
            return Response({"detail": "قبلاً ارسال شده است."}, status=status.HTTP_400_BAD_REQUEST)
        provider = MessageProvider.objects.filter(kind=log.channel, is_active=True).first()
        if not provider:
            log.error = "ارائه‌دهنده فعالی نیست."
            log.save(update_fields=["error"])
            return Response(MessageLogSerializer(log).data)
        log.provider = provider
        log.save(update_fields=["provider"])
        _deliver(log, provider)  # تلاش واقعی مجدد؛ وضعیت صادقانه ثبت می‌شود
        return Response(MessageLogSerializer(log).data)


class BotWebhookView(APIView):
    """گیرنده آپدیت ربات تلگرام/بله (عمومی؛ احراز با webhook_secret در URL).

    Hamiشه 200 (khataha ignore) ta Telegram/Bale retry-storm nakonan."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, kind, secret):
        from .bot import handle_bot_update

        result = handle_bot_update(kind, secret, request.data)
        if result.get("error") == "bad secret":
            return Response({"ok": False}, status=status.HTTP_404_NOT_FOUND)
        return Response({"ok": True})


class PaymentIntentViewSet(viewsets.ModelViewSet):
    queryset = PaymentIntent.objects.select_related("invoice").all()
    serializer_class = PaymentIntentSerializer
    permission_classes = [OwnerOnly]
    http_method_names = ["get", "post", "head", "options"]

    @action(detail=True, methods=["post"], url_path="confirm")
    def confirm(self, request, pk=None):
        intent = self.get_object()
        payment = intent.confirm(user=request.user)
        if payment is None:
            return Response({"detail": "قابل تایید نیست."}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"payment": payment.pk, "status": intent.status})
