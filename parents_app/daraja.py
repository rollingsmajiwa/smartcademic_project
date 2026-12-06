"""
Safaricom Daraja (M-Pesa Express / STK Push) helper.

Put this file in the parents app (next to views.py).
Requires:  pip install requests
"""
import base64
from datetime import timedelta, timezone as dt_timezone

import requests
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

try:
    from zoneinfo import ZoneInfo

    NAIROBI = ZoneInfo("Africa/Nairobi")
except Exception:  # Windows without the tzdata package
    NAIROBI = dt_timezone(timedelta(hours=3))


class DarajaError(Exception):
    """Raised when Daraja rejects a request or can't be reached."""


def _base_url():
    env = str(getattr(settings, "MPESA_ENV", "sandbox")).strip().lower()
    return (
        "https://api.safaricom.co.ke"
        if env in ("production", "prod", "live")
        else "https://sandbox.safaricom.co.ke"
    )


def get_access_token():
    """OAuth token, cached for ~50 minutes (Daraja tokens last 1 hour)."""
    cached = cache.get("daraja_access_token")
    if cached:
        return cached

    consumer_key = getattr(settings, "MPESA_CONSUMER_KEY", "")
    consumer_secret = getattr(settings, "MPESA_CONSUMER_SECRET", "")
    if not consumer_key or not consumer_secret:
        raise DarajaError("M-Pesa consumer key or secret is not configured.")

    try:
        res = requests.get(
            f"{_base_url()}/oauth/v1/generate?grant_type=client_credentials",
            auth=(consumer_key, consumer_secret),
            timeout=20,
        )
        res.raise_for_status()
        token = res.json()["access_token"]
    except (requests.RequestException, KeyError, ValueError) as exc:
        raise DarajaError(f"Could not get M-Pesa access token: {exc}") from exc

    cache.set("daraja_access_token", token, 50 * 60)
    return token


def _password_and_timestamp():
    shortcode = str(getattr(settings, "MPESA_SHORTCODE", "")).strip()
    passkey = str(getattr(settings, "MPESA_PASSKEY", "")).strip()
    if not shortcode or not passkey:
        raise DarajaError("M-Pesa shortcode or passkey is not configured.")

    timestamp = timezone.now().astimezone(NAIROBI).strftime("%Y%m%d%H%M%S")
    password = base64.b64encode(
        f"{shortcode}{passkey}{timestamp}".encode("utf-8")
    ).decode("utf-8")
    return shortcode, timestamp, password


def initiate_stk_push(phone_number, amount, account_reference, description="School Fees"):
    """
    phone_number: normalized, e.g. 254712345678
    amount: whole shillings (Daraja does not accept cents)
    Returns the Daraja response dict (contains CheckoutRequestID on success).
    """
    callback_url = str(getattr(settings, "MPESA_CALLBACK_URL", "")).strip()
    if not callback_url:
        raise DarajaError("M-Pesa callback URL is not configured.")

    shortcode, timestamp, password = _password_and_timestamp()
    transaction_type = str(
        getattr(settings, "MPESA_TRANSACTION_TYPE", "CustomerPayBillOnline")
    ).strip()
    party_b = str(getattr(settings, "MPESA_PARTY_B", shortcode)).strip()

    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": transaction_type,
        "Amount": int(amount),
        "PartyA": phone_number,
        "PartyB": party_b,
        "PhoneNumber": phone_number,
        "CallBackURL": callback_url,
        "AccountReference": str(account_reference)[:12] or "FEES",
        "TransactionDesc": str(description)[:13] or "School Fees",
    }

    try:
        res = requests.post(
            f"{_base_url()}/mpesa/stkpush/v1/processrequest",
            json=payload,
            headers={"Authorization": f"Bearer {get_access_token()}"},
            timeout=30,
        )
        data = res.json()
    except (requests.RequestException, ValueError) as exc:
        raise DarajaError(f"Could not reach M-Pesa: {exc}") from exc

    if res.status_code != 200 or str(data.get("ResponseCode")) != "0":
        message = (
            data.get("errorMessage")
            or data.get("ResponseDescription")
            or data.get("CustomerMessage")
            or "STK push rejected."
        )
        raise DarajaError(message)

    return data


def query_stk_status(checkout_request_id):
    """
    Ask Daraja what happened to an STK push (used when the callback never arrived).

    Returns:
      {"in_progress": True}                    the customer has not finished yet
      {"ResultCode": "0", "ResultDesc": ...}   final answer (0 = paid, anything else = not paid)
    Raises DarajaError if Daraja can't be reached or rejects the request.
    """
    shortcode, timestamp, password = _password_and_timestamp()
    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "CheckoutRequestID": checkout_request_id,
    }

    try:
        res = requests.post(
            f"{_base_url()}/mpesa/stkpushquery/v1/query",
            json=payload,
            headers={"Authorization": f"Bearer {get_access_token()}"},
            timeout=30,
        )
        data = res.json()
    except (requests.RequestException, ValueError) as exc:
        raise DarajaError(f"Could not reach M-Pesa: {exc}") from exc

    if res.status_code != 200:
        message = (
            data.get("errorMessage")
            or data.get("ResponseDescription")
            or "STK query rejected."
        )
        if "being processed" in message.lower() or "in progress" in message.lower():
            return {"in_progress": True}
        raise DarajaError(message)

    if data.get("ResultCode") is None and data.get("errorMessage"):
        message = str(data["errorMessage"])
        if "being processed" in message.lower() or "in progress" in message.lower():
            return {"in_progress": True}
        raise DarajaError(message)

    return data