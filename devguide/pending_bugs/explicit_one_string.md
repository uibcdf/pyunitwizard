---
summary: Keep an explicit magnitude of one when standardizing string measurements.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/117
status: active
opened: 2026-12-29
closed:
severity: high
verification: reproduced
area: [forms, string]
guard:
normative:
blocked_by: []
supersedes: []
---

# An explicit magnitude of one

## What

Under a rad/s policy, `puw.standardize("1 degree/s")` returned a bare
unit. It lost the magnitude of π/180. Four spellings failed with Pint
0.25.3 while the reciprocal and bare-unit controls passed.

## How

Parsers supply a coefficient of one for a bare unit. Inspect the original
text to distinguish a supplied coefficient. Use the same decision in the
string adapter and the public predicate.

## Why

A unit-only result silently drops the conversion factor. This was found
while checking [angular selection](angular_standard_selection.md).

## Acceptance criteria

Check the predicates, result type, numerical value and unit for integer,
decimal, scientific and compact input. Preserve `1/s` and `1 / second` as
reciprocal units.
