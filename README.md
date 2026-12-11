# Legacy SQL Migrator

Converts legacy Oracle SQL to DuckDB and Snowflake, then proves each conversion is correct by running it and comparing the results with what the original returned.

**Stack:** Python, SQL, [sqlglot](https://github.com/tobymao/sqlglot), DuckDB, pytest, GitHub Actions.

## Why

Translating SQL between dialects is mostly mechanical, and libraries like sqlglot do it well. The hard part is the small differences in *behaviour* that the syntax hides: a query converts cleanly, runs without errors, and returns different rows. This project focuses on catching those:

- Oracle's `(+)` outer join, which a naive conversion turns into an inner join that silently drops rows
- `'a' || NULL`, which is `'a'` in Oracle but `NULL` everywhere else
- `ROWNUM`, which Oracle applies *before* `ORDER BY`
- Oracle sorting NULLs first in descending order
- `ADD_MONTHS` on 29 February

## How it works

```
legacy/oracle/*.sql --> convert --> converted/duckdb/*.sql    --> run on sample data --> compare with expected/*.csv
                        (sqlglot +  converted/snowflake/*.sql                            --> reports/report.md
                         custom rules)
```

1. **Convert.** Each script is parsed as Oracle SQL. The custom rules in `migrator/rules.py` fix what sqlglot gets wrong, then sqlglot writes DuckDB and Snowflake SQL. Anything sqlglot can't translate is reported, never silently dropped.
2. **Validate.** The DuckDB version runs against `data/seed.sql`, and its rows are compared value by value with the baseline in `expected/`: column names, row count, NULLs, and row order when the query has an `ORDER BY`.
3. **Report.** Every script gets a result: pass, pass but needs review, fail, or needs manual conversion. See [`reports/report.md`](reports/report.md).

The rules, with before-and-after examples and known limits, are documented in [`docs/RULES.md`](docs/RULES.md).

## Do the custom rules matter?

`python -m migrator --no-rules` runs the same pipeline with plain sqlglot:

| Script | sqlglot alone | With the rules |
|---|---|---|
| `01_employee_directory` | Fail: a missing last name makes the full name NULL | Pass |
| `02_dept_headcount` | Can't convert the `(+)` join | Pass |
| `03_top_earners` | Fails in DuckDB: `ROWNUM` doesn't exist | Pass |
| `04_hires_by_month` | Can't convert `TO_CHAR` with a format | Pass |
| `05` to `07` | Pass | Pass |
| `08_recent_hires` | Converted, but nothing flags the problem | Flagged for review |

## Run it

Needs Python 3.10 or newer. No database to install: DuckDB runs in memory.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m migrator                 # convert, validate and write the report
python -m migrator 02_dept_headcount.sql
python -m migrator --no-rules      # see what plain sqlglot gets wrong
pytest                             # run the tests
```

The command exits with an error if any script fails or needs manual conversion, so it can run in CI.

## Adding a script

1. Put the Oracle query in `legacy/oracle/`, one query per file.
2. Add any tables or rows it needs to `data/seed.sql`.
3. Put the rows the legacy system returned in `expected/<same name>.csv`. An empty cell means NULL.
4. Run `python -m migrator`. If it fails, either add a rule to `migrator/rules.py` (with tests and a section in `docs/RULES.md`) or document why it needs manual work.

## Limitations

- **The baselines are hand-written.** There's no Oracle database in this project, so the expected results were worked out from Oracle's documented behaviour. In a real migration you'd capture them by running each script on the legacy system.
- **Only the DuckDB output is executed.** The Snowflake output is converted with the same rules but not run, since that needs a Snowflake account.
- **One query per file.** PL/SQL procedures, cursors and DDL aren't supported yet.
