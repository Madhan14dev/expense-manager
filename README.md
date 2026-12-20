# P01 - Personal Expense Manager

A command-line expense tracker: record, categorize, summarize and export personal
spending. Stores data in SQLite (default) or JSON, and has no runtime dependencies.

## Setup

Requires Python 3.11 or newer. On Windows, from this folder in PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

On macOS or Linux, use `python3 -m venv .venv` and `source .venv/bin/activate`.

## Usage

```powershell
expenses add 12.50 food -d "Lunch"
expenses add 1200 housing -d "Rent" --date 2026-01-01
expenses list --month 2026-01
expenses update 1 --amount 14
expenses delete 1
expenses total --from 2026-01-01 --to 2026-03-31 --category food
expenses summary                    # total per month
expenses summary --month 2026-01    # one month by category
expenses export january.csv --month 2026-01
```

Run `expenses --help` or `expenses COMMAND --help` for all options.

Categories: food, transport, housing, utilities, health, education,
entertainment, shopping, other.

## Configuration

| Variable | Default | Meaning |
| -------- | ------- | ------- |
| `EXPENSES_BACKEND` | `sqlite` | `sqlite` or `json` |
| `EXPENSES_DATA_DIR` | `.expense-manager` in your home folder | Where data is stored |

The backends are separate stores; switching does not move existing records.

## Structure

```text
p01-expense-manager/
├── docs/
│   ├── plan.md              requirements, milestones, competency checklist
│   ├── architecture.md      layers, data model, failure handling, limitations
│   └── decisions/           architecture decision records
├── src/expense_manager/
│   ├── cli.py               commands and output
│   ├── service.py           business operations
│   ├── validation.py        text to typed values
│   ├── models.py            domain objects
│   ├── exporters.py         CSV and JSON export
│   ├── config.py            environment settings
│   ├── errors.py            exception hierarchy
│   └── storage/             interface plus memory, JSON and SQLite backends
├── tests/
│   ├── unit/                logic in isolation
│   └── integration/         real files, databases and commands
└── pyproject.toml
```

## Development

```powershell
pytest --cov          # tests with coverage
ruff check .          # lint
ruff format .         # format
```

Tests use temporary folders and never touch your real data.
