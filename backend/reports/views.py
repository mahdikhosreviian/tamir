from datetime import timedelta

from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from accounts.permissions import OwnerOnly


@api_view(["GET"])
@permission_classes([OwnerOnly])
def overview(request):
    from customers.models import Customer
    from finance.models import Expense, Invoice, InvoiceItem, Payment
    from inventory.models import Part
    from receptions.models import Reception
    from repairs.models import RepairOrder

    today = timezone.now().date()
    month_start = today.replace(day=1)
    revenue_month = Payment.objects.filter(created_at__date__gte=month_start).aggregate(s=Sum("amount"))["s"] or 0
    expense_month = Expense.objects.filter(date__gte=month_start).aggregate(s=Sum("amount"))["s"] or 0
    repairs_by_status = list(
        RepairOrder.objects.values("status").annotate(n=Count("id")).order_by("status")
    )
    from collections import Counter

    counter = Counter()
    revenue_map = {}
    for it in InvoiceItem.objects.filter(kind="part"):
        counter[it.title] += it.qty
        revenue_map[it.title] = revenue_map.get(it.title, 0) + it.qty * it.unit_price
    top_parts = [
        {"title": t, "qty": counter[t], "revenue": revenue_map[t]}
        for t, _ in counter.most_common(5)
    ]
    new_customers = Customer.objects.filter(created_at__date__gte=month_start).count()
    frequent_ids = (
        Reception.objects.values("customer_id").annotate(n=Count("id")).filter(n__gte=2).values_list("customer_id", flat=True)
    )
    returning_customers = len(set(frequent_ids))
    cutoff = timezone.now() - timedelta(days=180)
    recent_ids = set(Reception.objects.filter(created_at__gte=cutoff).values_list("customer_id", flat=True))
    inactive_customers = Customer.objects.exclude(pk__in=recent_ids).count()
    debtors = 0
    for inv in Invoice.objects.exclude(status__in=["paid", "cancelled", "draft"]):
        if inv.balance > 0:
            debtors += 1
    low_parts = [p for p in Part.objects.all() if p.is_low]
    stock_value = sum(p.stock * p.purchase_price for p in Part.objects.all())
    return Response({
        "revenue_month": revenue_month,
        "expense_month": expense_month,
        "profit_month": revenue_month - expense_month,
        "repairs_by_status": repairs_by_status,
        "top_parts": top_parts,
        "new_customers": new_customers,
        "returning_customers": returning_customers,
        "inactive_customers": inactive_customers,
        "debtors": debtors,
        "low_stock_count": len(low_parts),
        "stock_value": stock_value,
    })
