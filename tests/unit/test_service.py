from datetime import date, timedelta
from decimal import Decimal

import pytest

from expense_manager.errors import ExpenseNotFoundError, ValidationError
from expense_manager.models import Category
from expense_manager.service import ExpenseService, total
from expense_manager.storage.memory import InMemoryExpenseRepository


@pytest.fixture
def service():
    return ExpenseService(InMemoryExpenseRepository())


def test_add_defaults_to_today(service):
    assert service.add("5", "food").spent_on == date.today()


def test_add_rejects_future_date_and_stores_nothing(service):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    with pytest.raises(ValidationError, match="future"):
        service.add("5", "food", spent_on=tomorrow)
    assert service.find() == []


def test_update_changes_only_given_fields(service):
    original = service.add("5", "food", "Lunch", "2025-01-10")
    updated = service.update(original.id, amount="7.25")

    assert updated.amount == Decimal("7.25")
    assert (updated.category, updated.description, updated.spent_on) == (
        Category.FOOD,
        "Lunch",
        date(2025, 1, 10),
    )
    assert service.get(original.id) == updated


def test_update_every_field(service):
    original = service.add("5", "food", "Lunch", "2025-01-10")
    updated = service.update(
        original.id,
        amount="6",
        category="health",
        description="",
        spent_on="2025-01-11",
    )
    assert (updated.amount, updated.category, updated.description) == (
        6,
        Category.HEALTH,
        "",
    )
    assert updated.spent_on == date(2025, 1, 11)


def test_update_without_changes_is_rejected(service):
    expense = service.add("5", "food")
    with pytest.raises(ValidationError):
        service.update(expense.id)


def test_operations_on_missing_expense_raise(service):
    with pytest.raises(ExpenseNotFoundError):
        service.get(99)
    with pytest.raises(ExpenseNotFoundError):
        service.update(99, amount="1")
    with pytest.raises(ExpenseNotFoundError):
        service.delete(99)


def test_total_is_exact(service):
    service.add("0.10", "food")
    service.add("0.20", "food")
    assert total(service.find()) == Decimal("0.30")
    assert total([]) == 0


def test_find_rejects_conflicting_or_reversed_ranges(service):
    with pytest.raises(ValidationError):
        service.find(month="2025-01", start="2025-01-01")
    with pytest.raises(ValidationError):
        service.find(start="2025-02-01", end="2025-01-01")


def test_monthly_totals_are_chronological(service):
    service.add("3", "food", spent_on="2025-02-01")
    service.add("1", "food", spent_on="2024-12-31")
    service.add("4", "other", spent_on="2025-02-28")
    assert list(service.monthly_totals().items()) == [("2024-12", 1), ("2025-02", 7)]


def test_month_summary_groups_and_orders_categories(service):
    service.add("10", "food", spent_on="2025-01-01")
    service.add("50", "housing", spent_on="2025-01-31")
    service.add("15", "food", spent_on="2025-01-15")
    service.add("99", "food", spent_on="2025-02-01")

    summary = service.month_summary("2025-01")

    assert (summary.count, summary.total) == (3, 75)
    assert list(summary.by_category.items()) == [
        (Category.HOUSING, 50),
        (Category.FOOD, 25),
    ]


def test_month_summary_of_empty_month(service):
    summary = service.month_summary("2025-01")
    assert (summary.count, summary.total, summary.by_category) == (0, 0, {})
