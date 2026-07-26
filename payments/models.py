from django.conf import settings
from django.db import models
from django.utils.dateparse import parse_datetime


class Transaction(models.Model):
    """A local record of a Paystack transaction attempt.

    One of these is created the moment we ask Paystack to initialize a
    charge, then updated (via the callback view and/or the webhook) once
    Paystack tells us what actually happened. Keeping this table means we
    have our own copy of "what Paystack says happened", independent of
    always having to call their API — similar to how it shows up in the
    Paystack dashboard's Transactions list.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"
        ABANDONED = "abandoned", "Abandoned"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    order = models.ForeignKey(
        "store.Order",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )

    reference = models.CharField(max_length=100, unique=True, db_index=True)
    # Paystack's internal numeric transaction id, filled in once verified.
    paystack_transaction_id = models.CharField(max_length=50, blank=True)

    email = models.EmailField()
    # Amount in the main currency unit (e.g. 1500.00 KES), for display.
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    # Amount actually sent to/received from Paystack, in the smallest
    # currency subunit (what Paystack calls "kobo" regardless of currency).
    amount_subunit = models.BigIntegerField()
    currency = models.CharField(max_length=10, default="KES")

    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    channel = models.CharField(max_length=30, blank=True, help_text="card, mobile_money, bank, ussd, etc.")
    gateway_response = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    authorization_url = models.URLField(blank=True)
    access_code = models.CharField(max_length=100, blank=True)

    fees = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    # Full raw payload from Paystack's initialize/verify/webhook response,
    # kept for audits and for anything we didn't model explicitly above.
    raw_payload = models.JSONField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} – {self.get_status_display()} – {self.currency} {self.amount}"

    def mark_from_paystack(self, data):
        """Update fields from a Paystack transaction object (as returned by
        both the verify endpoint and the charge.success webhook event)."""
        status = data.get("status", self.status)
        self.status = {
            "success": self.Status.SUCCESS,
            "failed": self.Status.FAILED,
            "abandoned": self.Status.ABANDONED,
        }.get(status, self.Status.PENDING)
        self.paystack_transaction_id = str(data.get("id", self.paystack_transaction_id))
        self.channel = data.get("channel", self.channel)
        self.gateway_response = data.get("gateway_response", self.gateway_response) or ""
        paid_at = data.get("paid_at")
        if paid_at:
            self.paid_at = parse_datetime(paid_at) or self.paid_at
        fees = data.get("fees")
        if fees is not None:
            try:
                self.fees = int(fees) / 100
            except (TypeError, ValueError):
                pass
        self.raw_payload = data
