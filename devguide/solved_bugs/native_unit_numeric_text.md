---
summary: Preserve native units when a numeric field arrives as text.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/114
status: resolved
opened: 2026-12-29
closed: 2026-12-29
severity: high
verification: reproduced
area: [construction, quantities]
guard: tests/quantities/test_convert_quantities.py::test_numeric_text_with_native_unit_matches_numeric_value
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

## Source resolution on 2026-12-29

[Correction](https://git.uibcdf.org/MolI/pyunitwizard/commit/24bfcc13e7185e7d83e0e54c87cac72df844fc51) · [Candidate validation](https://git.uibcdf.org/MolI/pyunitwizard/issues/118)

The constructor now requests unit-only rendering. The eight cases all
passed. With both outputs, `"2"` paired with `pq.nm` returns two
nanometres. Kelvin, seconds and degrees also preserve the requested unit.

All 291 focused tests passed on Linux x86_64, Python 3.14.10 with Pint
0.25.3 and quantities 0.17.0. The release issue tracks the independent
installed checks and the full suite.
