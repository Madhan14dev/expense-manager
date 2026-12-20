import csv
import json
import os
import subprocess
import sys

import pytest

from expense_manager.cli import main


@pytest.fixture(params=["sqlite", "json"], autouse=True)
def isolated_data(request, tmp_path, monkeypatch):
    """Point the application at a temporary folder, never at real data."""
    monkeypatch.setenv("EXPENSES_BACKEND", request.param)
    monkeypatch.setenv("EXPENSES_DATA_DIR", str(tmp_path / "data"))


@pytest.fixture
def cli(capsys):
    def invoke(*args):
        code = main(args)
        captured = capsys.readouterr()
        return code, captured.out, captured.err

    return invoke


@pytest.fixture
def sample(cli):
    cli("add", "1200", "housing", "-d", "Rent", "--date", "2025-01-01")
    cli("add", "12.50", "food", "-d", "Lunch", "--date", "2025-01-15")
    cli("add", "30", "transport", "--date", "2025-02-03")


def test_full_lifecycle(cli):
    assert cli("add", "5", "food", "--date", "2025-01-01")[0] == 0
    assert cli("update", "1", "--amount", "6")[0] == 0
    assert cli("total")[1] == "6.00\n"
    assert cli("delete", "1", "--yes")[0] == 0
    assert cli("list")[1] == "No expenses found.\n"


def test_list_filters_by_month(cli, sample):
    _, out, _ = cli("list", "--month", "2025-01")
    assert "Rent" in out
    assert "transport" not in out
    assert "2 expense(s), total 1,212.50" in out


def test_total_combines_filters(cli, sample):
    assert cli("total", "--from", "2025-01-02", "--to", "2025-02-03")[1] == "42.50\n"
    assert cli("total", "--category", "food")[1] == "12.50\n"


def test_summary(cli, sample):
    _, out, _ = cli("summary")
    assert [line.split() for line in out.splitlines()] == [
        ["2025-01", "1,212.50"],
        ["2025-02", "30.00"],
    ]
    _, out, _ = cli("summary", "--month", "2025-01")
    assert "housing" in out and "99.0%" in out


def test_summary_without_data(cli):
    assert cli("summary")[:2] == (0, "No expenses found.\n")
    assert cli("summary", "--month", "2020-01")[0] == 0


@pytest.mark.parametrize(
    "args",
    [
        ("add", "-5", "food"),
        ("add", "abc", "food"),
        ("add", "5", "nonsense"),
        ("update", "42", "--amount", "1"),
        ("delete", "42", "--yes"),
        ("delete", "abc", "--yes"),
        ("list", "--month", "2025-13"),
    ],
)
def test_invalid_operations_fail_cleanly(cli, args):
    code, out, err = cli(*args)
    assert (code, out) == (1, "")
    assert err.startswith("Error: ")


@pytest.mark.parametrize(("answer", "remaining"), [("y", "0.00"), ("", "5.00")])
def test_delete_asks_for_confirmation(cli, monkeypatch, answer, remaining):
    cli("add", "5", "food")
    monkeypatch.setattr("builtins.input", lambda _prompt: answer)
    cli("delete", "1")
    assert cli("total")[1].strip() == remaining


def test_export_csv_neutralizes_formulas(cli, sample, tmp_path):
    cli("add", "1", "other", "--description==SUM(A1)", "--date", "2025-03-01")
    path = tmp_path / "out.csv"
    assert cli("export", str(path))[0] == 0

    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 4
    assert rows[0]["amount"] == "1200.00"
    assert rows[3]["description"] == "'=SUM(A1)"


def test_export_json_respects_filter(cli, sample, tmp_path):
    path = tmp_path / "out.json"
    cli("export", str(path), "--category", "food")
    records = json.loads(path.read_text(encoding="utf-8"))
    assert [record["description"] for record in records] == ["Lunch"]


def test_export_protects_existing_file(cli, sample, tmp_path):
    path = tmp_path / "out.csv"
    path.write_text("precious")
    code, _, err = cli("export", str(path))
    assert code == 1 and "already exists" in err
    assert path.read_text() == "precious"
    assert cli("export", str(path), "--force")[0] == 0


def test_export_rejects_unknown_format(cli, tmp_path):
    assert cli("export", str(tmp_path / "out.xlsx"))[0] == 1


def test_module_entry_point_handles_limited_console_encoding():
    result = subprocess.run(
        [sys.executable, "-m", "expense_manager", "add", "5", "food", "-d", "寿司"],
        env=os.environ | {"PYTHONIOENCODING": "ascii"},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "Added #1: 5.00 food" in result.stdout
