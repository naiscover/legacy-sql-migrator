-- Employee directory with readable status labels.
-- Edge case: Farah has no last name. Oracle treats NULL as '' when
-- concatenating, so her name is 'Farah ', not NULL.
SELECT id,
       first_name || ' ' || last_name AS full_name,
       DECODE(status, 'A', 'Active', 'I', 'Inactive', 'Other') AS status_label,
       NVL(commission, 0) AS commission
FROM employees
ORDER BY id
