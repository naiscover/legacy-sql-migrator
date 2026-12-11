"""Each rule: what it rewrites, and what it must leave alone."""
import pytest

from migrator.convert import convert


def duck(sql: str) -> str:
    result = convert(sql, "duckdb")
    assert result.ok, result.error
    return " ".join(result.sql.split())


# R1: (+) outer joins

def test_plus_join_becomes_left_join():
    out = duck("SELECT d.name FROM departments d, employees e WHERE d.id = e.dept_id(+)")
    assert "LEFT JOIN employees AS e ON d.id = e.dept_id" in out


def test_plus_join_keeps_other_filters_in_where():
    out = duck("SELECT d.name FROM departments d, employees e WHERE d.id = e.dept_id(+) AND d.location = 'Toronto'")
    assert "LEFT JOIN" in out
    assert "WHERE d.location = 'Toronto'" in out


def test_query_without_plus_join_is_untouched():
    result = convert("SELECT d.name FROM departments d, employees e WHERE d.id = e.dept_id", "duckdb")
    assert "R1" not in result.rules_applied


# R2: ROWNUM

def test_rownum_lte_becomes_limit():
    assert duck("SELECT * FROM employees WHERE ROWNUM <= 5").endswith("LIMIT 5")


def test_rownum_lt_is_one_less():
    assert duck("SELECT * FROM employees WHERE ROWNUM < 5").endswith("LIMIT 4")


def test_rownum_keeps_other_conditions():
    out = duck("SELECT * FROM employees WHERE status = 'A' AND ROWNUM <= 2")
    assert "WHERE status = 'A'" in out
    assert "ROWNUM" not in out
    assert out.endswith("LIMIT 2")


def test_subquery_order_moves_next_to_limit():
    out = duck("SELECT * FROM (SELECT id, salary FROM employees e ORDER BY e.salary DESC) WHERE ROWNUM <= 3")
    assert out.endswith(") ORDER BY salary DESC NULLS FIRST LIMIT 3")


def test_rownum_before_order_by_is_flagged():
    result = convert("SELECT id FROM employees WHERE ROWNUM <= 3 ORDER BY hire_date", "duckdb")
    assert any("arbitrary set of rows" in w for w in result.warnings)


def test_unconvertible_rownum_is_flagged():
    result = convert("SELECT ROWNUM, id FROM employees", "duckdb")
    assert any("ROW_NUMBER" in w for w in result.warnings)


# R3: NULL-safe concatenation

def test_concat_wraps_columns_in_coalesce():
    out = duck("SELECT first_name || ' ' || last_name FROM employees")
    assert out == "SELECT COALESCE(first_name, '') || ' ' || COALESCE(last_name, '') FROM employees"


def test_concat_rule_applies_to_snowflake_too():
    result = convert("SELECT a || b FROM t", "snowflake")
    assert "R3" in result.rules_applied


# R4: TO_CHAR formats

@pytest.mark.parametrize(
    ("oracle_format", "strftime"),
    [("YYYY-MM", "%Y-%m"), ("DD/MM/YYYY", "%d/%m/%Y"), ("YYYY-MM-DD HH24:MI:SS", "%Y-%m-%d %H:%M:%S")],
)
def test_to_char_formats_map_to_strftime(oracle_format, strftime):
    out = duck(f"SELECT TO_CHAR(hire_date, '{oracle_format}') FROM employees")
    assert f"STRFTIME(hire_date, '{strftime}')" in out


def test_to_char_number_format_needs_manual_work():
    result = convert("SELECT TO_CHAR(salary, 'FM999,990.00') FROM employees", "duckdb")
    assert not result.ok
    assert "R4" not in result.rules_applied


def test_to_char_is_left_for_snowflake():
    result = convert("SELECT TO_CHAR(hire_date, 'YYYY-MM') FROM employees", "snowflake")
    assert "TO_CHAR(hire_date, 'YYYY-MM')" in result.sql
    assert "R4" not in result.rules_applied


# R5: FROM dual

def test_from_dual_is_removed_for_duckdb():
    assert "dual" not in duck("SELECT 1 + 1 FROM dual").lower()


def test_real_table_is_kept():
    assert "FROM employees" in duck("SELECT 1 FROM employees")


# W1: empty strings

def test_empty_string_comparison_is_flagged():
    result = convert("SELECT id FROM employees WHERE last_name = ''", "duckdb")
    assert any(w.startswith("W1") for w in result.warnings)


# sqlglot safety net

def test_bad_sql_reports_a_parse_error():
    result = convert("SELECT FROM WHERE", "duckdb")
    assert not result.ok
    assert result.sql is None


def test_unknown_target_is_rejected():
    with pytest.raises(ValueError):
        convert("SELECT 1 FROM dual", "postgres")
