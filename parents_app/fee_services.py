import logging
import uuid
from datetime import timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone

from admin_app.models import (
    FeePayment,
    ParentProfile,
    StudentFeeAccount,
    normalize_phone_number,
)

from .daraja import (
    DarajaError,
    initiate_stk_push as _daraja_initiate_stk_push,
    query_stk_status,
)

logger = logging.getLogger(__name__)

STALE_PENDING_MINUTES = 2


class FeeError(Exception):
    """Domain error for fee validation and M-Pesa STK Push operations."""

    def __init__(self, message: str, field: str | None = None, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.field = field
        self.status_code = status_code


def _to_decimal(value, default: Decimal = Decimal("0.00")) -> Decimal:
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, Decimal):
        return value
    try:
        cleaned = str(value).replace("KES", "").replace(",", "").strip()
        if not cleaned:
            return default
        return Decimal(cleaned)
    except (InvalidOperation, TypeError, ValueError):
        return default


def _student_display_name(student) -> str:
    if not student:
        return "Student"
    user = getattr(student, "user", None)
    full_name = (
        user.get_full_name().strip()
        if user and hasattr(user, "get_full_name")
        else ""
    )
    if full_name:
        return full_name
    parts = [
        getattr(user, "first_name", "") or "",
        getattr(student, "surname", "") or "",
        getattr(user, "last_name", "") or "",
    ]
    joined = " ".join(p.strip() for p in parts if p and p.strip())
    return joined or getattr(student, "admission_number", None) or str(student)


def _expire_stale_pending_payments(fee_account: StudentFeeAccount) -> None:
    if not hasattr(FeePayment, "created_at"):
        return
    cutoff = timezone.now() - timedelta(minutes=STALE_PENDING_MINUTES)
    FeePayment.objects.filter(
        fee_account=fee_account,
        status="PENDING",
        method="MPESA",
        created_at__lt=cutoff,
    ).update(status="FAILED")


def _has_active_recent_pending(fee_account: StudentFeeAccount) -> bool:
    qs = FeePayment.objects.filter(
        fee_account=fee_account,
        status="PENDING",
        method="MPESA",
    )
    if hasattr(FeePayment, "created_at"):
        cutoff = timezone.now() - timedelta(minutes=STALE_PENDING_MINUTES)
        qs = qs.filter(created_at__gte=cutoff)
    return qs.exists()


def parse_whole_shillings(raw_amount) -> Decimal:
    amount = _to_decimal(raw_amount, default=Decimal("-1"))
    if amount <= Decimal("0"):
        raise FeeError("Enter a valid payment amount greater than KES 0.", field="amount")
    if amount != amount.to_integral_value():
        raise FeeError("Enter a whole number amount in KES (no cents).", field="amount")
    return amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def validate_mpesa_phone(raw_phone: str | None) -> str:
    normalized = normalize_phone_number(raw_phone)
    if not normalized or len(normalized) != 12 or not normalized.startswith("254"):
        raise FeeError(
            "Enter a valid M-Pesa phone number (e.g. 0712345678 or 254712345678).",
            field="phone_number",
        )
    return normalized


def initiate_stk_push(
    *, phone: str, amount: Decimal, account_reference: str, transaction_desc: str
) -> dict:
    try:
        return _daraja_initiate_stk_push(
            phone_number=phone,
            amount=int(amount),
            account_reference=account_reference,
            description=transaction_desc,
        )
    except DarajaError as exc:
        raise FeeError(str(exc), status_code=502) from exc


def start_stk_payment(
    *, child, fee_account: StudentFeeAccount, amount, phone: str | None
) -> FeePayment:
    clean_amount = parse_whole_shillings(amount)
    clean_phone = validate_mpesa_phone(phone)

    current_balance = _to_decimal(fee_account.balance)
    if current_balance <= Decimal("0.00"):
        raise FeeError("This fee account already has a zero balance.", field="amount")
    if clean_amount > current_balance:
        raise FeeError(
            f"Amount exceeds outstanding balance of KES {current_balance:,.2f}.",
            field="amount",
        )

    _expire_stale_pending_payments(fee_account)

    if _has_active_recent_pending(fee_account):
        raise FeeError(
            "A pending M-Pesa prompt is already in progress for this fee account.",
            status_code=409,
        )

    temp_ref = f"STK-{uuid.uuid4().hex[:10].upper()}"
    payment = FeePayment.objects.create(
        fee_account=fee_account,
        amount=clean_amount,
        method="MPESA",
        reference_code=temp_ref,
        payer_phone=clean_phone,
        status="PENDING",
    )

    try:
        stk_response = initiate_stk_push(
            phone=clean_phone,
            amount=clean_amount,
            account_reference=child.admission_number or str(child.id),
            transaction_desc=(
                fee_account.fee_structure.term
                if fee_account.fee_structure
                else "School Fees"
            ),
        )
    except FeeError:
        payment.status = "FAILED"
        payment.save(update_fields=["status"])
        raise

    checkout_request_id = str(stk_response.get("CheckoutRequestID") or "").strip()
    if checkout_request_id:
        payment.checkout_request_id = checkout_request_id
        payment.save(update_fields=["checkout_request_id"])

    return payment


def notify_payment_completed(payment: FeePayment) -> None:
    if not payment or payment.status != "COMPLETED":
        return

    fee_account = payment.fee_account
    student = getattr(fee_account, "student", None)
    term_label = (
        fee_account.fee_structure.term
        if getattr(fee_account, "fee_structure", None)
        else "Term Fees"
    )
    balance = _to_decimal(getattr(fee_account, "balance", Decimal("0.00")))
    student_name = _student_display_name(student)

    message = (
        f"Payment Confirmed ({payment.reference_code})\n"
        f"Learner: {student_name}\n"
        f"Term: {term_label}\n"
        f"Amount Paid: KES {_to_decimal(payment.amount):,.2f}\n"
        f"Remaining Balance: KES {balance:,.2f}"
    )

    recipients: set[str] = set()
    if student is not None:
        for parent in ParentProfile.objects.filter(children=student):
            norm = normalize_phone_number(parent.phone_number)
            if norm:
                recipients.add(norm)

    payer_norm = normalize_phone_number(payment.payer_phone)
    if not recipients and payer_norm:
        recipients.add(payer_norm)

    if not recipients:
        return

    try:
        from .whatsapp import send_whatsapp_text
    except ImportError:
        logger.warning(
            "WhatsApp sender not available; skipping payment notification for %s",
            payment.reference_code,
        )
        return

    for phone_num in recipients:
        try:
            send_whatsapp_text(phone_num, message)
        except Exception:  # noqa: BLE001
            logger.exception("Failed to send WhatsApp fee confirmation to %s", phone_num)


def _notify_by_id(payment_id: int) -> None:
    payment = (
        FeePayment.objects.select_related(
            "fee_account__student__user", "fee_account__fee_structure"
        )
        .filter(pk=payment_id)
        .first()
    )
    if payment:
        notify_payment_completed(payment)


def describe_result(result_code, result_desc: str | None = None) -> str:
    """Returns a friendly status message for Daraja STK Push result codes."""
    code_str = str(result_code).strip() if result_code is not None else ""
    if code_str == "0":
        return "Payment completed successfully."
    if result_desc and result_desc.strip():
        return result_desc.strip()

    known_messages = {
        "1": "Insufficient M-Pesa balance to complete the payment.",
        "1032": "Payment prompt was cancelled by the user.",
        "1037": "M-Pesa prompt timed out. Please try again.",
        "2001": "Invalid M-Pesa PIN entered.",
        "9999": "Payment could not be completed due to a temporary M-Pesa error.",
    }
    return known_messages.get(
        code_str, f"Payment did not complete (code {code_str or 'unknown'})."
    )


@transaction.atomic
def process_stk_result(payment: FeePayment, result_payload: dict) -> FeePayment:
    """
    Applies a Daraja callback dict or stkpushquery result dict to a FeePayment
    and notifies parents if completed.
    """
    if not payment:
        return payment

    locked = (
        FeePayment.objects.select_for_update()
        .select_related("fee_account__student__user", "fee_account__fee_structure")
        .filter(pk=payment.pk)
        .first()
    )
    if not locked:
        return payment

    if locked.status == "COMPLETED":
        return locked

    stk = (
        result_payload.get("Body", {}).get("stkCallback")
        if isinstance(result_payload, dict) and isinstance(result_payload.get("Body"), dict)
        else result_payload
    ) or {}

    if stk.get("in_progress"):
        return locked

    raw_code = stk.get("ResultCode")
    if raw_code is None:
        return locked

    result_code = int(str(raw_code).strip())
    metadata_items = (stk.get("CallbackMetadata") or {}).get("Item", [])
    meta_map = {
        item.get("Name"): item.get("Value")
        for item in metadata_items
        if isinstance(item, dict) and item.get("Name")
    }

    if result_code == 0:
        receipt = str(meta_map.get("MpesaReceiptNumber") or "").strip()
        phone_val = meta_map.get("PhoneNumber")
        amount_val = meta_map.get("Amount")

        if (
            receipt
            and not FeePayment.objects.filter(reference_code=receipt)
            .exclude(pk=locked.pk)
            .exists()
        ):
            locked.reference_code = receipt
        if phone_val:
            locked.payer_phone = normalize_phone_number(str(phone_val))
        if amount_val is not None:
            parsed_amt = _to_decimal(amount_val, default=Decimal("-1"))
            if parsed_amt > Decimal("0"):
                locked.amount = parsed_amt

        locked.status = "COMPLETED"
        locked.paid_at = timezone.now()
        locked.save()

        transaction.on_commit(lambda p_id=locked.pk: _notify_by_id(p_id))
    else:
        locked.status = "FAILED"
        locked.save(update_fields=["status"])

    return locked


@transaction.atomic
def process_stk_callback(callback_payload: dict) -> FeePayment | None:
    stk_callback = (callback_payload or {}).get("Body", {}).get("stkCallback", {})
    checkout_request_id = str(stk_callback.get("CheckoutRequestID") or "").strip()
    if not checkout_request_id:
        return None

    payment = (
        FeePayment.objects.select_related(
            "fee_account__student__user", "fee_account__fee_structure"
        )
        .filter(checkout_request_id=checkout_request_id)
        .first()
    )
    if not payment:
        logger.warning(
            "Daraja callback for unknown CheckoutRequestID: %s", checkout_request_id
        )
        return None

    return process_stk_result(payment, callback_payload)


def check_and_sync_payment_status(payment: FeePayment) -> FeePayment:
    """Queries Daraja for a pending STK payment and updates it if a result is available."""
    if not payment or payment.status != "PENDING" or not payment.checkout_request_id:
        return payment
    try:
        query_payload = query_stk_status(payment.checkout_request_id)
    except DarajaError as exc:
        logger.warning(
            "Daraja status query failed for %s: %s", payment.checkout_request_id, exc
        )
        return payment
    return process_stk_result(payment, query_payload)