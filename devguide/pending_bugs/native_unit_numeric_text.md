---
summary: Preserve native units when a numeric field arrives as text.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/114
status: active
opened: 2026-12-29
closed:
severity: high
verification: reproduced
area: [construction, quantities]
guard:
normative:
blocked_by: []
supersedes: []
---

# Native units with numeric text

## What

On 0.29.7 and 96070b8, `puw.quantity("2", pq.nm)` produced an area
with both Pint and quantities. Using a float produced a length.
The kelvin case raised `UndefinedUnitError`.

## How

The display of a native measurement includes the symbol and the long name.
Parsing both names multiplies two units. Request a unit-only rendering
before combining it with the text.

## Why

Text fields are common in imported measurements. Check existing values
against the original fields. Correcting the parser cannot recover stored data.

## Acceptance criteria

For nm, s, K and degrees, compare the unit, form and magnitude against the
numeric constructor. All eight cases failed before the change on Python
3.14.10, Pint 0.25.3 and quantities 0.17.0.
