"""Keep expenses in a SQLite database."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path

from expense_manager.errors import StorageError
from expense_manager.models import Category, Expense, ExpenseDraft, ExpenseFilter
from expense_manager.storage.base import ExpenseRepository

_SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    amount_minor INTEGER NOT NULL CHECK (amount_minor > 0),
    category     TEXT    NOT NULL,
    description  TEXT    NOT NULL,
    spent_on     TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_expenses_spent_on ON expenses (spent_on);
"""


class SqliteExpenseRepository(ExpenseRepository):
    def __init__(self, path: Path) -> None:
        self._path = path
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            self._connection = sqlite3.connect(path)
        except (OSError, sqlite3.Error) as error:
            raise StorageError(f"Cannot open {path}: {error}") from error

        self._connection.row_factory = sqlite3.Row
        try:
            with self._transaction() as connection:
                connection.executescript(_SCHEMA)
        except StorageError:
            self.close()
            raise

    def add(self, draft: ExpenseDraft) -> Expense:
        with self._transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO expenses (amount_minor, category, description, spent_on) "
                "VALUES (?, ?, ?, ?)",
                _to_columns(draft),
            )
        return Expense(
            id=cursor.lastrowid,
            amount=draft.amount,
            category=draft.category,
            description=draft.description,
            spent_on=draft.spent_on,
        )

    def get(self, expense_id: int) -> Expense | None:
        with self._transaction() as connection:
            row = connection.execute(
                "SELECT * FROM expenses WHERE id = ?", (expense_id,)
            ).fetchone()
        return None if row is None else self._to_expense(row)

    def update(self, expense: Expense) -> bool:
        with self._transaction() as connection:
            cursor = connection.execute(
                "UPDATE expenses SET amount_minor = ?, category = ?, "
                "description = ?, spent_on = ? WHERE id = ?",
                (*_to_columns(expense), expense.id),
            )
        return cursor.rowcount == 1

    def delete(self, expense_id: int) -> bool:
        with self._transaction() as connection:
            cursor = connection.execute(
                "DELETE FROM expenses WHERE id = ?", (expense_id,)
            )
        return cursor.rowcount == 1

    def find(self, criteria: ExpenseFilter) -> list[Expense]:
        # Only these fixed fragments enter the SQL text; values stay parameters.
        conditions: list[str] = []
        parameters: list[str] = []
        if criteria.start is not None:
            conditions.append("spent_on >= ?")
            parameters.append(criteria.start.isoformat())
        if criteria.end is not None:
            conditions.append("spent_on <= ?")
            parameters.append(criteria.end.isoformat())
        if criteria.category is not None:
            conditions.append("category = ?")
            parameters.append(criteria.category.value)

        where = f"WHERE {' AND '.join(conditions)} " if conditions else ""
        with self._transaction() as connection:
            rows = connection.execute(
                f"SELECT * FROM expenses {where}ORDER BY spent_on, id", parameters
            ).fetchall()
        return [self._to_expense(row) for row in rows]

    def close(self) -> None:
        self._connection.close()

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        """Commit on success, roll back on failure, and translate errors."""
        try:
            with self._connection:
                yield self._connection
        except sqlite3.Error as error:
            raise StorageError(f"Database error in {self._path}: {error}") from error

    def _to_expense(self, row: sqlite3.Row) -> Expense:
        try:
            return Expense(
                id=row["id"],
                amount=Decimal(row["amount_minor"]).scaleb(-2),
                category=Category(row["category"]),
                description=row["description"],
                spent_on=date.fromisoformat(row["spent_on"]),
            )
        except (TypeError, ValueError, ArithmeticError) as error:
            raise StorageError(
                f"Expense {row['id']} in {self._path} is corrupt: {error}"
            ) from error


def _to_columns(expense: Expense | ExpenseDraft) -> tuple[int, str, str, str]:
    return (
        int(expense.amount.scaleb(2)),
        expense.category.value,
        expense.description,
        expense.spent_on.isoformat(),
    )
