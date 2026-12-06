"""
Shared fee payment logic used by the web portal, the WhatsApp bot, the Daraja
callback, the status endpoint and the admin dashboard.

Put this file in the parents app (next to views.py).
"""
import logging
import uuid
from datetime import timedelta
from decimal import Decimal, InvalidOperation, ROUND_CEILING

from django.db import transaction
from django.utils import timezone

from admin_app.models import (
    FeePayment,
    MpesaCallbackLog,
    ParentProfile,
    StudentFeeAccount,
    normalize_phone_number,
)

from .daraja import DarajaError, initiate_stk_push, query_stk_status

logger = logging.getLogger(__name__)

DUPLICATE_WINDOW = timedelta(minutes=2)

# Daraja result codes parents are likely to hit.
RESULT_MESSAGES = {
    1: "Insufficient M-Pesa balance.",
    1001: "Another M-Pesa transaction is already in progress on this number.",
    1019: "The transaction expired. Please try again.",
    1025: "The prompt could not be delivered to the phone. Please try again.",
    1032: "You cancelled the request on your phone.",
    1037: "The prompt timed out because it was not answered on the phone.",
    2001: "Wrong M-Pesa PIN was entered.",
}


class FeeError(Exception):
    """A problem the parent can understand and act on."""

    def __init__(self, message, status_code=400, field=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.field = field


def describe_result(result_code, result_desc=""):
    try:
        code = int(result_code)
    except (TypeError, ValueError):
        return result_desc or ""
    return (
        RESULT_MESSAGES.get(code)
        or result_desc
        or f"M-Pesa could not complete the payment (code {code})."
    )


def student_display_name(student):
    parts = [student.user.first_name, student.surname or "", student.user.last_name]
    return " ".join(p.strip() for p in parts if p and p.strip()) or student.admission_number


def money(value):
    return f"KES {Decimal(value):,.2f}"


def parse_whole_shillings(value, field="amount"):
    """Validates and returns a positive integer KES amount (no cents)."""
    if value is None or isinstance(value, bool):
        raise FeeError("Enter a valid payment amount.", 400, field)
    try:
        amount = Decimal(str(value).strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        raise FeeError("Enter a valid payment amount.", 400, field)
    if amount <= Decimal("0.00"):
        raise FeeError("Payment amount must be greater than zero.", 400, field)
    if amount != amount.to_integral_value():
        raise FeeError("M-Pesa accepts whole shillings only (no cents).", 400, field)
    return int(amount)


def validate_mpesa_phone(phone, field="phone_number"):
    """Normalizes and validates a Kenyan M-Pesa phone number (254XXXXXXXXX)."""
    normalized = normalize_phone_number(phone)
    if not normalized or not normalized.startswith("254") or len(normalized) != 12:
        raise FeeError(
            "Enter a valid Kenyan M-Pesa number (e.g. 0712345678 or 254712345678).",
            400,
            field,
        )
    return normalized


def _parse_int_or_none(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Free up an account whose earlier prompt was cancelled or timed out
# ---------------------------------------------------------------------------
def _resolve_recent_pending(fee_account):
    """
    Before blocking a new prompt, ask Daraja what happened to the recent PENDING ones.
    If the parent cancelled on the phone (or it timed out), that result frees the account
    straight away instead of making them wait out the full window.
    """
    now = timezone.now()
    pending = FeePayment.objects.filter(
        fee_account=fee_account,
        status="PENDING",
        paid_at__gte=now - DUPLICATE_WINDOW,
        paid_at__lte=now - timedelta(seconds=20),  # give the customer a moment first
    ).exclude(checkout_request_id="")

    for payment in pending:
        try:
            result = query_stk_status(payment.checkout_request_id)
        except DarajaError:
            continue
        code = result.get("ResultCode")
        if result.get("in_progress") or code is None:
            continue
        desc = result.get("ResultDesc") or ""
        try:
            log = MpesaCallbackLog.objects.create(
                source="status_query",
                checkout_request_id=payment.checkout_request_id,
                result_code=_parse_int_or_none(code),
                result_desc=str(desc)[:255],
                payload=result,
                outcome="received",
            )
        except Exception:  # noqa: BLE001
            log = None
        outcome, _ = process_stk_result(payment.checkout_request_id, code, desc, {})
        if log:
            log.outcome = outcome
            log.save(update_fields=["outcome"])


# ---------------------------------------------------------------------------
# Start a payment (used by the web portal and the WhatsApp bot)
# ---------------------------------------------------------------------------
def start_stk_payment(*, child, fee_account, amount, phone):
    """
    Validates, creates a PENDING FeePayment and fires the Daraja STK push.
    Returns the FeePayment. Raises FeeError with a parent-friendly message.
    """
    whole_amount = parse_whole_shillings(amount, field="amount")
    amount_decimal = Decimal(whole_amount).quantize(Decimal("0.01"))
    phone = validate_mpesa_phone(phone, field="phone_number")

    _resolve_recent_pending(fee_account)

    # Short transaction: lock the account, run the guards, create the PENDING row.
    with transaction.atomic():
        account = (
            StudentFeeAccount.objects.select_for_update(of=("self",))
            .select_related("fee_structure", "student")
            .get(pk=fee_account.pk)
        )
        if account.student_id != child.pk:
            raise FeeError("That fee account does not belong to this student.", 400)

        balance = Decimal(str(account.balance or "0.00"))
        if balance <= Decimal("0.00"):
            raise FeeError("This term is fully paid. There is no balance to pay.", 400)

        # STK only takes whole shillings, so allow rounding the balance up to the next shilling.
        largest_allowed = balance.quantize(Decimal("1"), rounding=ROUND_CEILING)
        if amount_decimal > largest_allowed:
            raise FeeError(
                f"Amount exceeds the outstanding balance of {money(balance)}.", 400, "amount"
            )

        newest_pending = (
            FeePayment.objects.filter(
                fee_account=account,
                status="PENDING",
                paid_at__gte=timezone.now() - DUPLICATE_WINDOW,
            )
            .order_by("-paid_at")
            .first()
        )
        if newest_pending:
            elapsed = timezone.now() - newest_pending.paid_at
            wait = max(int((DUPLICATE_WINDOW - elapsed).total_seconds()), 1)
            raise FeeError(
                "An M-Pesa prompt is already waiting for this account. Enter your PIN (or cancel "
                f"it) on your phone, or try again in {wait} seconds.",
                409,
            )

        payment = FeePayment.objects.create(
            fee_account=account,
            amount=amount_decimal,
            method="MPESA",
            reference_code=f"PENDING-{uuid.uuid4().hex[:12].upper()}",
            payer_phone=phone,
            status="PENDING",
        )

    # The network call happens outside the database transaction.
    try:
        stk = initiate_stk_push(
            phone_number=phone,
            amount=whole_amount,
            account_reference=child.admission_number,
            description=f"{account.fee_structure.term} Fees",
        )
    except DarajaError as exc:
        payment.status = "FAILED"
        payment.save(update_fields=["status"])
        raise FeeError(str(exc), 502)

    checkout_id = str(stk.get("CheckoutRequestID") or "").strip()
    if not checkout_id:
        payment.status = "FAILED"
        payment.save(update_fields=["status"])
        raise FeeError("M-Pesa did not return a valid transaction reference. Please try again.", 502)

    payment.checkout_request_id = checkout_id
    payment.save(update_fields=["checkout_request_id"])
    return payment


# ---------------------------------------------------------------------------
# Finish a payment (callback and status-check both land here)
# ---------------------------------------------------------------------------
def process_stk_result(checkout_id, result_code, result_desc="", meta=None):
    """
    Applies an STK result to the matching payment. Safe to call many times.

    Returns (outcome, payment) where outcome is one of:
      completed | failed | duplicate | receipt_backfilled | unknown_checkout
    """
    checkout_id = str(checkout_id or "").strip()
    if not checkout_id:
        return "unknown_checkout", None

    meta = meta or {}
    receipt = str(meta.get("MpesaReceiptNumber") or "").strip().upper()
    parsed_code = _parse_int_or_none(result_code)
    code = parsed_code if parsed_code is not None else -1

    completed_payment = None

    with transaction.atomic():
        payment = (
            FeePayment.objects.select_for_update()
            .filter(checkout_request_id=checkout_id)
            .first()
        )
        if not payment:
            return "unknown_checkout", None

        # Idempotency: a retry from Safaricom must never double-count a payment.
        if payment.status != "PENDING":
            can_backfill = (
                code == 0
                and receipt
                and payment.status == "COMPLETED"
                and payment.reference_code.startswith("PENDING-")
                and not FeePayment.objects.filter(reference_code=receipt).exists()
            )
            if can_backfill:
                payment.reference_code = receipt
                payment.save(update_fields=["reference_code"])
                return "receipt_backfilled", payment
            return "duplicate", payment

        if code == 0:
            if meta.get("Amount") is not None and not isinstance(meta.get("Amount"), bool):
                try:
                    paid_amount = Decimal(str(meta["Amount"])).quantize(Decimal("0.01"))
                    if paid_amount > Decimal("0.00") and paid_amount != payment.amount:
                        logger.warning(
                            "Amount mismatch for %s: expected %s, M-Pesa took %s",
                            checkout_id,
                            payment.amount,
                            paid_amount,
                        )
                        payment.amount = paid_amount
                except (InvalidOperation, TypeError, ValueError):
                    logger.warning("Ignoring invalid callback Amount %r for %s", meta.get("Amount"), checkout_id)
            if receipt and not FeePayment.objects.filter(reference_code=receipt).exists():
                payment.reference_code = receipt
            payment.status = "COMPLETED"
            payment.save()
            completed_payment = payment
            outcome = "completed"
        else:
            payment.status = "FAILED"
            payment.save(update_fields=["status"])
            logger.info("STK failed for %s: %s %s", checkout_id, code, result_desc)
            outcome = "failed"

    if completed_payment is not None:
        notify_payment_completed(completed_payment)
    return outcome, payment


# ---------------------------------------------------------------------------
# WhatsApp confirmation
# ---------------------------------------------------------------------------
def notify_payment_completed(payment):
    """
    Sends the receipt code and remaining balance to the parents linked to the student.
    Never raises: a messaging problem must not undo a payment.

    Note: WhatsApp only allows free-form messages within 24 hours of the parent's last
    message. Outside that window an approved message template is required.
    """
    try:
        from .whatsapp import send_whatsapp_text

        account = StudentFeeAccount.objects.select_related(
            "student__user", "fee_structure"
        ).get(pk=payment.fee_account_id)
        student = account.student

        numbers = {
            p.phone_number
            for p in ParentProfile.objects.filter(children=student).exclude(phone_number="")
        }
        if not numbers and payment.payer_phone:
            numbers.add(payment.payer_phone)
        if not numbers:
            return

        balance = Decimal(str(account.balance or "0.00"))
        remaining = (
            "Fully paid. Thank you!"
            if balance <= Decimal("0.00")
            else f"Remaining balance: {money(balance)}"
        )
        text = (
            "Payment received\n"
            f"{money(payment.amount)} for {student_display_name(student)} "
            f"({student.admission_number}), {account.fee_structure.term}.\n"
            f"Receipt: {payment.reference_code}\n"
            f"{remaining}"
        )
        for number in numbers:
            send_whatsapp_text(number, text)
    except Exception:  # noqa: BLE001
        logger.exception("Could not send WhatsApp confirmation for payment %s", payment.pk)