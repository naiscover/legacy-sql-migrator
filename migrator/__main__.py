"""Convert every legacy script, validate the results and write a report.

    python -m migrator                 # all scripts in legacy/oracle
    python -m migrator 02_dept_headcount.sql
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import sqlglot

from .convert import TARGETS, Conversion, convert
from .validate import Validation, connect, validate

ROOT = Path(__file__).resolve().parent.parent


@dataclass
class ScriptResult:
    name: str
    conversions: dict[str, Conversion]
    validation: Validation | None

    @property
    def status(self) -> str:
        if any(not c.ok for c in self.conversions.values()):
            return "manual"
        if self.validation is not None and not self.validation.passed:
            return "fail"
        if any(c.warnings for c in self.conversions.values()):
            return "review"
        if self.validation is None:
            return "no baseline"
        return "pass"


def has_top_level_order(sql: str) -> bool:
    tree = sqlglot.parse_one(sql, read="duckdb")
    return tree.args.get("order") is not None


def run(names: list[str], root: Path = ROOT, use_rules: bool = True) -> list[ScriptResult]:
    legacy_dir = root / "legacy" / "oracle"
    files = [legacy_dir / n for n in names] if names else sorted(legacy_dir.glob("*.sql"))
    con = connect(root / "data" / "seed.sql")
    results = []

    for path in files:
        source = path.read_text()
        conversions = {}
        for target in TARGETS:
            conversion = convert(source, target, use_rules)
            conversions[target] = conversion
            if conversion.ok and use_rules:
                out = root / "converted" / target / path.name
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(conversion.sql + ";\n")

        validation = None
        duck = conversions["duckdb"]
        expected = root / "expected" / f"{path.stem}.csv"
        if duck.ok and expected.exists():
            validation = validate(con, duck.sql, expected, ordered=has_top_level_order(duck.sql))
        results.append(ScriptResult(path.name, conversions, validation))
    return results


STATUS_TEXT = {
    "pass": "Pass",
    "review": "Pass, needs review",
    "fail": "Fail",
    "manual": "Needs manual conversion",
    "no baseline": "Converted, no baseline to check",
}


def write_report(results: list[ScriptResult], path: Path) -> None:
    lines = [
        "# Migration report",
        "",
        "Oracle scripts converted to DuckDB and Snowflake. DuckDB output is run against the",
        "sample data and compared with the rows the legacy version returned.",
        "",
        "| Script | Result | Rules applied (DuckDB) | Rules applied (Snowflake) |",
        "|---|---|---|---|",
    ]
    for r in results:
        rules = {t: ", ".join(c.rules_applied) or "none" for t, c in r.conversions.items()}
        lines.append(f"| `{r.name}` | {STATUS_TEXT[r.status]} | {rules['duckdb']} | {rules['snowflake']} |")

    details = [r for r in results if r.status != "pass"]
    if details:
        lines += ["", "## Details", ""]
    for r in details:
        lines.append(f"### `{r.name}`")
        lines.append("")
        for target, c in r.conversions.items():
            if c.error:
                lines.append(f"- {target}: {c.error}")
            for w in c.warnings:
                lines.append(f"- {target}: {w}")
        if r.validation and not r.validation.passed:
            lines += [f"- {p}" for p in r.validation.problems]
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert legacy Oracle SQL and check the results.")
    parser.add_argument("scripts", nargs="*", help="file names in legacy/oracle (default: all)")
    parser.add_argument(
        "--no-rules", action="store_true",
        help="skip the custom rules to see what plain sqlglot gets wrong (writes no files)",
    )
    args = parser.parse_args(argv)

    results = run(args.scripts, use_rules=not args.no_rules)
    width = max(len(r.name) for r in results)
    for r in results:
        print(f"{r.name:<{width}}  {STATUS_TEXT[r.status]}")
    if not args.no_rules:
        report = ROOT / "reports" / "report.md"
        write_report(results, report)
        print(f"\nReport written to {report.relative_to(ROOT)}")
    return 1 if any(r.status in ("fail", "manual") for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
