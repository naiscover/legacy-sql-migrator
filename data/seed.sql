-- Sample data standing in for the legacy Oracle tables.
-- Some rows exist only to trigger edge cases:
--   Farah (6): no last name and no salary yet
--   Gus (7):   no department, status 'L' (on leave)
--   Hana (8):  hired on 29 February
--   Legal (40): a department with nobody in it

CREATE TABLE departments (
    id       INTEGER PRIMARY KEY,
    name     VARCHAR NOT NULL,
    location VARCHAR
);

CREATE TABLE employees (
    id         INTEGER PRIMARY KEY,
    first_name VARCHAR NOT NULL,
    last_name  VARCHAR,
    dept_id    INTEGER,
    manager_id INTEGER,
    hire_date  DATE NOT NULL,
    salary     DECIMAL(10, 2),
    commission DECIMAL(10, 2),
    status     VARCHAR(1) NOT NULL
);

INSERT INTO departments VALUES
    (10, 'Engineering', 'Toronto'),
    (20, 'Sales',       'Montreal'),
    (30, 'Finance',     'Toronto'),
    (40, 'Legal',       'Ottawa');

INSERT INTO employees VALUES
    (1, 'Aiko',  'Tanaka', 10,   NULL, DATE '2019-03-15', 145000, NULL, 'A'),
    (2, 'Ben',   'Okafor', 10,   1,    DATE '2020-07-01', 98000,  NULL, 'A'),
    (3, 'Chloe', 'Martin', 20,   1,    DATE '2021-01-10', 72000,  8000, 'A'),
    (4, 'Dev',   'Patel',  20,   3,    DATE '2021-01-25', 65000,  5500, 'I'),
    (5, 'Elena', 'Rossi',  30,   1,    DATE '2022-11-03', 88000,  NULL, 'A'),
    (6, 'Farah', NULL,     10,   2,    DATE '2023-05-20', NULL,   NULL, 'A'),
    (7, 'Gus',   'Lee',    NULL, 1,    DATE '2024-02-14', 54000,  NULL, 'L'),
    (8, 'Hana',  'Kim',    10,   2,    DATE '2024-02-29', 91000,  NULL, 'A');
