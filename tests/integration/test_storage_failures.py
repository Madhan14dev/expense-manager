"""Damaged files and failed writes must not lose data."""

import json
import os
import sqlite3
from datetime import date
from decimal import Decimal

import pytest

from expense_manager.errors import StorageError
from expense_manager.models import Category, ExpenseDraft, ExpenseFilter
from expense_manager.storage.json_store import JsonExpenseRepository
from expense_manager.storage.sqlite_store import SqliteExpenseRepository

DRAFT = ExpenseDraft(Decimal("1.00"), Category.FOOD, "", date(2025, 1, 1))
RECORD = {
    "id": 1,
    "amount": "1.00",
    "category": "food",
    "description": "",
    "spent_on": "2025-01-01",
}


@pytest.mark.parametrize(
    "content",
    [
        "",
        "{broken",
        "[]",
        "null",
        json.dumps({"next_id": 2, "expenses": [{"id": 1}]}),
        json.dumps({"next_id": 2, "expenses": [RECORD | {"amount": "NaN"}]}),
        json.dumps({"next_id": 2, "expenses": [RECORD | {"amount": 1.0}]}),
        json.dumps({"next_id": 1, "expenses": [RECORD]}),
        json.dumps({"next_id": 2, "expenses": [RECORD, RECORD]}),
    ],
)
def test_corrupt_json_is_reported_and_left_untouched(tmp_path, content):
    path = tmp_path / "expenses.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(StorageError):
        JsonExpenseRepository(path).add(DRAFT)

    assert path.read_text(encoding="utf-8") == content


def test_failed_json_write_keeps_previous_file(tmp_path, monkeypatch):
    repository = JsonExpenseRepository(tmp_path / "expenses.json")
    stored = repository.add(DRAFT)

    def fail(*_args):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(StorageError, match="disk full"):
        repository.add(DRAFT)

    assert repository.find(ExpenseFilter()) == [stored]
    assert [p.name for p in tmp_path.iterdir()] == ["expenses.json"]


def test_non_database_file_is_reported(tmp_path):
    path = tmp_path / "expenses.db"
    path.write_text("this is not a database" * 100)
    with pytest.raises(StorageError):
        SqliteExpenseRepository(path)


def test_corrupt_sqlite_row_is_reported(tmp_path):
    path = tmp_path / "expenses.db"
    with SqliteExpenseRepository(path) as repository:
        repository.add(DRAFT)
        connection = sqlite3.connect(path)
        with connection:
            connection.execute("UPDATE expenses SET category = 'unknown'")
        connection.close()
        with pytest.raises(StorageError, match="corrupt"):
            repository.find(ExpenseFilter())
