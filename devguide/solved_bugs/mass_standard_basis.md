---
summary: Keep a sufficient basis when selecting compound standards.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/96
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: high
verification: reproduced
area: [configure, standardization]
guard: tests/test_standardize.py::test_standardize_mass_uses_a_sufficient_basis_in_any_order
normative:
blocked_by: []
supersedes: []
---

# Keep a sufficient basis when selecting compound standards

## What

With metre, density and joule as standards, 1000 g failed in three of six
orders on Python 3.14 and Pint 0.25.3. Replacing joule with `kg/s` or `kg*m/s`
produced the same split.

## How

Extend the fundamental standards by linear independence once per policy.
Prefer simpler combinations and retain declaration order for equivalent
choices. The existing lookup still tries direct matches and fundamental units
first. It reuses the prepared matrices on the general path.

## Why

Density times volume provides mass. Fixing the misspelled dimension count
alone would still allow an arbitrary tie between density and mass flow.

## Verification and acceptance

All 18 orders must give 1 kg on the first and repeated lookups. Metres and
joules alone must fail. Explicit duplicate dimensions retain their first
standard. The new cases passed locally after the correction.

Run `python -B -m pytest --receptor=llm tests/test_standardize.py::test_standardize_mass_uses_a_sufficient_basis_in_any_order`.

## Source resolution on 2026-12-28

All 18 orders produce 1 kg on first use and repeat. The insufficient metre and
joule control still raises. The compound-only power case is tracked separately
in [#103](https://git.uibcdf.org/MolI/pyunitwizard/issues/103).

[Implementation](https://git.uibcdf.org/MolI/pyunitwizard/commit/972974453f95f733669984fc418e8a3c2c91b59b) integrated
on `main` at `b730bb8`. The [Linux validation record](../pending_proposals/local_ci_policy_receiving.md#manual-validation-on-2026-12-28-cst)
covers source and installed checks. Distribution qualification remains separate.
