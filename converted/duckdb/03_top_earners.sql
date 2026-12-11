/* Three highest salaries, Oracle's classic "top N" pattern. */
/* Edge case: Oracle sorts NULLs first in DESC order, so Farah (no salary) */
/* comes out on top. The conversion keeps that legacy behaviour. */
SELECT
  *
FROM (
  SELECT
    id,
    first_name,
    salary
  FROM employees
)
ORDER BY
  salary DESC NULLS FIRST
LIMIT 3;
