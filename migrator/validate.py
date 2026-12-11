"""Check that converted SQL returns the same rows as the legacy system did.

Each legacy script has a baseline in expected/<name>.csv: the rows the
Oracle version returned on the sample data. The converted DuckDB query runs
against the same data, and the two result sets are compared value by value.
"""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import duckdb

FLOAT_TOLERANCE = 1e-6
NULL_MARKER = ""  # an empty CSV cell means NULL in the baselines


@dataclass
class Validation:
    passed: bool
    problems: list[str] = field(default_factory=list)
    row_count: int = 0


def connect(seed_file: Path) -> duckdb.DuckDBPyConnection:
    """Open an in-memory DuckDB database loaded with the sample data."""
    con = duckdb.connect(":memory:")
    con.execute(seed_file.read_text())
    return con


def read_expected(path: Path) -> tuple[list[str], list[list[str | None]]]:
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    header, body = rows[0], rows[1:]
    return header, [[None if cell == NULL_MARKER else cell for cell in row] for row in body]


def normalize(value) -> str | None:
    """Turn a DuckDB value into the same text form the baseline CSV uses."""
    if value is None:
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, datetime):
        # Oracle has no date-only type, so a DATE at midnight is just a date.
        if value.time() == datetime.min.time() and value.tzinfo is None:
            return value.date().isoformat()
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (float, Decimal)):
        value = float(value)
        return str(int(value)) if value.is_integer() else repr(value)
    return str(value)


def values_match(actual: str | None, expected: str | None) -> bool:
    if actual is None or expected is None:
        return actual is expected
    if actual == expected:
        return True
    try:
        return math.isclose(float(actual), float(expected), rel_tol=FLOAT_TOLERANCE, abs_tol=FLOAT_TOLERANCE)
    except ValueError:
        return False


def _sort_key(row: list[str | None]) -> list[tuple[bool, str]]:
    return [(cell is None, cell or "") for cell in row]


def compare(
    columns: list[str],
    actual: list[list[str | None]],
    expected_columns: list[str],
    expected: list[list[str | None]],
    ordered: bool,
) -> Validation:
    problems = []
    if [c.lower() for c in columns] != [c.lower() for c in expected_columns]:
        problems.append(f"Columns differ: got {columns}, expected {expected_columns}")
        return Validation(False, problems, len(actual))

    if len(actual) != len(expected):
        problems.append(f"Row count differs: got {len(actual)}, expected {len(expected)}")

    if not ordered:
        actual, expected = sorted(actual, key=_sort_key), sorted(expected, key=_sort_key)

    for i, (got, want) in enumerate(zip(actual, expected), start=1):
        for col, g, w in zip(columns, got, want):
            if not values_match(g, w):
                problems.append(f"Row {i}, column {col}: got {g!r}, expected {w!r}")
    return Validation(not problems, problems, len(actual))


def validate(con: duckdb.DuckDBPyConnection, sql: str, expected_file: Path, ordered: bool) -> Validation:
    try:
        cursor = con.execute(sql)
    except duckdb.Error as e:
        return Validation(False, [f"Query failed in DuckDB: {e}"])
    columns = [d[0] for d in cursor.description]
    actual = [[normalize(v) for v in row] for row in cursor.fetchall()]
    expected_columns, expected = read_expected(expected_file)
    return compare(columns, actual, expected_columns, expected, ordered)
