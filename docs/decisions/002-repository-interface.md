# ADR-002: Put storage behind a repository interface

**Status:** Accepted

**Context:** The project moves from memory to JSON to SQLite, and P03 reuses the
same logic behind a REST API.

**Alternatives:** Call SQLite directly from the service (less code, but business
rules and SQL become inseparable); an ORM (unneeded for one table, and it hides
the SQL this project is meant to teach).

**Decision:** An abstract `ExpenseRepository` with three implementations. The
service receives one through its constructor.

**Trade-offs:** One extra layer, and filters must be implemented per backend.

**Validation:** `tests/integration/test_storage_contract.py` runs the same tests
against every backend.

**Consequences:** P03 can add PostgreSQL by writing one new class.
