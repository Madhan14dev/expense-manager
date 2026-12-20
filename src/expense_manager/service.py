"""Business operations, independent of the user interface and storage backend."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import replace
from datetime import date
from decimal import Decimal

from expense_manager import validation
from expense_manager.errors import ExpenseNotFoundError, ValidationError
from expense_manager.models import (
    Category,
    Expense,
    ExpenseDraft,
    ExpenseFilter,
    MonthSummary,
)
from expense_manager.storage.base import ExpenseRepository


class ExpenseService:
    """Entry point for every interface.

    Methods accept raw text and validate it here, so a CLI, API or script cannot
    bypass the rules.
    """

    def __init__(self, repository: ExpenseRepository) -> None:
        self._repository = repository

    def add(
        self,
        amount: str,
        category: str,
        description: str = "",
        spent_on: str | None = None,
    ) -> Expense:
        """Store a new expense, dated today unless spent_on is given."""
        draft = ExpenseDraft(
            amount=validation.parse_amount(amount),
            category=validation.parse_category(category),
            description=validation.parse_description(description),
            spent_on=date.today() if spent_on is None else _parse_past_date(spent_on),
        )
        return self._repository.add(draft)

    def get(self, expense_id: int) -> Expense:
        expense = self._repository.get(expense_id)
        if expense is None:
            raise ExpenseNotFoundError(expense_id)
        return expense

    def update(
        self,
        expense_id: int,
        *,
        amount: str | None = None,
        category: str | None = None,
        description: str | None = None,
        spent_on: str | None = None,
    ) -> Expense:
        """Change the given fields. None means "leave unchanged"."""
        changes: dict[str, object] = {}
        if amount is not None:
            changes["amount"] = validation.parse_amount(amount)
        if category is not None:
            changes["category"] = validation.parse_category(category)
        if description is not None:
            changes["description"] = validation.parse_description(description)
        if spent_on is not None:
            changes["spent_on"] = _parse_past_date(spent_on)
        if not changes:
            raise ValidationError("Nothing to update: provide at least one new value.")

        updated = replace(self.get(expense_id), **changes)
        if not self._repository.update(updated):
            raise ExpenseNotFoundError(expense_id)
        return updated

    def delete(self, expense_id: int) -> None:
        if not self._repository.delete(expense_id):
            raise ExpenseNotFoundError(expense_id)

    def find(
        self,
        *,
        month: str | None = None,
        start: str | None = None,
        end: str | None = None,
        category: str | None = None,
    ) -> list[Expense]:
        """Return matching expenses, oldest first. No arguments means all."""
        if month is not None and (start is not None or end is not None):
            raise ValidationError("Use either a month or a date range, not both.")

        first = last = None
        if month is not None:
            first, last = validation.parse_month(month)
        if start is not None:
            first = validation.parse_date(start)
        if end is not None:
            last = validation.parse_date(end)
        if first and last and first > last:
            raise ValidationError("The start date is after the end date.")

        chosen = None if category is None else validation.parse_category(category)
        return self._repository.find(ExpenseFilter(first, last, chosen))

    def monthly_totals(self) -> dict[str, Decimal]:
        """Return the total per YYYY-MM month, in chronological order."""
        totals: defaultdict[str, Decimal] = defaultdict(Decimal)
        for expense in self.find():
            totals[expense.spent_on.isoformat()[:7]] += expense.amount
        return dict(totals)

    def month_summary(self, month: str) -> MonthSummary:
        """Return the total and category breakdown for one month."""
        first, last = validation.parse_month(month)
        expenses = self._repository.find(ExpenseFilter(start=first, end=last))

        by_category: defaultdict[Category, Decimal] = defaultdict(Decimal)
        for expense in expenses:
            by_category[expense.category] += expense.amount

        return MonthSummary(
            month=first.isoformat()[:7],
            count=len(expenses),
            total=total(expenses),
            by_category=dict(
                sorted(by_category.items(), key=lambda item: item[1], reverse=True)
            ),
        )


def total(expenses: Iterable[Expense]) -> Decimal:
    return sum((expense.amount for expense in expenses), Decimal("0.00"))


def _parse_past_date(text: str) -> date:
    """Parse the date of a real expense, which cannot be in the future."""
    parsed = validation.parse_date(text)
    if parsed > date.today():
        raise ValidationError(f"Date {parsed} is in the future.")
    return parsed
