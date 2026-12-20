"""Storage backends and the factory that selects one."""

from expense_manager.config import Settings
from expense_manager.storage.base import ExpenseRepository
from expense_manager.storage.json_store import JsonExpenseRepository
from expense_manager.storage.sqlite_store import SqliteExpenseRepository


def open_repository(settings: Settings) -> ExpenseRepository:
    if settings.backend == "json":
        return JsonExpenseRepository(settings.data_file)
    return SqliteExpenseRepository(settings.data_file)
