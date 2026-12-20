"""Behavior that every storage backend must share."""

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from expense_manager.models import Category, ExpenseDraft, ExpenseFilter
from expense_manager.storage.json_store import JsonExpenseRepository
from expense_manager.storage.memory import InMemoryExpenseRepository
from expense_manager.storage.sqlite_store import SqliteExpenseRepository

PERSISTENT = {"json": JsonExpenseRepository, "sqlite": SqliteExpenseRepository}


@pytest.fixture(params=["memory", *PERSISTENT])
def repository(request, tmp_path):
    if request.param == "memory":
        yield InMemoryExpenseRepository()
        return
    with PERSISTENT[request.param](tmp_path / "data") as repository:
        yield repository


def draft(amount="12.50", category=Category.FOOD, day=date(2025, 1, 15)):
    return ExpenseDraft(Decimal(amount), category, "Café ☕ 'quoted'", day)


def test_add_then_get_returns_equal_expense(repository):
    stored = repository.add(draft())
    assert repository.get(stored.id) == stored
    assert str(repository.get(stored.id).amount) == "12.50"


def test_largest_amount_is_stored_exactly(repository):
    stored = repository.add(draft("9999999999.99"))
    assert repository.get(stored.id).amount == Decimal("9999999999.99")


def test_update_replaces_expense(repository):
    stored = repository.add(draft())
    changed = replace(stored, amount=Decimal("1.00"), category=Category.OTHER)
    assert repository.update(changed)
    assert repository.get(stored.id) == changed


def test_missing_expense(repository):
    missing = replace(repository.add(draft()), id=99)
    assert repository.get(99) is None
    assert not repository.update(missing)
    assert not repository.delete(99)


def test_deleted_ids_are_not_reused(repository):
    first = repository.add(draft())
    assert repository.delete(first.id)
    assert repository.add(draft()).id > first.id


def test_find_orders_by_date_then_id(repository):
    late = repository.add(draft(day=date(2025, 3, 1)))
    early = repository.add(draft(day=date(2025, 1, 1)))
    early_too = repository.add(draft(day=date(2025, 1, 1)))
    assert repository.find(ExpenseFilter()) == [early, early_too, late]


def test_filters_combine_and_dates_are_inclusive(repository):
    first = repository.add(draft(day=date(2025, 1, 1)))
    last = repository.add(draft(day=date(2025, 1, 31)))
    repository.add(draft(day=date(2025, 2, 1)))
    repository.add(draft(day=date(2025, 1, 10), category=Category.HEALTH))

    criteria = ExpenseFilter(date(2025, 1, 1), date(2025, 1, 31), Category.FOOD)
    assert repository.find(criteria) == [first, last]


@pytest.mark.parametrize("backend", PERSISTENT.values())
def test_data_survives_reopening(backend, tmp_path):
    path = tmp_path / "new" / "folder" / "data"
    with backend(path) as repository:
        stored = repository.add(draft())
    with backend(path) as repository:
        assert repository.find(ExpenseFilter()) == [stored]
