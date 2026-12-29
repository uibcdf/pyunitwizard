---
summary: Keep fractional powers when OpenMM, Astropy and OpenFF return units to Pint.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/108
status: open
opened: 2026-12-28
closed:
severity: medium
verification: reproduced
area: [forms, standardization]
guard:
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
