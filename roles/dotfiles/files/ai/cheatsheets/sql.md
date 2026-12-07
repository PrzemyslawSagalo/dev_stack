# SQL & Relational Databases

Quick reference for relational join semantics and SQL clause evaluation order.

## Joins Summary

- **INNER JOIN:** Returns rows that have matching values in both tables.
- **LEFT (OUTER) JOIN:** Returns all rows from the left table and matched rows from the right table (`NULL` when unmatched).
- **RIGHT (OUTER) JOIN:** Returns all rows from the right table and matched rows from the left table (`NULL` when unmatched).
- **FULL (OUTER) JOIN:** Returns all rows when there is a match in either the left or right table.
- **CROSS JOIN:** Produces the Cartesian product of rows from both tables.

## Aggregation & Filtering

Logical SQL clause evaluation order:

1. `FROM` & `JOIN`
2. `WHERE` (row-level filtering before grouping)
3. `GROUP BY` (grouping and aggregation)
4. `HAVING` (group-level filtering after aggregation)
5. `SELECT` (projections and expressions)
6. `DISTINCT`
7. `ORDER BY`
8. `LIMIT` / `OFFSET`
