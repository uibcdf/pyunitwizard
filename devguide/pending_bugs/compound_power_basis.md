---
summary: Derive power from force and speed without a fundamental standard.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/103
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

# Power from compound standards

## What

With Pint and standards `["N", "m/s"]`, standardizing 1 W raises
`NoStandardsError`. An explicit conversion to `N*m/s` gives 1. Reproduced on
`e26492d` and `b730bb8` with Python 3.14.10 and Pint 0.25.3.

## How

For a target with multiple dimensions, `get_standard_units` stops when the
fundamental table is empty. Try the prepared compound basis before giving up.
Retain the preference for exact matches and fundamental units when available.

## Why

Force times speed already gives power. Adding an unrelated length standard
changes the outcome on `b730bb8`. An explicit conversion is a workaround.

## Acceptance

Verify both orders and repeated calls. Keep the insufficient-basis refusal
and the [mass permutation checks](../solved_bugs/mass_standard_basis.md).
