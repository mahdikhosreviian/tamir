"""داده‌های پرونده واحد خودرو/پذیرش برای کارکنان + فهرست تعمیرهای فعال."""

from django.db.models import Prefetch

from inventory.models import InventoryTransaction
from panel.models import Estimate
from repairs.models import RepairOrder
from vehicles.models import Vehicle

from .models import Reception


def is_owner(user):
    return bool(
        getattr(user, "is_superuser", False)
        or getattr(user, "user_type", None) == "owner"
    )


def _iso(value):
    return value.isoformat() if value else None


def _customer_data(reception):
    c = reception.customer
    return {"id": c.id, "name": c.name, "mobile": c.mobile}


def _vehicle_data(reception):
    v = reception.vehicle
    return {
        "id": v.id,
        "label": f"{v.brand} {v.model}".strip(),
        "brand": v.brand,
        "model": v.model,
        "plate": v.plate,
        "current_km": v.current_km,
        "status": v.status,
        "status_label": dict(Vehicle.STATUS_CHOICES).get(v.status, v.status),
    }


def _estimate_summary(reception, owner):
    from panel.serializers import EstimateSerializer

    estimates = list(reception.estimates.all())
    estimate = next((e for e in estimates if e.status == "pending"), None) or (
        estimates[0] if estimates else None
    )
    if not estimate:
        return None
    if owner:
        return EstimateSerializer(estimate).data
    return {"id": estimate.id, "status": estimate.status}


def _invoices(reception):
    rows = []
    totals = {"total": 0, "paid": 0, "balance": 0}
    invoices = reception.invoices.exclude(status="cancelled").prefetch_related("payments")
    for inv in invoices:
        row = {
            "id": inv.id,
            "number": inv.number,
            "status": inv.status,
            "total": inv.total,
            "paid": inv.paid_amount,
            "balance": inv.balance,
        }
        rows.append(row)
        totals["total"] += row["total"]
        totals["paid"] += row["paid"]
        totals["balance"] += row["balance"]
    return {"items": rows, "totals": totals}


def _part_usage(reception, repair):
    if not repair:
        return []
    txns = (
        InventoryTransaction.objects.select_related("part", "user")
        .filter(ref=repair.number)
        .order_by("-created_at")[:50]
    )
    return [
        {
            "id": t.id,
            "part": t.part_id,
            "part_name": t.part.name,
            "kind": t.kind,
            "qty": abs(t.qty),
            "reason": t.reason,
            "user": t.user.username if t.user else "",
            "created_at": _iso(t.created_at),
        }
        for t in txns
    ]


def casefile_payload(reception, user):
    from repairs.serializers import RepairOperationSerializer, RepairOrderSerializer

    from .serializers import ReceptionPhotoSerializer, ReceptionSerializer

    owner = is_owner(user)
    repair = (
        reception.repair_orders.select_related("mechanic", "tested_by")
        .order_by("id")
        .first()
    )
    payload = {
        "reception": ReceptionSerializer(reception).data,
        "customer": _customer_data(reception),
        "vehicle": _vehicle_data(reception),
        "repair": RepairOrderSerializer(repair).data if repair else None,
        "status_events": [],
        "operations": [],
        "photos": ReceptionPhotoSerializer(reception.photos.all(), many=True).data,
        "parts": _part_usage(reception, repair),
        "estimate": _estimate_summary(reception, owner),
        "invoices": _invoices(reception) if owner else None,
    }
    if repair:
        events = repair.status_events.select_related("user").all()[:30]
        payload["status_events"] = [
            {
                "id": e.id,
                "from_status": e.from_status,
                "to_status": e.to_status,
                "reason": e.reason,
                "part_name": e.part_name,
                "part_eta": _iso(e.part_eta),
                "user": e.user.username if e.user else "",
                "created_at": _iso(e.created_at),
            }
            for e in events
        ]
        payload["operations"] = RepairOperationSerializer(
            repair.operations.select_related("user").all()[:100], many=True
        ).data
    return payload


ACTIVE_REPAIR_PREFETCH = Prefetch(
    "repair_orders",
    queryset=RepairOrder.objects.select_related("mechanic", "tested_by")
    .prefetch_related("operations", "status_events")
    .order_by("id"),
    to_attr="case_repairs",
)

ACTIVE_ESTIMATE_PREFETCH = Prefetch(
    "estimates",
    queryset=Estimate.objects.prefetch_related("lines").order_by("-created_at"),
    to_attr="case_estimates",
)


def active_queryset():
    return (
        Reception.objects.exclude(status="delivered")
        .select_related("customer", "vehicle")
        .prefetch_related(ACTIVE_REPAIR_PREFETCH, ACTIVE_ESTIMATE_PREFETCH)
    )


def active_row(reception, user):
    from repairs.serializers import RepairOrderSerializer

    owner = is_owner(user)
    repair = reception.case_repairs[0] if reception.case_repairs else None
    estimates = reception.case_estimates
    estimate = next((e for e in estimates if e.status == "pending"), None) or (
        estimates[0] if estimates else None
    )
    last_operation = None
    last_operation_at = None
    if repair:
        ops = list(repair.operations.all())
        if ops:
            op = ops[0]
            last_operation_at = op.created_at
            last_operation = {
                "kind": op.kind,
                "text": op.text,
                "user": op.user.username if op.user else "",
                "at": _iso(op.created_at),
            }
    waiting = None
    if repair and (repair.waiting_since or reception.status == "waiting_part"):
        waiting = {
            "reason": repair.waiting_reason,
            "part_name": repair.part_name,
            "part_eta": _iso(repair.part_eta),
            "since": _iso(repair.waiting_since),
        }
    last_activity = reception.updated_at
    if repair and repair.updated_at > last_activity:
        last_activity = repair.updated_at
    if last_operation_at and last_operation_at > last_activity:
        last_activity = last_operation_at
    return {
        "id": reception.id,
        "number": reception.number,
        "status": reception.status,
        "status_label": reception.status_label,
        "customer": _customer_data(reception),
        "vehicle": _vehicle_data(reception),
        "km": reception.km,
        "problem": reception.problem,
        "priority": reception.priority,
        "repair": RepairOrderSerializer(repair).data if repair else None,
        "waiting": waiting,
        "last_operation": last_operation,
        "last_activity": _iso(last_activity),
        "estimate": {
            "status": estimate.status if estimate else None,
            "total": estimate.total if estimate and owner else None,
        },
        "created_at": _iso(reception.created_at),
    }
