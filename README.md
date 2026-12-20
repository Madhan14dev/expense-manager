# Personal Expense Manager

A command-line expense tracker: record, categorize, summarize and export personal
spending. Stores data in SQLite (default) or JSON, and has no runtime dependencies.
An optional web page shows the same features in a browser.

**[Try the live demo](https://madhan-expense-manager.streamlit.app/)** with sample data, no
sign-in needed. If the app is asleep, wake it and allow a moment for it to start.

## Setup

Requires Python 3.11 or newer. On Windows, from this folder in PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev,web]"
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

## Web demo

```powershell
streamlit run src/expense_manager/web.py
```

Then open [http://localhost:8501](http://localhost:8501). The page has no login, so every visitor gets a
private copy of the sample data, kept in memory only. It never reads or changes the
expenses you record with the `expenses` command.

## Configuration

These settings apply to the `expenses` command.

| Variable              | Default                                  | Meaning                |
| --------------------- | ---------------------------------------- | ---------------------- |
| `EXPENSES_BACKEND`  | `sqlite`                               | `sqlite` or `json` |
| `EXPENSES_DATA_DIR` | `.expense-manager` in your home folder | Where data is stored   |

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
│   ├── web.py               Streamlit web demo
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
├── requirements.txt         dependencies for hosting the web demo
└── pyproject.toml
```

## Development

```powershell
pytest --cov          # tests with coverage
ruff check .          # lint
ruff format .         # format
```

Tests use temporary folders and never touch your real data.
