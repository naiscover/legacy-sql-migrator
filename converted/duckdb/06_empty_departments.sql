/* Departments with no employees. */
/* Edge cases: MINUS instead of EXCEPT, and a NULL dept_id (Gus) on the */
/* right-hand side. */
SELECT
  id
FROM departments
EXCEPT
SELECT
  dept_id
FROM employees;
