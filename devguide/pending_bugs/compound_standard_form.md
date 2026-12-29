---
summary: Honor the requested backend for a directly matched compound unit.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/104
status: open
opened: 2026-12-28
closed:
severity: medium
verification: reproduced
area: [standardization]
guard:
normative:
blocked_by: []
supersedes: []
---

# Backend selection for a compound standard

## What

With Pint and standards `["N", "m/s"]`, a bare `km/h` unit passed to
`standardize(..., to_form="pint")` produces the string `"m/s"`. The same
occurs in `get_standard_units(..., form="pint")`. A quantity of 1 km/h
converts correctly. Reproduced on `e26492d` and `b730bb8` with Python 3.14.10
and Pint 0.25.3.

## How

The direct compound match returns the configured spelling before backend
conversion. Resolve the requested unit form while preserving the original
spelling for explicit string requests.

## Why

Callers doing unit arithmetic expect a backend unit. Reparsing every result
in the caller duplicates the provider's unit construction work.

## Acceptance

Check both public functions with a bare unit before and after a cache hit.
Verify the Pint unit, explicit string output and quantity conversion.
