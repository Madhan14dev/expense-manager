"""Exceptions raised by the application.

Everything inherits from ExpenseError, so the CLI can catch expected failures in
one place while real bugs still surface as tracebacks.
"""


class ExpenseError(Exception):
    """Base class for all expected application errors."""


class ValidationError(ExpenseError):
    """User input does not satisfy the rules."""


class ExpenseNotFoundError(ExpenseError):
    """No expense exists with the requested ID."""

    def __init__(self, expense_id: int) -> None:
        super().__init__(f"No expense with ID {expense_id}.")
        self.expense_id = expense_id


class StorageError(ExpenseError):
    """Data could not be read or written."""
