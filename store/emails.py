import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def send_order_confirmation(order, request=None):
    """Sends the order confirmation email. Never raises — a broken SMTP
    config shouldn't take down checkout for a customer who already paid;
    we log it instead so it shows up in ops/monitoring."""
    context = {"order": order, "items": order.items.all(), "STORE_NAME": "Booties Haven"}
    try:
        text_body = render_to_string("emails/order_confirmation.txt", context, request=request)
        html_body = render_to_string("emails/order_confirmation.html", context, request=request)
        msg = EmailMultiAlternatives(
            subject=f"Order #{order.pk} confirmed — {context['STORE_NAME']}",
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[order.email],
        )
        msg.attach_alternative(html_body, "text/html")
        msg.send(fail_silently=False)
        return True
    except Exception:
        logger.exception("Failed to send order confirmation email for order #%s", order.pk)
        return False
