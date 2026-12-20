from pathlib import Path

import pytest

from expense_manager.config import load_settings
from expense_manager.errors import ValidationError


def test_defaults():
    settings = load_settings({})
    assert settings.backend == "sqlite"
    assert settings.data_file == Path.home() / ".expense-manager" / "expenses.db"


def test_environment_overrides(tmp_path):
    settings = load_settings(
        {"EXPENSES_BACKEND": "JSON", "EXPENSES_DATA_DIR": str(tmp_path)}
    )
    assert settings.data_file == tmp_path / "expenses.json"


def test_unknown_backend_is_rejected():
    with pytest.raises(ValidationError):
        load_settings({"EXPENSES_BACKEND": "oracle"})
