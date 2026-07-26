import hashlib
import hmac
import json
import logging
import uuid

from django.conf import settings
from django.contrib import messages
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from store.emails import send_order_confirmation
from store.models import Order

from . import paystack
from .models import Transaction

logger = logging.getLogger(__name__)


def _apply_verified_data(txn, data):
    """Update a Transaction (and its Order, if paid) from Paystack's
    verify/webhook payload. Shared by the callback and webhook views so
    both paths behave identically no matter which one lands first."""
    txn.mark_from_paystack(data)
    txn.save()

    order = txn.order
    if not order:
        return

    if txn.status == Transaction.Status.SUCCESS and order.status == Order.Status.PENDING:
        order.status = Order.Status.CONFIRMED
        order.save(update_fields=["status"])
        # Paystack's own receipt data is already saved on the Transaction
        # (raw_payload, reference, channel, paid_at, fees...); this email
        # is just the customer-facing notification that payment cleared.
        send_order_confirmation(order)
    elif txn.status in (Transaction.Status.FAILED, Transaction.Status.ABANDONED):
        # Leave the order as "pending" rather than auto-cancelling it --
        # a failed card attempt shouldn't silently kill an order the
        # customer might retry or settle another way (M-Pesa, COD, a
        # second card attempt). Staff can cancel it from the admin if the
        # customer never follows up.
        pass


@require_GET
def payment_callback(request):
    """Where Paystack's checkout page redirects the customer's browser
    back to after they attempt payment. We treat this purely as a
    "go check what happened" trigger -- the actual verdict always comes
    from calling /transaction/verify, never trusted from the query string
    alone.
    """
    reference = request.GET.get("reference") or request.GET.get("trxref")
    if not reference:
        messages.error(request, "Missing payment reference.")
        return redirect("store:cart")

    try:
        txn = Transaction.objects.select_related("order").get(reference=reference)
    except Transaction.DoesNotExist:
        messages.error(request, "We couldn't find that transaction.")
        return redirect("store:cart")

    try:
        data = paystack.verify_transaction(reference)
        _apply_verified_data(txn, data)
    except paystack.PaystackError as exc:
        logger.warning("Paystack verify failed for %s: %s", reference, exc)
        messages.error(request, "We couldn't confirm your payment yet. If money left your account, it will reflect shortly.")
        if txn.order:
            return redirect("store:order_confirmation", order_id=txn.order_id)
        return redirect("store:cart")

    if txn.status == Transaction.Status.SUCCESS:
        messages.success(request, "Payment received — thank you!")
    else:
        messages.error(request, f"Payment {txn.get_status_display().lower()}. You can try again or choose another payment method.")

    if txn.order:
        return redirect("store:order_confirmation", order_id=txn.order_id)
    return redirect("store:cart")


def retry_payment(request, order_id):
    """Lets a customer re-attempt payment for their own order, if it's a
    card order that hasn't been confirmed yet (failed/abandoned attempt,
    or they closed the Paystack tab before finishing). Works for guest
    orders too, identified via the same session key used to reach the
    order confirmation page in the first place."""
    if request.user.is_authenticated:
        order = get_object_or_404(Order, pk=order_id, user=request.user)
    else:
        last_order_id = request.session.get("last_order_id")
        if str(last_order_id) != str(order_id):
            messages.error(request, "Order not found.")
            return redirect("store:shop")
        order = get_object_or_404(Order, pk=order_id, user__isnull=True)

    if order.payment_method != Order.PaymentMethod.CARD or order.status != Order.Status.PENDING:
        messages.error(request, "This order doesn't need a new payment.")
        return redirect("store:order_confirmation", order_id=order.id)

    user_key = str(request.user.id) if request.user.is_authenticated else "GUEST"
    reference = f"BH-{user_key}-{uuid.uuid4().hex[:10].upper()}"
    currency = getattr(settings, "PAYSTACK_CURRENCY", "KES")
    amount_subunit = int((order.total * 100).to_integral_value())
    callback_url = request.build_absolute_uri(reverse("payments:callback"))

    try:
        data = paystack.initialize_transaction(
            email=order.email,
            amount_subunit=amount_subunit,
            reference=reference,
            callback_url=callback_url,
            currency=currency,
            metadata={"full_name": order.full_name, "phone": order.phone},
        )
    except paystack.PaystackError as exc:
        messages.error(request, f"We couldn't start your card payment ({exc}).")
        return redirect("store:order_confirmation", order_id=order.id)

    Transaction.objects.create(
        user=request.user if request.user.is_authenticated else None,
        order=order,
        reference=reference,
        email=order.email,
        amount=order.total,
        amount_subunit=amount_subunit,
        currency=currency,
        authorization_url=data.get("authorization_url", ""),
        access_code=data.get("access_code", ""),
    )
    return redirect(data["authorization_url"])


@csrf_exempt
@require_POST
def paystack_webhook(request):
    """Server-to-server notifications from Paystack. This is the
    authoritative path (the callback view above is just a UX nicety for
    the customer's browser) -- configure this URL in the Paystack
    dashboard under Settings -> API Keys & Webhooks.
    """
    secret = getattr(settings, "PAYSTACK_SECRET_KEY", "")
    signature = request.headers.get("x-paystack-signature", "")
    body = request.body

    if not secret:
        logger.error("PAYSTACK_SECRET_KEY not configured; rejecting webhook.")
        return HttpResponseBadRequest("Not configured")

    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha512).hexdigest()
    if not hmac.compare_digest(expected, signature):
        logger.warning("Invalid Paystack webhook signature.")
        return HttpResponseBadRequest("Invalid signature")

    try:
        event = json.loads(body)
    except ValueError:
        return HttpResponseBadRequest("Invalid JSON")

    event_type = event.get("event")
    data = event.get("data", {})
    reference = data.get("reference")

    if event_type in ("charge.success", "charge.failed") and reference:
        try:
            txn = Transaction.objects.select_related("order").get(reference=reference)
        except Transaction.DoesNotExist:
            logger.warning("Webhook for unknown reference %s", reference)
            return HttpResponse(status=200)
        _apply_verified_data(txn, data)

    # Always 200 once we've parsed and acknowledged the event, so Paystack
    # doesn't keep retrying -- unhandled event types are simply ignored.
    return HttpResponse(status=200)
