/* Number of hires per month. */
/* Edge case: TO_CHAR with an Oracle date format, which DuckDB doesn't have. */
SELECT
  TO_CHAR(hire_date, 'YYYY-MM') AS hire_month,
  COUNT(*) AS hires
FROM employees
GROUP BY
  TO_CHAR(hire_date, 'YYYY-MM')
ORDER BY
  hire_month;
