/* Months employed and end of the six-month probation for active staff. */
/* Edge case: Hana was hired on 29 February. ADD_MONTHS keeps month ends */
/* as month ends, so her probation ends on 31 August, not the 29th. */
SELECT
  id,
  TRUNC(MONTHS_BETWEEN(CAST('2026-12-01' AS DATE), hire_date)) AS months_employed,
  ADD_MONTHS(hire_date, 6) AS probation_end
FROM employees
WHERE
  status = 'A'
ORDER BY
  id;
