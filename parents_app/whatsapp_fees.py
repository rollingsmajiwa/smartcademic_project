import math
import re
from decimal import Decimal

from django.core.cache import cache

from admin_app.models import FeePayment, StudentFeeAccount
from parents_app.permissions import get_linked_children, resolve_child_for_parent

from .fee_services import (
    FeeError,
    parse_whole_shillings,
    start_stk_payment,
    validate_mpesa_phone,
)

PAY_RE = re.compile(r"^\s*pay\s+([0-9][0-9,\.]*)(?:\s+(.+))?\s*$", re.IGNORECASE)
DIGIT_RE = re.compile(r"^\s*([0-9])\s*$")
AMOUNT_RE = re.compile(r"^\s*([0-9][0-9,\.]*)\s*$")
PHONE_TOKEN_RE = re.compile(r"(?:\+?254|0)?[17]\d{8}")
GREETING_RE = re.compile(r"^\s*(hi|hello|hey|menu|start|help|sasa)\b", re.IGNORECASE)

SESSION_TTL = 300  # 5 minutes


def _skey(phone: str) -> str:
    return f"wa_nav:{str(phone).strip()}"


def _get_state(phone: str) -> dict:
    data = cache.get(_skey(phone))
    return data if isinstance(data, dict) else {"screen": "MAIN"}


def _set_state(phone: str, state: dict) -> None:
    cache.set(_skey(phone), state, timeout=SESSION_TTL)


def _format_decimal(val) -> str:
    try:
        return f"{Decimal(str(val)):,.2f}"
    except Exception:
        return "0.00"


def _child_name(child) -> str:
    return (child.user.get_full_name() or "").strip() or child.admission_number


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


def _latest_account(child):
    return (
        StudentFeeAccount.objects.filter(student=child)
        .select_related("fee_structure", "student")
        .prefetch_related("payments")
        .order_by("-fee_structure__created_at", "-id")
        .first()
    )


def _render_main_menu(phone: str, parent, children: list, active_child) -> str:
    parent_name = (parent.user.first_name or parent.user.get_full_name() or "Parent").strip()
    _set_state(phone, {"screen": "MAIN", "child_id": active_child.id})

    switch_line = "\n*6.* Switch Learner" if len(children) > 1 else ""
    return (
        f"Hello {parent_name}! Learner: *{_child_name(active_child)}* ({active_child.admission_number})\n\n"
        "Reply with a number:\n"
        "*1.* Check Fee Balance\n"
        "*2.* Pay School Fees (M-Pesa)\n"
        "*3.* Latest Report Card\n"
        "*4.* Exam Marks\n"
        "*5.* Assignments & Feedback"
        f"{switch_line}"
    )


def _render_child_picker(phone: str, children: list) -> str:
    _set_state(phone, {"screen": "PICK_CHILD", "child_ids": [c.id for c in children]})
    lines = ["Select a learner by replying with a number:\n"]
    for idx, child in enumerate(children[:9], start=1):
        lines.append(f"*{idx}.* {_child_name(child)} ({child.admission_number})")
    lines.append("\n*0.* Main Menu")
    return "\n".join(lines)


def _format_fees_summary(phone: str, child) -> str:
    child_name = _child_name(child)
    accounts = list(
        StudentFeeAccount.objects.filter(student=child)
        .select_related("fee_structure")
        .prefetch_related("payments")
        .order_by("-fee_structure__created_at", "-id")
    )
    if not accounts:
        _set_state(phone, {"screen": "MAIN", "child_id": child.id})
        return (
            f"*{child_name}* ({child.admission_number})\n"
            "No fee accounts found for this learner yet.\n\n"
            "*0.* Main Menu"
        )

    total_balance = sum((Decimal(str(a.balance or 0)) for a in accounts), Decimal("0.00"))
    latest = accounts[0]
    lines = [
        f"*School Fees — {child_name}* ({child.admission_number})",
        "",
    ]
    for acct in accounts[:6]:
        term = acct.fee_structure.term if acct.fee_structure else "Term Fees"
        lines.append(
            f"• *{term}*: Balance KES *{_format_decimal(acct.balance)}*\n"
            f"  (Paid KES {_format_decimal(acct.total_paid)} / Billed KES {_format_decimal(acct.total_payable)})"
        )

    lines.extend(["", f"*Total Outstanding Balance:* KES *{_format_decimal(total_balance)}*"])

    if total_balance > Decimal("0.00"):
        whole_bal = int(math.ceil(float(total_balance)))
        _set_state(
            phone,
            {
                "screen": "FEES",
                "child_id": child.id,
                "account_id": latest.id,
                "full_amount": whole_bal,
            },
        )
        lines.extend([
            "",
            "Reply with a number:",
            f"*1.* Pay Full Balance (KES {whole_bal})",
            "*2.* Pay Another Amount",
            "*0.* Main Menu",
        ])
    else:
        _set_state(phone, {"screen": "MAIN", "child_id": child.id})
        lines.extend(["", "*0.* Main Menu"])

    return "\n".join(lines)


def _ask_amount(phone: str, child, acct) -> str:
    _set_state(
        phone,
        {"screen": "ENTER_AMOUNT", "child_id": child.id, "account_id": acct.id},
    )
    return (
        f"*Pay School Fees — {_child_name(child)}*\n"
        f"Outstanding Balance: *KES {_format_decimal(acct.balance)}*\n\n"
        "Reply with the amount in KES (e.g. *1000*):\n"
        "*0.* Cancel to Main Menu"
    )


def _trigger_stk(phone: str, child, acct, raw_amount, raw_phone) -> str:
    try:
        clean_amount = parse_whole_shillings(raw_amount)
        clean_phone = validate_mpesa_phone(raw_phone)
        payment = start_stk_payment(
            child=child,
            fee_account=acct,
            amount=clean_amount,
            phone=clean_phone,
        )
    except FeeError as exc:
        _set_state(phone, {"screen": "ENTER_AMOUNT", "child_id": child.id, "account_id": acct.id})
        return (
            f"⚠️ {exc.message}\n\n"
            "Reply with a valid amount in KES, or *0* for Main Menu."
        )

    _set_state(phone, {"screen": "PENDING_PMT", "child_id": child.id, "payment_id": payment.id})
    return (
        f"📲 *M-Pesa STK Push Sent*\n"
        f"Learner: *{_child_name(child)}* ({child.admission_number})\n"
        f"Amount: *KES {_format_decimal(payment.amount)}*\n"
        f"Phone: *{payment.payer_phone}*\n\n"
        "Enter your M-Pesa PIN on your phone, then reply:\n"
        "*1.* Check Payment Status\n"
        "*0.* Main Menu"
    )


def _check_payment_status(phone: str, parent, child, payment_id) -> str:
    payment = (
        FeePayment.objects.select_related("fee_account__student")
        .filter(pk=payment_id, fee_account__student__in=parent.children.all())
        .first()
    )
    if not payment:
        _set_state(phone, {"screen": "MAIN", "child_id": child.id})
        return "Payment record not found.\n\n*0.* Main Menu"

    acct = payment.fee_account
    if payment.status == "COMPLETED":
        _set_state(phone, {"screen": "MAIN", "child_id": child.id})
        return (
            "✅ *Payment Received*\n"
            f"Receipt: *{payment.reference_code}*\n"
            f"Amount: *KES {_format_decimal(payment.amount)}*\n"
            f"New Balance: *KES {_format_decimal(acct.balance)}*\n\n"
            "*0.* Main Menu"
        )

    if payment.status == "FAILED":
        whole_bal = int(math.ceil(float(acct.balance or 0)))
        _set_state(
            phone,
            {"screen": "FEES", "child_id": child.id, "account_id": acct.id, "full_amount": whole_bal},
        )
        return (
            "❌ *Payment Not Completed*\n"
            "Reply *1* to try again or *0* for Main Menu."
        )

    _set_state(phone, {"screen": "PENDING_PMT", "child_id": child.id, "payment_id": payment.id})
    return (
        "⏳ *Waiting for M-Pesa Confirmation*\n"
        f"Amount: *KES {_format_decimal(payment.amount)}* ({payment.payer_phone})\n\n"
        "Reply:\n"
        "*1.* Check Status Again\n"
        "*0.* Main Menu"
    )


def handle_fee_message(sender_phone: str, message_text: str):
    """
    Handles numbered menu navigation (0-9), fee balance inquiries, step-by-step
    M-Pesa payments, and direct 'pay <amount> [phone]' commands.
    Returns a reply string, or None to pass academic queries (3/4/5) to build_whatsapp_reply.
    """
    from .whatsapp import find_parent_by_phone

    text = (message_text or "").strip()
    lower = text.lower()
    state = _get_state(sender_phone)
    screen = state.get("screen", "MAIN")

    is_greeting = bool(GREETING_RE.match(text)) or text == "0" or text == ""
    is_digit = bool(DIGIT_RE.match(text))
    is_amount = bool(AMOUNT_RE.match(text))
    pay_match = PAY_RE.match(text)
    is_fee_query = any(
        re.search(rf"\b{word}\b", lower)
        for word in ("fee", "fees", "balance", "bal", "pay", "mpesa", "m-pesa")
    )

    if not any([is_greeting, is_digit, is_amount, pay_match, is_fee_query]):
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
    default_id = matched.id if matched else (state.get("child_id") or children[0].id)
    target_child = resolve_child_for_parent(parent.user, student_id=default_id)

    # 0 or Hi/Menu -> Main Menu (or Child Picker on initial greeting if 2+ children)
    if is_greeting:
        if len(children) > 1 and not state.get("child_id") and text != "0":
            return _render_child_picker(sender_phone, children)
        return _render_main_menu(sender_phone, parent, children, target_child)

    # Screen: PICK_CHILD (1..9 picks child)
    if screen == "PICK_CHILD" and is_digit:
        idx = int(text) - 1
        child_ids = state.get("child_ids") or []
        if 0 <= idx < len(child_ids):
            picked = resolve_child_for_parent(parent.user, student_id=child_ids[idx])
            return _render_main_menu(sender_phone, parent, children, picked)

    # Screen: ENTER_AMOUNT (typing e.g. 1000 triggers STK push immediately)
    if screen == "ENTER_AMOUNT" and is_amount and not pay_match:
        acct = (
            StudentFeeAccount.objects.filter(pk=state.get("account_id"), student=target_child).first()
            or _latest_account(target_child)
        )
        if not acct:
            return f"No fee account found for {_child_name(target_child)}.\n\n*0.* Main Menu"
        return _trigger_stk(
            sender_phone,
            target_child,
            acct,
            text,
            parent.phone_number or sender_phone,
        )

    # Screen: FEES (1 = Pay Full Balance, 2 = Pay Another Amount)
    if screen == "FEES" and is_digit:
        acct = (
            StudentFeeAccount.objects.filter(pk=state.get("account_id"), student=target_child).first()
            or _latest_account(target_child)
        )
        if text == "1" and acct:
            amt = state.get("full_amount") or int(math.ceil(float(acct.balance or 0)))
            return _trigger_stk(
                sender_phone,
                target_child,
                acct,
                amt,
                parent.phone_number or sender_phone,
            )
        if text == "2" and acct:
            return _ask_amount(sender_phone, target_child, acct)

    # Screen: PENDING_PMT (1 = Check Payment Status)
    if screen == "PENDING_PMT" and text == "1":
        return _check_payment_status(sender_phone, parent, target_child, state.get("payment_id"))

    # Screen: MAIN (1 = Fees, 2 = Pay, 6 = Switch Child; 3/4/5 fall through to academics)
    if screen == "MAIN" and is_digit:
        if text == "1":
            return _format_fees_summary(sender_phone, target_child)
        if text == "2":
            acct = _latest_account(target_child)
            if not acct or Decimal(str(acct.balance or "0.00")) <= Decimal("0.00"):
                return _format_fees_summary(sender_phone, target_child)
            return _ask_amount(sender_phone, target_child, acct)
        if text == "6" and len(children) > 1:
            return _render_child_picker(sender_phone, children)
        if text in ("3", "4", "5"):
            return None

    # Direct typed shortcuts ('pay 2000', 'pay', 'fees')
    if pay_match:
        acct = _latest_account(target_child)
        if not acct:
            return f"No fee account found for {_child_name(target_child)} ({target_child.admission_number})."
        extra_arg = (pay_match.group(2) or "").strip()
        phone_match = PHONE_TOKEN_RE.search(extra_arg)
        raw_phone = phone_match.group(0) if phone_match else (parent.phone_number or sender_phone)
        return _trigger_stk(sender_phone, target_child, acct, pay_match.group(1), raw_phone)

    if lower.strip() == "pay":
        acct = _latest_account(target_child)
        if not acct or Decimal(str(acct.balance or "0.00")) <= Decimal("0.00"):
            return _format_fees_summary(sender_phone, target_child)
        return _ask_amount(sender_phone, target_child, acct)

    if is_fee_query:
        return _format_fees_summary(sender_phone, target_child)

    return None