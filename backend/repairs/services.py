"""گردش‌کار واحد پذیرش → تعمیر → تست → آماده تحویل → تحویل.

وضعیت پذیرش تنها منبع حقیقت است؛ وضعیت پرونده تعمیر و خودرو از آن مشتق می‌شوند.
هیچ وضعیتی با PATCH مستقیم عوض نمی‌شود؛ فقط از این سرویس.
"""

from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import audit
from integrations.services import after_commit_sms, reception_status_sms
from vehicles.models import Vehicle

from .models import RepairOrder, RepairStatusEvent

RECEPTION_TO_REPAIR = {
    "reception": "waiting",
    "diagnosis": "waiting",
    "repair": "in_progress",
    "waiting_part": "waiting_part",
    "waiting_lathe": "waiting_lathe",
    "lathe": "in_progress",
    "testing": "testing",
    "ready": "ready",
    "delivered": "delivered",
}

VEHICLE_STATUS = {
    "reception": Vehicle.IN_SHOP,
    "diagnosis": Vehicle.IN_SHOP,
    "repair": Vehicle.IN_SHOP,
    "waiting_part": Vehicle.WAITING_PART,
    "waiting_lathe": Vehicle.IN_SHOP,
    "lathe": Vehicle.IN_SHOP,
    "testing": Vehicle.IN_SHOP,
    "ready": Vehicle.READY,
    "delivered": Vehicle.DELIVERED,
}

ALLOWED_TRANSITIONS = {
    "reception": {"diagnosis", "repair"},
    "diagnosis": {"repair", "waiting_part", "waiting_lathe", "lathe"},
    "repair": {"waiting_part", "waiting_lathe", "lathe", "testing"},
    "waiting_part": {"repair", "waiting_lathe", "lathe"},
    "waiting_lathe": {"repair", "waiting_part", "lathe"},
    "lathe": {"repair", "waiting_part", "testing"},
    "testing": {"repair", "ready"},
    # ready→testing فقط برای پرونده‌های قدیمی بدون نتیجه تست (اصلاح داده/تست مجدد).
    "ready": {"delivered", "testing"},
    "delivered": set(),
}


def is_owner(user):
    return bool(
        user
        and user.is_authenticated
        and (user.is_superuser or getattr(user, "user_type", None) == "owner")
    )


def ensure_repair_order(reception, user=None):
    """یک پرونده تعمیر برای پذیرش؛ در برابر درخواست تکراری مقاوم است."""
    ro = RepairOrder.objects.filter(reception_id=reception.pk).order_by("id").first()
    if ro:
        wanted = RECEPTION_TO_REPAIR.get(reception.status, "waiting")
        if ro.status != wanted:
            RepairOrder.objects.filter(pk=ro.pk).update(status=wanted, updated_at=timezone.now())
            ro.refresh_from_db(fields=["status", "updated_at"])
        return ro
    try:
        with transaction.atomic():
            ro = RepairOrder.objects.create(
                reception=reception,
                vehicle_id=reception.vehicle_id,
                title=(reception.problem or "تعمیر خودرو").strip()[:160],
                status=RECEPTION_TO_REPAIR.get(reception.status, "waiting"),
                mechanic=user if user and getattr(user, "is_authenticated", False) else None,
            )
            RepairStatusEvent.objects.create(
                repair_order=ro,
                to_status=ro.status,
                reason="ایجاد خودکار پرونده تعمیر با ثبت پذیرش",
                user=user if user and getattr(user, "is_authenticated", False) else None,
            )
    except IntegrityError:
        ro = RepairOrder.objects.get(reception_id=reception.pk)
    return ro


def change_status(reception, new_status, user=None, reason="", part_name="", part_eta=None):
    from receptions.models import Reception

    new_status = (new_status or "").strip()
    reason = (reason or "").strip()
    part_name = (part_name or "").strip()
    labels = dict(Reception._meta.get_field("status").choices)

    with transaction.atomic():
        rec = Reception.objects.select_for_update().select_related("vehicle").get(pk=reception.pk)
        old = rec.status
        if new_status == old:
            return rec
        if new_status not in RECEPTION_TO_REPAIR:
            raise DjangoValidationError("وضعیت نامعتبر است.")
        if new_status not in ALLOWED_TRANSITIONS.get(old, set()):
            raise DjangoValidationError(
                f"تغییر وضعیت از «{labels.get(old, old)}» به «{labels.get(new_status, new_status)}» مجاز نیست."
            )

        ro = ensure_repair_order(rec, user=user)

        if new_status == "waiting_part" and not (reason or part_name):
            raise DjangoValidationError("برای «منتظر قطعه» دلیل یا نام قطعه را ثبت کنید.")
        if new_status == "ready" and ro.test_passed is not True:
            raise DjangoValidationError("تا ثبت نتیجه تست موفق، وضعیت «آماده تحویل» مجاز نیست.")
        if new_status == "delivered" and not is_owner(user):
            raise PermissionDenied("تحویل خودرو فقط توسط مالک انجام می‌شود.")

        now = timezone.now()
        Reception.objects.filter(pk=rec.pk).update(status=new_status, updated_at=now)

        updates = {"status": RECEPTION_TO_REPAIR[new_status], "updated_at": now}
        if new_status == "waiting_part":
            updates.update(
                waiting_reason=reason,
                part_name=part_name,
                part_eta=part_eta,
                waiting_since=now,
            )
        else:
            updates.update(waiting_reason="", part_name="", part_eta=None, waiting_since=None)

        # ورود به مرحله تست = شروع یک تست تازه (نتیجه قبلی باطل می‌شود).
        if new_status == "testing":
            updates.update(
                test_passed=None,
                test_result="",
                test_notes="",
                tested_by=None,
                tested_at=None,
            )
        if new_status in ("diagnosis", "repair", "waiting_part", "waiting_lathe", "lathe", "testing", "ready") and not ro.started_at:
            updates["started_at"] = now
        if new_status == "delivered":
            updates["ended_at"] = now

        RepairOrder.objects.filter(pk=ro.pk).update(**updates)
        Vehicle.objects.filter(pk=rec.vehicle_id).update(status=VEHICLE_STATUS[new_status])
        event = RepairStatusEvent.objects.create(
            repair_order=ro,
            from_status=old,
            to_status=new_status,
            reason=reason,
            part_name=part_name,
            part_eta=part_eta,
            user=user if user and getattr(user, "is_authenticated", False) else None,
        )
        audit(
            user, "repair.status", f"reception:{rec.pk}",
            f"{old}->{new_status} {reason}".strip(),
        )
        rec.refresh_from_db()
        if new_status == "delivered":
            # تحویل = ارسال خودکار گزارش تعمیرات/فاکتور به پنل مشتری.
            from automation.services import notify_delivery

            notify_delivery(rec)
    if new_status != "delivered":
        after_commit_sms(
            rec.customer,
            f"reception:{rec.pk}:status-event:{event.pk}",
            reception_status_sms(rec, new_status, part_name=part_name, part_eta=part_eta),
        )
    return rec


def record_test(repair_order, passed, result, notes="", user=None):
    """ثبت نتیجه تست نهایی؛ موفق → آماده تحویل، ناموفق → بازگشت به تعمیر."""
    from receptions.models import Reception

    result = (result or "").strip()
    if not result:
        raise DjangoValidationError("نتیجه تست را وارد کنید.")

    with transaction.atomic():
        ro = RepairOrder.objects.select_for_update().get(pk=repair_order.pk)
        rec = Reception.objects.select_for_update().get(pk=ro.reception_id)
        if rec.status != "testing":
            raise DjangoValidationError("ثبت تست فقط در مرحله «تست نهایی» مجاز است.")
        now = timezone.now()
        RepairOrder.objects.filter(pk=ro.pk).update(
            test_passed=bool(passed),
            test_result=result,
            test_notes=(notes or "").strip(),
            tested_by=user if user and getattr(user, "is_authenticated", False) else None,
            tested_at=now,
            updated_at=now,
        )
        ro.refresh_from_db()
        reason = "تست موفق" if passed else f"تست ناموفق: {result}"
        change_status(rec, "ready" if passed else "repair", user=user, reason=reason)
        ro.refresh_from_db()
    return ro


def deliver(reception, user=None):
    """تحویل نهایی فقط توسط مالک و فقط از وضعیت آماده تحویل."""
    from receptions.models import Reception

    if not is_owner(user):
        raise PermissionDenied("تحویل خودرو فقط توسط مالک انجام می‌شود.")
    rec = Reception.objects.select_related("vehicle").get(pk=reception.pk)
    if rec.status == "delivered":
        return rec
    if rec.status != "ready":
        raise DjangoValidationError("تحویل فقط از وضعیت «آماده تحویل» مجاز است.")
    ro = ensure_repair_order(rec, user=user)
    if ro.test_passed is not True:
        raise DjangoValidationError("تست موفق ثبت نشده است؛ تحویل مجاز نیست.")
    return change_status(rec, "delivered", user=user, reason="تحویل به مشتری")
