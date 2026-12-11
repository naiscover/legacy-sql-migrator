# Conversion rules

[sqlglot](https://github.com/tobymao/sqlglot) handles most of the translation from Oracle SQL. These rules cover the cases it gets wrong or refuses. Each rule was added because a sample script failed without it; `python -m migrator --no-rules` shows those failures.

Rules live in `migrator/rules.py` and run in the order listed here, before sqlglot writes the target SQL.

## R1: `(+)` outer joins to `LEFT JOIN`

**Targets:** DuckDB, Snowflake

Oracle's old outer join syntax marks the optional side with `(+)`:

```sql
-- Oracle
SELECT d.name, COUNT(e.id)
FROM departments d, employees e
WHERE d.id = e.dept_id(+)
GROUP BY d.name

-- converted
SELECT d.name, COUNT(e.id)
FROM departments AS d
LEFT JOIN employees AS e ON d.id = e.dept_id
GROUP BY d.name
```

**Why it matters:** without this rule, sqlglot drops the `(+)` for DuckDB and the query becomes an inner join. It still runs, but departments with no employees disappear from the results. This is the most dangerous kind of conversion bug, because nothing errors.

**Known limits:** uses sqlglot's `eliminate_join_marks`. Mixing `(+)` with ANSI `JOIN` syntax in one query is rejected by Oracle itself, so it isn't handled.

## R2: `ROWNUM <= n` to `LIMIT n`

**Targets:** DuckDB, Snowflake

```sql
-- Oracle
SELECT * FROM (SELECT id, salary FROM employees ORDER BY salary DESC) WHERE ROWNUM <= 3

-- converted
SELECT * FROM (SELECT id, salary FROM employees) ORDER BY salary DESC NULLS FIRST LIMIT 3
```

- `ROWNUM < n` becomes `LIMIT n - 1`.
- Other conditions in the same `WHERE` are kept.
- When the `ORDER BY` is inside a subquery, it's moved out next to the `LIMIT`. Oracle keeps a subquery's order when `ROWNUM` is applied outside it. DuckDB and Snowflake don't promise that.

**Flagged for review:** `ROWNUM` together with `ORDER BY` in the same query. Oracle numbers the rows *before* sorting, so `WHERE ROWNUM <= 3 ORDER BY hire_date DESC` takes three arbitrary rows and then sorts them. It's almost always a bug in the legacy code. The converted `LIMIT` sorts first, which is probably what the author meant, but the results won't match, so a person has to decide.

**Known limits:** `ROWNUM > n`, `ROWNUM` in the select list, and `ROWNUM` compared with a variable are flagged instead of converted. They need `ROW_NUMBER() OVER (...)`.

## R3: NULL-safe string concatenation

**Targets:** DuckDB, Snowflake

Oracle treats `NULL` as an empty string when concatenating, so `'Farah' || ' ' || NULL` is `'Farah '`. DuckDB and Snowflake return `NULL` for the whole expression.

```sql
-- Oracle
SELECT first_name || ' ' || last_name FROM employees

-- converted
SELECT COALESCE(first_name, '') || ' ' || COALESCE(last_name, '') FROM employees
```

**Why it matters:** one missing value blanks out the whole result. sqlglot passes `||` through unchanged because the syntax is the same in every dialect; only the behaviour differs.

**Known limits:** string literals aren't wrapped, since they can't be NULL. Oracle's `CONCAT()` function isn't covered yet.

## R4: `TO_CHAR` date formats to `STRFTIME`

**Targets:** DuckDB (Snowflake supports Oracle's `TO_CHAR` directly)

```sql
-- Oracle
TO_CHAR(hire_date, 'YYYY-MM')

-- converted
STRFTIME(hire_date, '%Y-%m')
```

Oracle format codes are mapped to strftime codes using sqlglot's Oracle time mapping. Without this rule, sqlglot refuses the conversion because DuckDB's `TO_CHAR` doesn't take a format.

**Known limits:** only literal formats are converted. `TO_CHAR` on numbers (`TO_CHAR(salary, '999,999')`) isn't handled and is reported as needing manual conversion.

## R5: remove `FROM dual`

**Targets:** DuckDB

Oracle needs `FROM dual` to select a value without a table. DuckDB has no `dual` table and doesn't need one.

## W1: comparisons with empty strings (warning only)

**Targets:** DuckDB, Snowflake

Oracle stores `''` as `NULL`, so `WHERE last_name = ''` never matches anything. In DuckDB and Snowflake it matches rows with an empty string. The tool can't know which behaviour the business relies on, so it flags these comparisons instead of rewriting them.

## Handled by sqlglot, checked by the samples

These needed no custom rule, but each has a sample script that proves the conversion gives the same rows:

| Oracle | Converted to | Sample |
|---|---|---|
| `NVL`, `NVL2`, `DECODE` (including `DECODE(x, NULL, ...)`) | `COALESCE` and `CASE` | `01_employee_directory.sql` |
| `DESC` sorts with NULLs first | `DESC NULLS FIRST` | `03_top_earners.sql` |
| `START WITH ... CONNECT BY` and `LEVEL` | recursive CTE (DuckDB), kept as is (Snowflake) | `05_org_chart.sql` |
| `MINUS` | `EXCEPT` | `06_empty_departments.sql` |
| `MONTHS_BETWEEN`, `ADD_MONTHS` with month-end dates | date arithmetic with `LAST_DAY` | `07_tenure.sql` |

## Anything else

sqlglot is set to raise an error on anything it can't translate. Those scripts are reported as **Needs manual conversion** instead of being converted with part of their meaning dropped.
