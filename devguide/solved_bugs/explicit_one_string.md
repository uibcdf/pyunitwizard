---
summary: Keep an explicit magnitude of one when standardizing string measurements.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/117
status: resolved
opened: 2026-12-29
closed: 2026-12-29
severity: high
verification: reproduced
area: [forms, string]
guard: tests/forms/test_api_string.py::test_explicit_one_standardizes_as_a_measurement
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

## Source resolution on 2026-12-29

[Correction](https://git.uibcdf.org/MolI/pyunitwizard/commit/071f14c22706cc5fd20c4f2b530474aac4680b20) · [Candidate validation](https://git.uibcdf.org/MolI/pyunitwizard/issues/118)

The string predicate now distinguishes a leading coefficient from a
reciprocal unit. Four written forms of one degree per second standardize
to a quantity of π/180 rad/s. Three reciprocal and bare-unit controls pass.

All 291 focused tests passed on Linux x86_64, Python 3.14.10 with Pint
0.25.3 and quantities 0.17.0. The release issue tracks the independent
installed checks and the full suite.
