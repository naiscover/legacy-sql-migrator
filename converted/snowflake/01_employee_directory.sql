/* Employee directory with readable status labels. */
/* Edge case: Farah has no last name. Oracle treats NULL as '' when */
/* concatenating, so her name is 'Farah ', not NULL. */
SELECT
  id,
  COALESCE(first_name, '') || ' ' || COALESCE(last_name, '') AS full_name,
  DECODE(status, 'A', 'Active', 'I', 'Inactive', 'Other') AS status_label,
  COALESCE(commission, 0) AS commission
FROM employees
ORDER BY
  id;
