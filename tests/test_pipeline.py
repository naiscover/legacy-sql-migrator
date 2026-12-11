"""End to end: every sample script converts and matches its baseline."""
import shutil
from pathlib import Path

import pytest

from migrator.__main__ import run, write_report

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def workspace(tmp_path):
    """A copy of the inputs, so tests never overwrite converted/ or reports/."""
    for folder in ("legacy", "data", "expected"):
        shutil.copytree(ROOT / folder, tmp_path / folder)
    return tmp_path


def by_name(results):
    return {r.name: r for r in results}


def test_all_scripts_pass_or_are_flagged(workspace):
    results = by_name(run([], root=workspace))
    assert results["08_recent_hires.sql"].status == "review"
    others = {name: r.status for name, r in results.items() if name != "08_recent_hires.sql"}
    assert set(others.values()) == {"pass"}, others


def test_converted_files_are_written(workspace):
    run(["02_dept_headcount.sql"], root=workspace)
    for target in ("duckdb", "snowflake"):
        assert "LEFT JOIN" in (workspace / "converted" / target / "02_dept_headcount.sql").read_text()


def test_plain_sqlglot_gets_these_wrong(workspace):
    """Without the custom rules, these scripts break. This is why the rules exist."""
    results = by_name(run([], root=workspace, use_rules=False))
    assert results["01_employee_directory.sql"].status == "fail"  # NULL name instead of 'Farah '
    assert results["02_dept_headcount.sql"].status == "manual"  # (+) join
    assert results["03_top_earners.sql"].status == "fail"  # ROWNUM left in
    assert results["04_hires_by_month.sql"].status == "manual"  # TO_CHAR format


def test_report_lists_every_script(workspace):
    results = run([], root=workspace)
    report = workspace / "reports" / "report.md"
    write_report(results, report)
    text = report.read_text()
    for r in results:
        assert r.name in text
    assert "needs review" in text
