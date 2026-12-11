# Migration report

Oracle scripts converted to DuckDB and Snowflake. DuckDB output is run against the
sample data and compared with the rows the legacy version returned.

| Script | Result | Rules applied (DuckDB) | Rules applied (Snowflake) |
|---|---|---|---|
| `01_employee_directory.sql` | Pass | R3 | R3 |
| `02_dept_headcount.sql` | Pass | R1 | R1 |
| `03_top_earners.sql` | Pass | R2 | R2 |
| `04_hires_by_month.sql` | Pass | R4 | none |
| `05_org_chart.sql` | Pass | none | none |
| `06_empty_departments.sql` | Pass | none | none |
| `07_tenure.sql` | Pass | none | none |
| `08_recent_hires.sql` | Pass, needs review | R2 | R2 |

## Details

### `08_recent_hires.sql`

- duckdb: R2: ROWNUM is filtered before ORDER BY in Oracle, so the legacy query returns an arbitrary set of rows. LIMIT is applied after sorting, so results can differ.
- snowflake: R2: ROWNUM is filtered before ORDER BY in Oracle, so the legacy query returns an arbitrary set of rows. LIMIT is applied after sorting, so results can differ.
