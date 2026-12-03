"""
Safaricom Daraja (M-Pesa Express / STK Push) helper.

Put this file in the same app as ParentFeePayView (the parents app).
Requires:  pip install requests
"""
import base64
from zoneinfo import ZoneInfo

import requests
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

NAIROBI = ZoneInfo("Africa/Nairobi")


class DarajaError(Exception):
    """Raised when Daraja rejects a request or can't be reached."""


def _base_url():
    env = getattr(settings, "MPESA_ENV", "sandbox").lower()
    return "https://api.safaricom.co.ke" if env == "production" else "https://sandbox.safaricom.co.ke"


def get_access_token():
    """OAuth token, cached for ~50 minutes (Daraja tokens last 1 hour)."""
    cached = cache.get("daraja_access_token")
    if cached:
        return cached

    try:
        res = requests.get(
            f"{_base_url()}/oauth/v1/generate?grant_type=client_credentials",
            auth=(settings.MPESA_CONSUMER_KEY, settings.MPESA_CONSUMER_SECRET),
            timeout=20,
        )
        res.raise_for_status()
        token = res.json()["access_token"]
    except (requests.RequestException, KeyError, ValueError) as exc:
        raise DarajaError(f"Could not get M-Pesa access token: {exc}") from exc

    cache.set("daraja_access_token", token, 50 * 60)
    return token


def initiate_stk_push(phone_number, amount, account_reference, description="School Fees"):
    """
    phone_number: normalized, e.g. 254712345678
    amount: whole shillings (Daraja does not accept cents)
    Returns the Daraja response dict (contains CheckoutRequestID on success).
    """
    shortcode = str(settings.MPESA_SHORTCODE)
    timestamp = timezone.now().astimezone(NAIROBI).strftime("%Y%m%d%H%M%S")
    password = base64.b64encode(
        f"{shortcode}{settings.MPESA_PASSKEY}{timestamp}".encode()
    ).decode()

    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",  # use "CustomerBuyGoodsOnline" for a Till
        "Amount": int(amount),
        "PartyA": phone_number,
        "PartyB": shortcode,
        "PhoneNumber": phone_number,
        "CallBackURL": settings.MPESA_CALLBACK_URL,
        "AccountReference": str(account_reference)[:12],
        "TransactionDesc": str(description)[:13],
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
        message = data.get("errorMessage") or data.get("ResponseDescription") or "STK push rejected."
        raise DarajaError(message)

    return data