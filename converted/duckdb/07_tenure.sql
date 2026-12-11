/* Months employed and end of the six-month probation for active staff. */
/* Edge case: Hana was hired on 29 February. ADD_MONTHS keeps month ends */
/* as month ends, so her probation ends on 31 August, not the 29th. */
SELECT
  id,
  TRUNC(
    DATE_DIFF('MONTH', CAST(hire_date AS DATE), CAST(CAST('2026-12-01' AS DATE) AS DATE)) + CASE
      WHEN DAY(CAST(CAST('2026-12-01' AS DATE) AS DATE)) = DAY(LAST_DAY(CAST(CAST('2026-12-01' AS DATE) AS DATE)))
      AND DAY(CAST(hire_date AS DATE)) = DAY(LAST_DAY(CAST(hire_date AS DATE)))
      THEN 0
      ELSE (
        DAY(CAST(CAST('2026-12-01' AS DATE) AS DATE)) - DAY(CAST(hire_date AS DATE))
      ) / 31.0
    END
  ) AS months_employed,
  CASE
    WHEN LAST_DAY(hire_date) = hire_date
    THEN LAST_DAY(hire_date + INTERVAL 6 MONTH)
    ELSE hire_date + INTERVAL 6 MONTH
  END AS probation_end
FROM employees
WHERE
  status = 'A'
ORDER BY
  id;
