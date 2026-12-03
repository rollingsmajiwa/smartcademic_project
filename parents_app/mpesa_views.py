"""
Receives the STK Push result from Safaricom and updates the FeePayment.
Put this file in the same app as ParentFeePayView (the parents app).
"""
import logging
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from admin_app.models import FeePayment

logger = logging.getLogger(__name__)

# Safaricom expects this exact acknowledgement, whatever happened on our side.
ACK = {"ResultCode": 0, "ResultDesc": "Accepted"}


def _metadata_to_dict(callback):
    items = (callback.get("CallbackMetadata") or {}).get("Item") or []
    return {item.get("Name"): item.get("Value") for item in items if item.get("Name")}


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
            return Response({"detail": "Not found."}, status=404)

        body = request.data if isinstance(request.data, dict) else {}
        callback = (body.get("Body") or {}).get("stkCallback") or {}
        checkout_id = callback.get("CheckoutRequestID")
        result_code = callback.get("ResultCode")

        if not checkout_id:
            logger.warning("M-Pesa callback without CheckoutRequestID: %s", body)
            return Response(ACK)

        with transaction.atomic():
            payment = (
                FeePayment.objects.select_for_update()
                .filter(checkout_request_id=checkout_id)
                .first()
            )
            if not payment:
                logger.warning("M-Pesa callback for unknown CheckoutRequestID %s", checkout_id)
                return Response(ACK)

            # Safaricom can retry; never process the same payment twice.
            if payment.status != "PENDING":
                return Response(ACK)

            if result_code == 0:
                meta = _metadata_to_dict(callback)
                receipt = meta.get("MpesaReceiptNumber")
                paid_amount = Decimal(str(meta.get("Amount", payment.amount)))

                if paid_amount != payment.amount:
                    logger.warning(
                        "Amount mismatch for %s: expected %s, got %s",
                        checkout_id, payment.amount, paid_amount,
                    )
                    payment.amount = paid_amount  # trust what M-Pesa actually took

                if receipt and not FeePayment.objects.filter(reference_code=receipt).exists():
                    payment.reference_code = receipt
                payment.status = "COMPLETED"
            else:
                # 1032 = cancelled by user, 1 = insufficient funds, 2001 = wrong PIN, etc.
                payment.status = "FAILED"
                logger.info(
                    "STK failed for %s: %s %s",
                    checkout_id, result_code, callback.get("ResultDesc"),
                )

            payment.save()

        return Response(ACK)