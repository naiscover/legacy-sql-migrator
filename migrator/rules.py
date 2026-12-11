"""Conversion rules for Oracle SQL that sqlglot does not handle on its own.

Each rule looks at a parsed query (a sqlglot expression tree) and either
rewrites it or raises a warning for a person to review. Rules record what
they did, so the report can show exactly which rules touched each script.

The full list, with examples and known limits, is in docs/RULES.md.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

from sqlglot import exp, transforms
from sqlglot.dialects.oracle import Oracle
from sqlglot.time import format_time

ALL_TARGETS = frozenset({"duckdb", "snowflake"})
# sqlglot 30 stores the FROM clause under "from_"; older versions used "from".
FROM_KEY = "from_" if "from_" in exp.Select.arg_types else "from"


@dataclass
class RuleResult:
    """What a rule did to one query: the new tree and anything to report."""

    tree: exp.Expression
    applied: bool = False
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    targets: frozenset[str]
    apply: Callable[[exp.Expression, str], RuleResult]


# --- rewrites -------------------------------------------------------------

def outer_join_marks(tree: exp.Expression, target: str) -> RuleResult:
    """R1: turn Oracle's `a.id = b.id(+)` into a LEFT JOIN.

    Without this, sqlglot drops the (+) and the query becomes an inner join,
    which silently loses the rows that had no match.
    """
    if not any(col.args.get("join_mark") for col in tree.find_all(exp.Column)):
        return RuleResult(tree)
    return RuleResult(transforms.eliminate_join_marks(tree), applied=True)


def _rownum_limit(condition: exp.Expression) -> int | None:
    """Return n for `ROWNUM <= n` or `ROWNUM < n`, otherwise None."""
    if isinstance(condition, (exp.LTE, exp.LT)):
        left, right = condition.this, condition.expression
        if (
            isinstance(left, exp.Column)
            and left.name.upper() == "ROWNUM"
            and isinstance(right, exp.Literal)
            and not right.is_string
        ):
            n = int(right.this)
            return n if isinstance(condition, exp.LTE) else n - 1
    return None


def _hoist_subquery_order(select: exp.Select) -> None:
    """Move ORDER BY out of `SELECT ... FROM (SELECT ... ORDER BY x) WHERE ROWNUM <= n`.

    Oracle keeps the subquery's order when ROWNUM is applied outside it. Most
    other engines don't promise that, so the sort has to sit next to LIMIT.
    """
    if select.args.get("order"):
        return
    from_ = select.args.get(FROM_KEY)
    inner = from_.this if from_ else None
    if not isinstance(inner, exp.Subquery) or not isinstance(inner.this, exp.Select):
        return
    order = inner.this.args.get("order")
    if not order:
        return
    hoisted = order.copy()
    for col in hoisted.find_all(exp.Column):
        col.set("table", None)
    select.set("order", hoisted)
    inner.this.set("order", None)


def rownum_to_limit(tree: exp.Expression, target: str) -> RuleResult:
    """R2: turn `WHERE ROWNUM <= n` into `LIMIT n`.

    Only plain upper bounds are converted. Anything else that uses ROWNUM
    (ROWNUM > n, ROWNUM in the select list) is left alone and flagged.
    """
    result = RuleResult(tree)
    for select in tree.find_all(exp.Select):
        where = select.args.get("where")
        if not where:
            continue
        conditions = list(where.this.flatten()) if isinstance(where.this, exp.And) else [where.this]
        limits = [(c, _rownum_limit(c)) for c in conditions]
        matched = [(c, n) for c, n in limits if n is not None]
        if not matched:
            continue

        if select.args.get("order"):
            result.warnings.append(
                "ROWNUM is filtered before ORDER BY in Oracle, so the legacy query returns "
                "an arbitrary set of rows. LIMIT is applied after sorting, so results can differ."
            )

        _hoist_subquery_order(select)
        n = min(n for _, n in matched)
        remaining = [c for c, n in limits if n is None]
        if remaining:
            select.set("where", exp.Where(this=exp.and_(*remaining)))
        else:
            select.set("where", None)
        select.limit(n, copy=False)
        result.applied = True

    for col in tree.find_all(exp.Column):
        if col.name.upper() == "ROWNUM":
            result.warnings.append("ROWNUM is used in a way this tool can't convert. Rewrite it with ROW_NUMBER().")
            break
    return result


def null_safe_concat(tree: exp.Expression, target: str) -> RuleResult:
    """R3: keep Oracle's `'a' || NULL = 'a'` behaviour.

    Oracle treats NULL as an empty string when concatenating. DuckDB and
    Snowflake return NULL for the whole expression, so a single missing value
    blanks out the result. Wrapping each non-literal part in COALESCE(x, '')
    keeps the legacy output.
    """
    result = RuleResult(tree)
    for node in list(tree.find_all(exp.DPipe)):
        for key in ("this", "expression"):
            part = node.args.get(key)
            if part is None or isinstance(part, (exp.Literal, exp.DPipe, exp.Coalesce)):
                continue
            part.replace(exp.Coalesce(this=part.copy(), expressions=[exp.Literal.string("")]))
            result.applied = True
    return result


# Oracle number format codes, as in TO_CHAR(salary, 'FM999,990.00').
NUMBER_FORMAT = re.compile(r"^(FM)?[90,.$GDLSBV\s]+(MI|PR)?$", re.IGNORECASE)


def to_char_dates(tree: exp.Expression, target: str) -> RuleResult:
    """R4: convert TO_CHAR(date, 'YYYY-MM') for DuckDB.

    sqlglot drops the format argument for DuckDB. This maps Oracle's format
    codes to strftime codes and produces STRFTIME(date, '%Y-%m').
    Snowflake understands Oracle's TO_CHAR directly, so it is skipped there.
    """
    result = RuleResult(tree)
    for node in list(tree.find_all(exp.ToChar)):
        fmt = node.args.get("format")
        if not isinstance(fmt, exp.Literal) or NUMBER_FORMAT.match(fmt.this):
            continue  # left for sqlglot, which reports it as needing manual work
        python_fmt = format_time(fmt.this, Oracle.TIME_MAPPING, Oracle.TIME_TRIE)
        node.replace(exp.TimeToStr(this=node.this.copy(), format=exp.Literal.string(python_fmt)))
        result.applied = True
    return result


def drop_dual(tree: exp.Expression, target: str) -> RuleResult:
    """R5: remove `FROM dual`, which DuckDB doesn't have."""
    result = RuleResult(tree)
    for select in tree.find_all(exp.Select):
        from_ = select.args.get(FROM_KEY)
        if from_ and isinstance(from_.this, exp.Table) and from_.this.name.lower() == "dual" and not select.args.get("joins"):
            select.set(FROM_KEY, None)
            result.applied = True
    return result


# --- warnings only ----------------------------------------------------------

def empty_string_compare(tree: exp.Expression, target: str) -> RuleResult:
    """W1: flag comparisons with ''.

    Oracle stores '' as NULL, so `x = ''` is never true there. In the target
    it matches empty strings, so the meaning changes. Which one the business
    wants is a judgement call, so this is flagged instead of rewritten.
    """
    result = RuleResult(tree)
    for node in tree.find_all(exp.EQ, exp.NEQ):
        if any(isinstance(side, exp.Literal) and side.is_string and side.this == "" for side in (node.this, node.expression)):
            result.warnings.append(
                f"`{node.sql('oracle')}` never matches in Oracle (empty strings are NULL there) "
                "but does match in the target. Decide which behaviour is wanted."
            )
    return result


RULES: list[Rule] = [
    Rule("R1", "Oracle (+) outer joins to LEFT JOIN", ALL_TARGETS, outer_join_marks),
    Rule("R2", "ROWNUM <= n to LIMIT n", ALL_TARGETS, rownum_to_limit),
    Rule("R3", "NULL-safe string concatenation", ALL_TARGETS, null_safe_concat),
    Rule("R4", "TO_CHAR date formats to STRFTIME", frozenset({"duckdb"}), to_char_dates),
    Rule("R5", "Remove FROM dual", frozenset({"duckdb"}), drop_dual),
    Rule("W1", "Comparisons with empty strings", ALL_TARGETS, empty_string_compare),
]
