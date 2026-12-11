/* Headcount per department, including empty departments. */
/* Edge case: the old (+) outer join syntax. Converted as an inner join, */
/* Legal (no employees) would silently disappear. */
SELECT
  d.name AS department,
  COUNT(e.id) AS headcount
FROM departments AS d
LEFT JOIN employees AS e
  ON d.id = e.dept_id
GROUP BY
  d.name
ORDER BY
  d.name;
