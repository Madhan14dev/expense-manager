"""Write expenses to CSV or JSON files."""

import csv
import json
from collections.abc import Sequence
from pathlib import Path

from expense_manager.errors import StorageError, ValidationError
from expense_manager.models import Expense

_FIELDS = ["id", "spent_on", "category", "amount", "description"]
_FORMULA_PREFIXES = ("=", "+", "-", "@")


def export_expenses(
    expenses: Sequence[Expense], path: Path, *, overwrite: bool = False
) -> None:
    """Export to path, choosing the format from its .csv or .json extension."""
    extension = path.suffix.lower()
    if extension not in {".csv", ".json"}:
        raise ValidationError("Export file must end in .csv or .json.")

    # Mode "x" makes the existence check and the creation a single step.
    mode = "w" if overwrite else "x"
    # The BOM in utf-8-sig lets Excel detect the encoding of CSV files.
    encoding = "utf-8-sig" if extension == ".csv" else "utf-8"
    try:
        with path.open(mode, encoding=encoding, newline="") as file:
            if extension == ".csv":
                writer = csv.DictWriter(file, fieldnames=_FIELDS)
                writer.writeheader()
                writer.writerows(_csv_row(expense) for expense in expenses)
            else:
                records = [expense.to_dict() for expense in expenses]
                json.dump(records, file, indent=2, ensure_ascii=False)
    except FileExistsError as error:
        raise StorageError(
            f"{path} already exists. Use --force to replace it."
        ) from error
    except OSError as error:
        raise StorageError(f"Cannot write {path}: {error}") from error


def _csv_row(expense: Expense) -> dict[str, int | str]:
    row = expense.to_dict()
    # Spreadsheets execute cells that look like formulas; a quote disables that.
    if expense.description.startswith(_FORMULA_PREFIXES):
        row["description"] = f"'{expense.description}"
    return row
