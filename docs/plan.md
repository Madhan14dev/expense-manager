# P01 Project Plan

## Problem

Record daily expenses, keep them between sessions, and see where the money goes.
Single user, single machine, single currency.

## Requirements

| # | Requirement | Where it lives |
| - | ----------- | -------------- |
| R1 | Add, update and delete expenses | `service.py`, `cli.py` |
| R2 | Categorize transactions | `models.py` (`Category`) |
| R3 | Calculate total spending | `service.py` (`total`) |
| R4 | Monthly summaries | `service.py` (`monthly_totals`, `month_summary`) |
| R5 | Persistent storage | `storage/` |
| R6 | Validate user input | `validation.py` |
| R7 | Export records | `exporters.py` |
| R8 | Handle invalid operations | `errors.py`, exit codes in `cli.py` |

Non-functional: exact money arithmetic, no data loss on a failed write, no
runtime dependencies, business logic usable without the CLI.

Out of scope: multiple currencies, multiple users, budgets, recurring expenses.

## Milestones

The repository contains the finished V1.0. Study or rebuild it in this order.

| Version | Goal | Files | Concepts |
| ------- | ---- | ----- | -------- |
| V0.1 | In-memory management | `models.py`, `storage/memory.py`, `service.py` | dataclasses, enums, dicts, comprehensions |
| V0.2 | JSON persistence | `storage/json_store.py` | files, serialization, atomic writes |
| V0.3 | Validation and errors | `validation.py`, `errors.py` | exceptions, regex, `Decimal` |
| V0.4 | Modular OOP architecture | `storage/base.py`, `cli.py`, `config.py` | abstract classes, dependency injection |
| V0.5 | SQLite | `storage/sqlite_store.py` | SQL, transactions, constraints |
| V1.0 | Tests and documentation | `tests/`, `docs/` | fixtures, parametrization |

## Competency checklist

Finished code does not complete the project: the roadmap also requires verified
understanding.

- [ ] Rebuild V0.1 in an empty folder without AI assistance.
- [ ] Explain why `find()` returns a new list and not the internal dictionary.
- [ ] Explain why `Expense` is frozen, and what `dataclasses.replace` does.
- [ ] Explain why `0.1 + 0.2 != 0.3` and how the design avoids it.
- [ ] Explain what happens to the JSON file if the program dies mid-save.
- [ ] Explain why SQL values are passed as `?` parameters.
- [ ] Add a `--search` filter on descriptions, with tests, without help.
