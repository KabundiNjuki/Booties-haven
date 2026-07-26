"""Small wrapper around the Paystack Transactions API.

Docs: https://paystack.com/docs/api/transaction/

Only the two calls the checkout flow needs are implemented:
  - initialize_transaction: starts a charge, returns an authorization_url
    to redirect the customer to.
  - verify_transaction: confirms what actually happened to a reference,
    used both by the callback view and as a safety-net the webhook can
    also lean on.

Nothing here talks to the database — that's left to payments/views.py,
so this module stays easy to test/reuse on its own.
"""
import requests
from django.conf import settings

BASE_URL = "https://api.paystack.co"
DEFAULT_TIMEOUT = 15


class PaystackError(Exception):
    """Raised when Paystack rejects a request or a network call fails."""


def _secret_key():
    key = getattr(settings, "PAYSTACK_SECRET_KEY", "")
    if not key:
        raise PaystackError(
            "PAYSTACK_SECRET_KEY is not set. Add it to your .env once you have your Paystack API keys."
        )
    return key


def _headers():
    return {
        "Authorization": f"Bearer {_secret_key()}",
        "Content-Type": "application/json",
    }


def _request(method, path, **kwargs):
    url = f"{BASE_URL}{path}"
    try:
        response = requests.request(method, url, headers=_headers(), timeout=DEFAULT_TIMEOUT, **kwargs)
    except requests.RequestException as exc:
        raise PaystackError(f"Could not reach Paystack: {exc}") from exc

    try:
        payload = response.json()
    except ValueError:
        raise PaystackError(f"Paystack returned a non-JSON response (status {response.status_code}).")

    if not response.ok or not payload.get("status"):
        message = payload.get("message", "Unknown error from Paystack.")
        raise PaystackError(message)

    return payload


def initialize_transaction(email, amount_subunit, reference, callback_url, currency="KES", metadata=None):
    """Start a transaction. amount_subunit is the amount in the smallest
    currency unit (e.g. cents/kobo) — for KES that's 1 KES = 100 subunits.

    Returns the Paystack "data" dict, which includes authorization_url,
    access_code, and reference.
    """
    payload = {
        "email": email,
        "amount": amount_subunit,
        "reference": reference,
        "callback_url": callback_url,
        "currency": currency,
    }
    if metadata:
        payload["metadata"] = metadata
    result = _request("POST", "/transaction/initialize", json=payload)
    return result["data"]


def verify_transaction(reference):
    """Look up what actually happened to a reference. Returns Paystack's
    "data" dict (status, amount, channel, paid_at, fees, etc.)."""
    result = _request("GET", f"/transaction/verify/{reference}")
    return result["data"]
