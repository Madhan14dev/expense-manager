"""Keep expenses in a dictionary. Nothing survives the end of the program."""

from collections.abc import Iterable

from expense_manager.models import Expense, ExpenseDraft, ExpenseFilter
from expense_manager.storage.base import ExpenseRepository


class InMemoryExpenseRepository(ExpenseRepository):
    def __init__(self, expenses: Iterable[Expense] = (), next_id: int = 1) -> None:
        self._expenses = {expense.id: expense for expense in expenses}
        self.next_id = next_id

    def add(self, draft: ExpenseDraft) -> Expense:
        expense = Expense(
            id=self.next_id,
            amount=draft.amount,
            category=draft.category,
            description=draft.description,
            spent_on=draft.spent_on,
        )
        self._expenses[expense.id] = expense
        self.next_id += 1
        return expense

    def get(self, expense_id: int) -> Expense | None:
        return self._expenses.get(expense_id)

    def update(self, expense: Expense) -> bool:
        if expense.id not in self._expenses:
            return False
        self._expenses[expense.id] = expense
        return True

    def delete(self, expense_id: int) -> bool:
        return self._expenses.pop(expense_id, None) is not None

    def find(self, criteria: ExpenseFilter) -> list[Expense]:
        matching = [e for e in self._expenses.values() if criteria.matches(e)]
        return sorted(matching, key=lambda e: (e.spent_on, e.id))
