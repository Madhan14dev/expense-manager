"""Domain objects. They are immutable and know nothing about storage or the CLI."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum


class Category(StrEnum):
    FOOD = "food"
    TRANSPORT = "transport"
    HOUSING = "housing"
    UTILITIES = "utilities"
    HEALTH = "health"
    EDUCATION = "education"
    ENTERTAINMENT = "entertainment"
    SHOPPING = "shopping"
    OTHER = "other"


@dataclass(frozen=True, slots=True)
class ExpenseDraft:
    """A validated expense that has not been stored yet, so it has no ID."""

    amount: Decimal
    category: Category
    description: str
    spent_on: date


@dataclass(frozen=True, slots=True)
class Expense:
    """A stored expense."""

    id: int
    amount: Decimal
    category: Category
    description: str
    spent_on: date

    def to_dict(self) -> dict[str, int | str]:
        """Return a JSON-compatible representation."""
        return {
            "id": self.id,
            "amount": f"{self.amount:.2f}",
            "category": self.category.value,
            "description": self.description,
            "spent_on": self.spent_on.isoformat(),
        }


@dataclass(frozen=True, slots=True)
class ExpenseFilter:
    """Criteria for selecting expenses. None means "any"; dates are inclusive."""

    start: date | None = None
    end: date | None = None
    category: Category | None = None

    def matches(self, expense: Expense) -> bool:
        return (
            (self.start is None or expense.spent_on >= self.start)
            and (self.end is None or expense.spent_on <= self.end)
            and (self.category is None or expense.category == self.category)
        )


@dataclass(frozen=True, slots=True)
class MonthSummary:
    """Spending for one month, with categories ordered from highest to lowest."""

    month: str
    count: int
    total: Decimal
    by_category: dict[Category, Decimal]
