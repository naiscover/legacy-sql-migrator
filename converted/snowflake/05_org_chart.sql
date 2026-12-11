/* Reporting structure, top of the company first. */
/* Edge case: Oracle's hierarchical CONNECT BY query with LEVEL. */
SELECT
  id,
  first_name,
  LEVEL AS depth
FROM employees
START WITH manager_id IS NULL
CONNECT BY PRIOR id = manager_id
ORDER BY
  depth,
  id;
