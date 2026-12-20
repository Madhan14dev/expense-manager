# Architecture

```text
CLI (cli.py)                 parse arguments, print results, set exit code
Web demo (web.py)            Streamlit page, an alternative to the CLI
  |
ExpenseService (service.py)  business rules; validates all input (validation.py)
  |
ExpenseRepository            abstract interface (storage/base.py)
  |
  +-- InMemoryExpenseRepository   web demo, tests, and the engine of the JSON store
  +-- JsonExpenseRepository       one JSON file
  +-- SqliteExpenseRepository     one SQLite database (default)
```

Dependencies point downwards. The service never prints, and the storage layer
never sees raw user input.

## Example: `expenses add 12.50 food -d "Lunch"`

1. `cli.py` parses the arguments, loads `Settings` and opens a repository.
2. `ExpenseService.add` turns the strings into an `ExpenseDraft`: a `Decimal`, a
   `Category` and a `date`. Bad input raises `ValidationError` here.
3. The repository assigns an ID, saves, and returns the stored `Expense`.
4. The CLI prints it. Any `ExpenseError` becomes a one-line message on stderr.

## Data model

| Field | Python | JSON | SQLite |
| ----- | ------ | ---- | ------ |
| id | `int` | number | `INTEGER PRIMARY KEY AUTOINCREMENT` |
| amount | `Decimal` | string `"12.50"` | `INTEGER` hundredths (`1250`) |
| category | `Category` | string | `TEXT` |
| description | `str` | string | `TEXT` |
| spent_on | `date` | `"YYYY-MM-DD"` | `TEXT` `"YYYY-MM-DD"` |

IDs are never reused after deletion, in any backend.

## Failure handling

| Failure | Behavior |
| ------- | -------- |
| Invalid input | Message, exit code 1, nothing written |
| Unknown ID | Message, exit code 1 |
| Corrupt data file | Message, exit code 1, file left untouched |
| Failure during JSON save | Previous file survives (temp file, then atomic replace) |
| Failure during SQLite write | Transaction is rolled back |
| Export target exists | Refused unless `--force` |
| Bad command syntax | `argparse` usage message, exit code 2 |

## Known limitations

- The web demo has no login, so it keeps each visitor's data in memory and loses it
  when the session ends.
- The JSON backend has no file locking: two simultaneous writers can lose an
  update. Use SQLite if that matters.
- Summaries load matching rows into Python. This is fine for personal data; a
  large dataset should aggregate in SQL.
- The two backends are separate stores. Switching does not move records.
