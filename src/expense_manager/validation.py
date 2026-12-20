"""Convert raw text into domain values, or raise ValidationError."""

import calendar
import re
from datetime import date, datetime
from decimal import Decimal

from expense_manager.errors import ValidationError
from expense_manager.models import Category

MAX_DESCRIPTION_LENGTH = 200
MAX_ID = 2**63 - 1  # Largest integer SQLite can store.

_AMOUNT_PATTERN = re.compile(r"[0-9]{1,10}(\.[0-9]{1,2})?")


def parse_amount(text: str) -> Decimal:
    cleaned = text.strip()
    if not _AMOUNT_PATTERN.fullmatch(cleaned):
        raise ValidationError(
            f"Invalid amount {text!r}: use a positive number with up to 10 digits "
            "and 2 decimal places, such as 12.50."
        )
    amount = Decimal(cleaned)
    if amount == 0:
        raise ValidationError("Amount must be greater than zero.")
    return amount.quantize(Decimal("0.01"))


def parse_category(text: str) -> Category:
    try:
        return Category(text.strip().lower())
    except ValueError:
        choices = ", ".join(Category)
        raise ValidationError(
            f"Unknown category {text!r}. Choose from: {choices}."
        ) from None


def parse_description(text: str) -> str:
    cleaned = text.strip()
    if len(cleaned) > MAX_DESCRIPTION_LENGTH:
        raise ValidationError(
            f"Description is too long (maximum {MAX_DESCRIPTION_LENGTH} characters)."
        )
    if not cleaned.isprintable():
        raise ValidationError("Description must be a single line of printable text.")
    return cleaned


def parse_date(text: str) -> date:
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError(
            f"Invalid date {text!r}: use YYYY-MM-DD, such as 2026-01-31."
        ) from None


def parse_month(text: str) -> tuple[date, date]:
    """Return the first and last day of a YYYY-MM month."""
    try:
        first = datetime.strptime(text.strip(), "%Y-%m").date()
    except ValueError:
        raise ValidationError(
            f"Invalid month {text!r}: use YYYY-MM, such as 2026-01."
        ) from None
    last_day = calendar.monthrange(first.year, first.month)[1]
    return first, first.replace(day=last_day)


def parse_expense_id(text: str) -> int:
    cleaned = text.strip()
    if not re.fullmatch(r"[0-9]{1,19}", cleaned) or not 1 <= int(cleaned) <= MAX_ID:
        raise ValidationError(f"Invalid ID {text!r}: use a positive whole number.")
    return int(cleaned)
