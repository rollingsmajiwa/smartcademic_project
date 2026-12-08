"""
Safaricom Daraja (M-Pesa Express / STK Push) helper.

Put this file in the parents app (next to views.py).
Requires:  pip install requests
"""
import base64
import logging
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


logger = logging.getLogger(__name__)


class DarajaError(Exception):
    """Raised when Daraja rejects a request or can't be reached."""


def _env_name():
    """Accepts either setting name: MPESA_ENV or MPESA_ENVIRONMENT."""
    value = getattr(settings, "MPESA_ENV", None) or getattr(settings, "MPESA_ENVIRONMENT", None)
    return str(value or "sandbox").strip().lower()


def _base_url():
    """
    'production' always uses Safaricom's live API. Otherwise MPESA_BASE_URL is used if you
    set it, and the sandbox is the default.
    """
    if _env_name() == "production":
        return "https://api.safaricom.co.ke"
    custom = str(getattr(settings, "MPESA_BASE_URL", "") or "").strip().rstrip("/")
    return custom or "https://sandbox.safaricom.co.ke"


def get_access_token():
    """OAuth token, cached for ~50 minutes (Daraja tokens last 1 hour)."""
    cache_key = f"daraja_access_token:{_base_url()}"
    cached = cache.get(cache_key)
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

    cache.set(cache_key, token, 50 * 60)
    return token


def _password_and_timestamp():
    shortcode = str(settings.MPESA_SHORTCODE).strip()
    passkey = str(settings.MPESA_PASSKEY).strip()
    timestamp = timezone.now().astimezone(NAIROBI).strftime("%Y%m%d%H%M%S")
    password = base64.b64encode(
        f"{shortcode}{passkey}{timestamp}".encode()
    ).decode()
    return shortcode, timestamp, password


def initiate_stk_push(
    phone_number,
    amount,
    account_reference,
    description="School Fees",
    callback_url=None,
):
    """
    phone_number: normalized, e.g. 254712345678
    amount: whole shillings (Daraja does not accept cents)
    callback_url: optional override (e.g. MPESA_WORKER_CALLBACK_URL); defaults to MPESA_CALLBACK_URL
    Returns the Daraja response dict (contains CheckoutRequestID on success).
    """
    resolved_callback_url = str(
        callback_url or getattr(settings, "MPESA_CALLBACK_URL", "") or ""
    ).strip()
    if not resolved_callback_url:
        raise DarajaError("M-Pesa CallBackURL is not configured.")

    shortcode, timestamp, password = _password_and_timestamp()

    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",  # use "CustomerBuyGoodsOnline" for a Till
        "Amount": int(amount),
        "PartyA": phone_number,
        "PartyB": shortcode,
        "PhoneNumber": phone_number,
        "CallBackURL": resolved_callback_url,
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

    masked = f"{phone_number[:5]}****{phone_number[-3:]}" if phone_number else ""
    logger.info(
        "STK push: env=%s base=%s shortcode=%s phone=%s amount=%s http=%s code=%s checkout=%s msg=%s",
        _env_name(),
        _base_url(),
        shortcode,
        masked,
        int(amount),
        res.status_code,
        data.get("ResponseCode"),
        data.get("CheckoutRequestID"),
        data.get("CustomerMessage") or data.get("ResponseDescription") or data.get("errorMessage"),
    )

    if res.status_code != 200 or str(data.get("ResponseCode")) != "0":
        message = data.get("errorMessage") or data.get("ResponseDescription") or "STK push rejected."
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
        "CheckoutRequestID": str(checkout_request_id).strip(),
    }

    try:
        res = requests.post(
            f"{_base_url()}/mpesa/stkpushquery/v1/query",
            json=payload,
            headers={"Authorization": f"Bearer {get_access_token()}"},
            timeout=30,
        )
        data = res.json() if res.text else {}
    except (requests.RequestException, ValueError) as exc:
        raise DarajaError(f"Could not reach M-Pesa: {exc}") from exc

    if not isinstance(data, dict):
        data = {}

    raw_error = (
        data.get("errorMessage")
        or data.get("ResponseDescription")
        or data.get("ResultDesc")
        or ""
    ).strip()

    logger.info(
        "STK query: env=%s checkout=%s http=%s code=%s result=%s msg=%s",
        _env_name(),
        checkout_request_id,
        res.status_code,
        data.get("ResponseCode"),
        data.get("ResultCode"),
        raw_error or "STK query rejected.",
    )

    in_progress_markers = (
        "being processed",
        "transaction is being processed",
        "in progress",
        "still pending",
    )
    if any(marker in raw_error.lower() for marker in in_progress_markers):
        return {"in_progress": True}

    if res.status_code != 200:
        detail = raw_error or f"STK query rejected (HTTP {res.status_code})."
        raise DarajaError(detail)

    if "ResultCode" not in data and str(data.get("ResponseCode")) not in {"", "0"}:
        detail = raw_error or "STK query rejected."
        raise DarajaError(detail)

    return data