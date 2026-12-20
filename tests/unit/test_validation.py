from datetime import date

import pytest

from expense_manager import validation
from expense_manager.errors import ValidationError
from expense_manager.models import Category


@pytest.mark.parametrize(
    ("text", "expected"),
    [("12", "12.00"), (" 12.5 ", "12.50"), ("0.01", "0.01")],
)
def test_parse_amount_normalizes_to_two_places(text, expected):
    assert str(validation.parse_amount(text)) == expected


@pytest.mark.parametrize(
    "text",
    [
        "",
        "abc",
        "0",
        "0.00",
        "-5",
        "1.234",
        "1e3",
        "NaN",
        "Infinity",
        "1,000",
        "9" * 11,
    ],
)
def test_parse_amount_rejects_invalid_values(text):
    with pytest.raises(ValidationError):
        validation.parse_amount(text)


def test_parse_category_ignores_case_and_spaces():
    assert validation.parse_category(" Food ") is Category.FOOD


def test_parse_category_error_lists_choices():
    with pytest.raises(ValidationError, match="transport"):
        validation.parse_category("spaceship")


def test_parse_description_enforces_limits():
    limit = validation.MAX_DESCRIPTION_LENGTH
    assert validation.parse_description(" " + "x" * limit + " ") == "x" * limit
    with pytest.raises(ValidationError):
        validation.parse_description("x" * (limit + 1))
    with pytest.raises(ValidationError):
        validation.parse_description("two\nlines")


@pytest.mark.parametrize("text", ["2025-02-29", "31-01-2025", "20250131", "today", ""])
def test_parse_date_rejects_invalid_dates(text):
    with pytest.raises(ValidationError):
        validation.parse_date(text)


@pytest.mark.parametrize(
    ("text", "last_day"), [("2024-02", 29), ("2025-02", 28), ("2025-12", 31)]
)
def test_parse_month_returns_boundaries(text, last_day):
    first, last = validation.parse_month(text)
    assert first.day == 1
    assert last == date(first.year, first.month, last_day)


@pytest.mark.parametrize("text", ["0", "-1", "1.5", "x", "9223372036854775808"])
def test_parse_expense_id_rejects_invalid_ids(text):
    with pytest.raises(ValidationError):
        validation.parse_expense_id(text)
