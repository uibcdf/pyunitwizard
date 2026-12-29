---
summary: Keep fractional powers when OpenMM, Astropy and OpenFF return units to Pint.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/108
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [forms, standardization]
guard: tests/test_standardize.py::test_fractional_standard_returns_to_pint_with_its_original_dimension
normative:
blocked_by: []
supersedes: []
---

# Keep fractional powers when OpenMM, Astropy and OpenFF return units to Pint

## What

With Pint 0.25.3, OpenMM 8.6.1, Astropy 8.0.3 and OpenFF Units 0.4.0,
returning the cube root of a litre to Pint lost its original dimension or
raised an exception. The unyt control passed. Run each backend from the
[issue](https://git.uibcdf.org/MolI/pyunitwizard/issues/108) independently on Linux with Python 3.14.

## How

OpenMM displays 1/3 as 0.333333. Astropy writes a rational suffix that
Pint reads as a scale. OpenFF goes through the Pint registry verifier
which also used display text. Transfer the powers from the component units
and retain full precision in the name presented to the receiving registry.

## Why

An application receiving a valid [fractional standard](fractional_standard_powers.md)
must be able to return it to Pint for subsequent arithmetic.

## Acceptance criteria

Check length and speed using litres and seconds, including bare units,
scalars and arrays. Preserve foreign registry verification, the OpenMM
molar-mass policy and the Astropy calorie checks.

## Source resolution on 2026-12-28

[Correction](https://git.uibcdf.org/MolI/pyunitwizard/commit/9f01f88c18609ff9db44472817df9a706e6b97b5) · [Validation](../pending_proposals/local_ci_policy_receiving.md#derived-standards-and-adapter-validation)

OpenMM, Astropy and OpenFF now preserve fractional powers when returning units
and quantities to Pint. The guard checks length and speed, both directions for
bare units and restored scalar and array values. The unyt control still passes.
The isolated Pint profile omits OpenFF, which ran with Pint 0.25.3.
