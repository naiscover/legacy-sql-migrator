"""The comparison logic: what counts as the same result and what doesn't."""
from datetime import date, datetime
from decimal import Decimal

from migrator.validate import compare, normalize, values_match


def test_null_and_empty_string_are_different():
    assert not values_match(None, "")
    assert not values_match("", None)
    assert values_match(None, None)


def test_numbers_match_within_tolerance():
    assert values_match("0.30000000000000004", "0.3")
    assert not values_match("0.31", "0.3")


def test_text_must_match_exactly():
    assert not values_match("Farah", "Farah ")


def test_normalize_formats():
    assert normalize(Decimal("145000.00")) == "145000"
    assert normalize(2.5) == "2.5"
    assert normalize(date(2024, 2, 29)) == "2024-02-29"
    assert normalize(datetime(2024, 8, 31)) == "2024-08-31"
    assert normalize(datetime(2024, 8, 31, 9, 30)) == "2024-08-31 09:30:00"
    assert normalize(None) is None


def test_unordered_results_ignore_row_order():
    result = compare(["id"], [["2"], ["1"]], ["id"], [["1"], ["2"]], ordered=False)
    assert result.passed


def test_ordered_results_check_row_order():
    result = compare(["id"], [["2"], ["1"]], ["id"], [["1"], ["2"]], ordered=True)
    assert not result.passed


def test_missing_row_is_reported():
    result = compare(["id"], [["1"]], ["id"], [["1"], ["2"]], ordered=True)
    assert "Row count differs: got 1, expected 2" in result.problems


def test_column_names_must_match():
    result = compare(["ID"], [["1"]], ["id", "name"], [["1", "a"]], ordered=True)
    assert not result.passed
    assert result.problems[0].startswith("Columns differ")
