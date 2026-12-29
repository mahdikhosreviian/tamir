from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ExpenseViewSet, InvoiceItemViewSet, InvoiceViewSet, PaymentViewSet, finance_summary

router = DefaultRouter()
router.register("invoices", InvoiceViewSet, basename="invoice")
router.register("items", InvoiceItemViewSet, basename="invoice-item")
router.register("payments", PaymentViewSet, basename="payment")
router.register("expenses", ExpenseViewSet, basename="expense")

urlpatterns = [
    path("summary/", finance_summary, name="finance-summary"),
    path("", include(router.urls)),
]
