import re
from decimal import Decimal

from admin_app.models import StudentFeeAccount
from parents_app.permissions import get_linked_children, resolve_child_for_parent

from .fee_services import (
    FeeError,
    parse_whole_shillings,
    start_stk_payment,
    validate_mpesa_phone,
)

PAY_RE = re.compile(r"^\s*pay\s+([0-9][0-9,\.]*)(?:\s+(.+))?\s*$", re.IGNORECASE)
PHONE_TOKEN_RE = re.compile(r"(?:\+?254|0)?[17]\d{8}")


def _format_decimal(val) -> str:
    try:
        return f"{Decimal(str(val)):,.2f}"
    except Exception:
        return "0.00"


def _match_child(children, text: str):
    lower = (text or "").strip().lower()
    if not lower:
        return None
    for child in children:
        adm = (child.admission_number or "").strip().lower()
        full_name = (child.user.get_full_name() or "").strip().lower()
        first_name = (child.user.first_name or "").strip().lower()
        if adm and re.search(rf"\b{re.escape(adm)}\b", lower):
            return child
        if full_name and full_name in lower:
            return child
        if first_name and len(first_name) >= 2 and re.search(rf"\b{re.escape(first_name)}\b", lower):
            return child
    return None


def _format_fees_summary(child) -> str:
    child_name = child.user.get_full_name().strip() or child.admission_number
    accounts = list(
        StudentFeeAccount.objects.filter(student=child)
        .select_related("fee_structure")
        .prefetch_related("payments")
        .order_by("-fee_structure__created_at", "-id")
    )
    if not accounts:
        return (
            f"*{child_name}* ({child.admission_number})\n"
            "No fee accounts found for this learner yet."
        )

    total_balance = sum((Decimal(str(a.balance or 0)) for a in accounts), Decimal("0.00"))
    lines = [
        f"*School Fees — {child_name}* ({child.admission_number})",
        "",
    ]
    for acct in accounts[:6]:
        term = acct.fee_structure.term if acct.fee_structure else "Term Fees"
        lines.append(
            f"• *{term}*: Balance KES *{_format_decimal(acct.balance)}* "
            f"(Paid KES {_format_decimal(acct.total_paid)} / Billed KES {_format_decimal(acct.total_payable)})"
        )

    lines.extend([
        "",
        f"*Total Outstanding Balance:* KES *{_format_decimal(total_balance)}*",
        "To pay via M-Pesa STK Push, reply: *pay <amount> [phone]* (e.g. *pay 2000* or *pay 2000 0722123456*)",
    ])
    return "\n".join(lines)


def handle_fee_message(sender_phone: str, message_text: str):
    """
    Handles fee balance inquiries and M-Pesa STK payment triggers on WhatsApp.
    Returns None if the message isn't fee-related so build_whatsapp_reply can handle it.
    """
    from .whatsapp import find_parent_by_phone

    text = (message_text or "").strip()
    lower = text.lower()
    pay_match = PAY_RE.match(text)

    is_fee_query = any(
        re.search(rf"\b{word}\b", lower)
        for word in ("fee", "fees", "balance", "bal", "pay", "mpesa", "m-pesa")
    )
    if not is_fee_query and not pay_match:
        return None

    parent = find_parent_by_phone(sender_phone)
    if not parent:
        return (
            "Your WhatsApp number is not linked to a SmartAcademic parent account yet. "
            "Please sign in to the Parent Portal, open *Edit Name & WhatsApp*, and save your number."
        )

    children = list(get_linked_children(parent.user))
    if not children:
        return (
            f"Hello {parent.user.get_full_name().strip() or parent.user.username}, "
            "no learners are linked to your parent account yet. Please contact school administration."
        )

    matched = _match_child(children, text)
    target_child = resolve_child_for_parent(
        parent.user,
        student_id=matched.id if matched else children[0].id,
    )

    if not pay_match:
        return _format_fees_summary(target_child)

    raw_amount = pay_match.group(1)
    try:
        clean_amount = parse_whole_shillings(raw_amount)
    except FeeError as exc:
        return f"⚠️ {exc.message}"

    extra_arg = (pay_match.group(2) or "").strip()
    phone_match = PHONE_TOKEN_RE.search(extra_arg)
    raw_phone = phone_match.group(0) if phone_match else (parent.phone_number or sender_phone)

    try:
        clean_phone = validate_mpesa_phone(raw_phone)
    except FeeError as exc:
        return f"⚠️ {exc.message}"

    fee_account = (
        StudentFeeAccount.objects.select_related("fee_structure", "student")
        .filter(student=target_child)
        .order_by("-fee_structure__created_at", "-id")
        .first()
    )
    if not fee_account:
        child_name = target_child.user.get_full_name().strip() or target_child.admission_number
        return f"No fee account found for {child_name} ({target_child.admission_number})."

    try:
        payment = start_stk_payment(
            child=target_child,
            fee_account=fee_account,
            amount=clean_amount,
            phone=clean_phone,
        )
    except FeeError as exc:
        return f"⚠️ Could not start M-Pesa payment: {exc.message}"

    child_name = target_child.user.get_full_name().strip() or target_child.admission_number
    return (
        f"📲 *M-Pesa STK Push Sent*\n"
        f"Learner: *{child_name}* ({target_child.admission_number})\n"
        f"Amount: *KES {_format_decimal(payment.amount)}*\n"
        f"Phone: *{payment.payer_phone}*\n"
        f"Enter your M-Pesa PIN on your phone to complete the payment."
    )