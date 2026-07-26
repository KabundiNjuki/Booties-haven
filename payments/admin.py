from django.contrib import admin

from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "reference", "user", "order", "amount", "currency",
        "status", "channel", "paid_at", "created_at",
    )
    list_filter = ("status", "channel", "currency")
    search_fields = ("reference", "email", "user__username", "user__email", "paystack_transaction_id")
    readonly_fields = [f.name for f in Transaction._meta.fields]
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        # Transactions are only ever created by the checkout/payment flow.
        return False
