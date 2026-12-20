"""Keep expenses in a single JSON file.

Every operation loads the file into an in-memory repository, and every change
writes the whole file back. That is simple and fast enough for personal data.
"""

import json
import os
import tempfile
from pathlib import Path

from expense_manager import validation
from expense_manager.errors import StorageError, ValidationError
from expense_manager.models import Expense, ExpenseDraft, ExpenseFilter
from expense_manager.storage.base import ExpenseRepository
from expense_manager.storage.memory import InMemoryExpenseRepository

# What parsing can raise when the file is not in the expected format.
_FORMAT_ERRORS = (KeyError, TypeError, ValueError, AttributeError, ValidationError)


class JsonExpenseRepository(ExpenseRepository):
    def __init__(self, path: Path) -> None:
        self._path = path

    def add(self, draft: ExpenseDraft) -> Expense:
        store = self._load()
        expense = store.add(draft)
        self._save(store)
        return expense

    def get(self, expense_id: int) -> Expense | None:
        return self._load().get(expense_id)

    def update(self, expense: Expense) -> bool:
        store = self._load()
        found = store.update(expense)
        if found:
            self._save(store)
        return found

    def delete(self, expense_id: int) -> bool:
        store = self._load()
        found = store.delete(expense_id)
        if found:
            self._save(store)
        return found

    def find(self, criteria: ExpenseFilter) -> list[Expense]:
        return self._load().find(criteria)

    def _load(self) -> InMemoryExpenseRepository:
        try:
            text = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return InMemoryExpenseRepository()
        except (OSError, UnicodeDecodeError) as error:
            raise StorageError(f"Cannot read {self._path}: {error}") from error

        try:
            data = json.loads(text)
            expenses = [_expense_from_dict(record) for record in data["expenses"]]
            next_id = int(data["next_id"])
        except _FORMAT_ERRORS as error:
            raise StorageError(
                f"{self._path} is not a valid expense file: {error}"
            ) from error

        ids = {expense.id for expense in expenses}
        if len(ids) != len(expenses) or next_id <= max(ids, default=0):
            raise StorageError(f"{self._path} contains inconsistent expense IDs.")
        return InMemoryExpenseRepository(expenses, next_id)

    def _save(self, store: InMemoryExpenseRepository) -> None:
        """Write a temporary file, then atomically swap it into place.

        A crash leaves either the old file or the new one, never a partial file.
        """
        data = {
            "next_id": store.next_id,
            "expenses": [expense.to_dict() for expense in store.find(ExpenseFilter())],
        }
        temporary: Path | None = None
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=self._path.parent,
                prefix=f"{self._path.name}.",
                suffix=".tmp",
                delete=False,
            ) as file:
                temporary = Path(file.name)
                json.dump(data, file, indent=2, ensure_ascii=False)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self._path)
        except OSError as error:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
            raise StorageError(f"Cannot write {self._path}: {error}") from error


def _expense_from_dict(record: dict) -> Expense:
    """Rebuild an expense, validating it because the file may be hand-edited."""
    return Expense(
        id=validation.parse_expense_id(str(record["id"])),
        amount=validation.parse_amount(record["amount"]),
        category=validation.parse_category(record["category"]),
        description=validation.parse_description(record["description"]),
        spent_on=validation.parse_date(record["spent_on"]),
    )
