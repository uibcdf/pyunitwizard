---
summary: Derive power from force and speed without a fundamental standard.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/103
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [standardization]
guard: tests/test_standardize.py::test_standardize_power_from_compound_standards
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

For a target with multiple dimensions, `get_standard_units` stopped when the
fundamental table was empty. The corrected lookup tries the prepared basis
after direct matches and any smaller, sufficient fundamental system.

## Why

Force times speed already gives power. Adding an unrelated length standard
changes the outcome on `b730bb8`. An explicit conversion is a workaround.

## Source resolution on 2026-12-28

[The correction](https://git.uibcdf.org/MolI/pyunitwizard/commit/a1742ea79e43dc2ccdcf922fece4c77b57e5b4d9)
passed the two previously failing orders. The guard checks 1 kW converts
to 1000 N·m/s on first and repeated use, and checks the dimension-only
lookup. Force alone still cannot supply power. A second regression verifies
that a failed lookup solves identical matrices only once. The
[mass permutation checks](mass_standard_basis.md) still pass.
