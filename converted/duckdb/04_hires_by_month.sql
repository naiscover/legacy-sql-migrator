/* Number of hires per month. */
/* Edge case: TO_CHAR with an Oracle date format, which DuckDB doesn't have. */
SELECT
  STRFTIME(hire_date, '%Y-%m') AS hire_month,
  COUNT(*) AS hires
FROM employees
GROUP BY
  STRFTIME(hire_date, '%Y-%m')
ORDER BY
  hire_month;
