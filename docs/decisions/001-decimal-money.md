# ADR-001: Represent money as Decimal, stored as integer hundredths

**Status:** Accepted

**Context:** Totals must be exact. Binary floats cannot represent most decimal
fractions, so `0.1 + 0.2` is `0.30000000000000004`.

**Alternatives:** `float` (inexact); integer hundredths everywhere (exact, but
every input and output needs converting).

**Decision:** `Decimal` in Python, a string in JSON, integer hundredths in SQLite,
which has no decimal type.

**Trade-offs:** Conversion code at the SQLite boundary. Amounts are limited to two
decimal places, so currencies with three are unsupported.

**Validation:** `test_total_is_exact` and the storage contract tests.
