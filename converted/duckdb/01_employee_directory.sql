/* Employee directory with readable status labels. */
/* Edge case: Farah has no last name. Oracle treats NULL as '' when */
/* concatenating, so her name is 'Farah ', not NULL. */
SELECT
  id,
  COALESCE(first_name, '') || ' ' || COALESCE(last_name, '') AS full_name,
  CASE
    WHEN status = 'A'
    THEN 'Active'
    WHEN status = 'I'
    THEN 'Inactive'
    ELSE 'Other'
  END AS status_label,
  COALESCE(commission, 0) AS commission
FROM employees
ORDER BY
  id;
