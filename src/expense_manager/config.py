"""Runtime settings, read from environment variables."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from expense_manager.errors import ValidationError

BACKENDS = {"sqlite": "expenses.db", "json": "expenses.json"}


@dataclass(frozen=True, slots=True)
class Settings:
    backend: str
    data_dir: Path

    @property
    def data_file(self) -> Path:
        return self.data_dir / BACKENDS[self.backend]


def load_settings(environ: Mapping[str, str] = os.environ) -> Settings:
    backend = (environ.get("EXPENSES_BACKEND") or "sqlite").lower()
    if backend not in BACKENDS:
        raise ValidationError(
            f"EXPENSES_BACKEND must be one of: {', '.join(BACKENDS)}."
        )
    data_dir = environ.get("EXPENSES_DATA_DIR")
    return Settings(
        backend=backend,
        data_dir=Path(data_dir) if data_dir else Path.home() / ".expense-manager",
    )
