"""The interface every storage backend implements."""

from abc import ABC, abstractmethod
from typing import Self

from expense_manager.models import Expense, ExpenseDraft, ExpenseFilter


class ExpenseRepository(ABC):
    """Stores expenses. Usable as a context manager, which closes it on exit."""

    @abstractmethod
    def add(self, draft: ExpenseDraft) -> Expense:
        """Store a draft under a new ID. IDs are never reused."""

    @abstractmethod
    def get(self, expense_id: int) -> Expense | None:
        """Return the expense, or None if it does not exist."""

    @abstractmethod
    def update(self, expense: Expense) -> bool:
        """Replace the expense with the same ID. Return False if there is none."""

    @abstractmethod
    def delete(self, expense_id: int) -> bool:
        """Remove the expense. Return False if it does not exist."""

    @abstractmethod
    def find(self, criteria: ExpenseFilter) -> list[Expense]:
        """Return matching expenses ordered by date, then ID."""

    def close(self) -> None:  # noqa: B027 - optional hook, not every backend needs it
        """Release any resources held by the backend."""

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.close()
