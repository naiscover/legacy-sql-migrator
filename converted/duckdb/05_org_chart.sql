/* Reporting structure, top of the company first. */
/* Edge case: Oracle's hierarchical CONNECT BY query with LEVEL. */
WITH RECURSIVE _rootcte AS (
  SELECT
    *,
    1 AS level
  FROM employees
  WHERE
    manager_id IS NULL
  UNION ALL
  SELECT
    _child_row.*,
    _parent_row.level + 1 AS level
  FROM employees AS _child_row
  JOIN _rootcte AS _parent_row
    ON _parent_row.id = _child_row.manager_id
)
SELECT
  id,
  first_name,
  LEVEL AS depth
FROM _rootcte
ORDER BY
  depth,
  id;
