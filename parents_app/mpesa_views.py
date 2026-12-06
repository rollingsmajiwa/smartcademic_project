"""
M-Pesa views for the parents app:
- MpesaCallbackView        Safaricom calls this with the STK result (no login)
- ParentPaymentStatusView  the portal polls this to see how a payment is going

Put this file in the parents app (next to views.py).
"""
import logging
from datetime import timedelta

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from admin_app.models import FeePayment, MpesaCallbackLog, ParentProfile

from .daraja import DarajaError, query_stk_status
from .fee_services import _parse_int_or_none, describe_result, process_stk_result
from .views import IsParentUser

logger = logging.getLogger(__name__)

# Safaricom expects this exact acknowledgement, whatever happened on our side.
ACK = {"ResultCode": 0, "ResultDesc": "Accepted"}

# How long to wait for the callback before asking Daraja directly.
QUERY_AFTER = timedelta(seconds=20)

STATUS_MESSAGES = {
    "COMPLETED": "Payment received. Thank you!",
    "FAILED": "The payment was not completed. You can try again.",
    "PENDING": "Waiting for you to enter your M-Pesa PIN...",
}


def _metadata_to_dict(callback):
    items = (callback.get("CallbackMetadata") or {}).get("Item") or []
    return {
        item.get("Name"): item.get("Value")
        for item in items
        if isinstance(item, dict) and item.get("Name")
    }


def _save_log(**fields):
    """Audit trail. A logging problem must never stop a payment being processed."""
    try:
        return MpesaCallbackLog.objects.create(**fields)
    except Exception:  # noqa: BLE001
        logger.exception("Could not save M-Pesa callback log")
        return None


class MpesaCallbackView(APIView):
    """
    POST /api/parents/mpesa/callback/<secret>/
    Called by Safaricom, not by the browser, so there is no login.
    The secret in the URL stops random people from posting fake "paid" results.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, secret):
        expected = getattr(settings, "MPESA_CALLBACK_SECRET", "")
        if not expected or secret != expected:
            logger.warning("M-Pesa callback rejected: wrong or missing secret")
            return Response({"detail": "Not found."}, status=404)

        body = request.data if isinstance(request.data, dict) else {}
        stk_body = body.get("Body") if isinstance(body.get("Body"), dict) else {}
        callback = stk_body.get("stkCallback") if isinstance(stk_body.get("stkCallback"), dict) else {}

        checkout_id = str(callback.get("CheckoutRequestID") or "").strip()
        result_code = callback.get("ResultCode")
        result_desc = str(callback.get("ResultDesc") or "")
        meta = _metadata_to_dict(callback)
        parsed_code = _parse_int_or_none(result_code)

        # 1. Keep the raw payload first, so every callback can be reconciled later.
        log = _save_log(
            source="callback",
            checkout_request_id=checkout_id,
            merchant_request_id=str(callback.get("MerchantRequestID") or ""),
            result_code=parsed_code,
            result_desc=result_desc[:255],
            mpesa_receipt=str(meta.get("MpesaReceiptNumber") or "")[:50],
            payload=body,
            outcome="received",
        )

        if not checkout_id:
            logger.warning("M-Pesa callback without CheckoutRequestID: %s", body)
            if log:
                log.outcome = "rejected"
                log.save(update_fields=["outcome"])
            return Response(ACK)

        # 2. Apply it (idempotent: duplicates are ignored).
        try:
            outcome, _payment = process_stk_result(checkout_id, result_code, result_desc, meta)
        except Exception:  # noqa: BLE001
            logger.exception("Error processing M-Pesa callback for %s", checkout_id)
            outcome = "error"

        if log:
            log.outcome = outcome
            log.save(update_fields=["outcome"])
        return Response(ACK)


class ParentPaymentStatusView(APIView):
    """
    GET /api/parents/me/fees/payments/<id>/status/
    Lets the portal poll a payment. If the callback is late (or lost), this asks
    Daraja directly after 20 seconds, so a payment never stays PENDING forever.
    """

    permission_classes = [permissions.IsAuthenticated, IsParentUser]

    def get(self, request, pk):
        parent = get_object_or_404(ParentProfile, user=request.user)
        payment = get_object_or_404(
            FeePayment.objects.select_related(
                "fee_account__student", "fee_account__fee_structure"
            ),
            pk=pk,
            fee_account__student__in=parent.children.all(),
        )

        old_enough = bool(payment.paid_at) and (timezone.now() - payment.paid_at >= QUERY_AFTER)
        if payment.status == "PENDING" and payment.checkout_request_id and old_enough:
            try:
                result = query_stk_status(payment.checkout_request_id)
            except DarajaError as exc:
                logger.info("STK query for payment %s not conclusive: %s", payment.pk, exc)
                result = None

            if (
                isinstance(result, dict)
                and not result.get("in_progress")
                and result.get("ResultCode") is not None
            ):
                code = result.get("ResultCode")
                desc = str(result.get("ResultDesc") or "")
                status_log = _save_log(
                    source="status_query",
                    checkout_request_id=payment.checkout_request_id,
                    result_code=_parse_int_or_none(code),
                    result_desc=desc[:255],
                    payload=result,
                    outcome="received",
                )
                outcome, _ = process_stk_result(payment.checkout_request_id, code, desc, {})
                if status_log:
                    status_log.outcome = outcome
                    status_log.save(update_fields=["outcome"])
                payment.refresh_from_db()

        reason = ""
        if payment.status == "FAILED":
            log = (
                MpesaCallbackLog.objects.filter(checkout_request_id=payment.checkout_request_id)
                .exclude(result_code__isnull=True)
                .order_by("-id")
                .first()
            )
            if log:
                reason = describe_result(log.result_code, log.result_desc)

        return Response(
            {
                "id": payment.id,
                "status": payment.status,
                "status_display": payment.get_status_display(),
                "reference_code": payment.reference_code,
                "amount": str(payment.amount),
                "balance": f"{payment.fee_account.balance:.2f}",
                "message": STATUS_MESSAGES.get(payment.status, ""),
                "reason": reason,
            }
        )