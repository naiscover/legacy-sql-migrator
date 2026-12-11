"""Convert one Oracle SQL script to a target dialect."""
from __future__ import annotations

from dataclasses import dataclass, field

import sqlglot
from sqlglot.errors import ErrorLevel, ParseError, UnsupportedError

from .rules import RULES

TARGETS = ("duckdb", "snowflake")


@dataclass
class Conversion:
    source: str
    target: str
    sql: str | None = None
    rules_applied: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def convert(source: str, target: str, use_rules: bool = True) -> Conversion:
    """Parse Oracle SQL, apply the custom rules, then let sqlglot write the target dialect.

    sqlglot is set to raise on anything it can't translate, so a script is
    never converted silently with part of its meaning dropped.
    Pass use_rules=False to see what sqlglot produces on its own.
    """
    if target not in TARGETS:
        raise ValueError(f"Unknown target {target!r}. Choose one of: {', '.join(TARGETS)}")

    result = Conversion(source=source, target=target)
    try:
        tree = sqlglot.parse_one(source, read="oracle")
    except ParseError as e:
        result.error = f"Could not parse the Oracle SQL: {e}"
        return result

    for rule in RULES if use_rules else []:
        if target not in rule.targets:
            continue
        outcome = rule.apply(tree, target)
        tree = outcome.tree
        if outcome.applied:
            result.rules_applied.append(rule.id)
        result.warnings.extend(f"{rule.id}: {w}" for w in outcome.warnings)

    try:
        result.sql = tree.sql(dialect=target, pretty=True, unsupported_level=ErrorLevel.RAISE)
    except UnsupportedError as e:
        result.error = f"Needs manual conversion: {e}"
    return result
