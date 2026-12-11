/* Meant to be "the three most recent hires", but it isn't. */
/* Edge case: Oracle applies ROWNUM before ORDER BY, so this takes three */
/* arbitrary rows and then sorts them. There is no fixed legacy result to */
/* compare against, so the tool flags it for review instead. */
SELECT
  id,
  first_name,
  hire_date
FROM employees
ORDER BY
  hire_date DESC NULLS FIRST
LIMIT 3;
