---
summary: Preserve angstrom and liter when translating Pint units into Physipy.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/107
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [forms, physipy]
guard: tests/physipy/test_convert_physipy.py::test_physipy_preserves_pint_unit_scale
normative:
blocked_by: []
supersedes: []
---

# Preserve angstrom and liter when translating Pint units into Physipy

## What

On [0b63c42](https://git.uibcdf.org/MolI/pyunitwizard/commit/0b63c42101c54f89053e1a23abdc1170012f35d3),
`puw.convert(puw.quantity(1.0, "angstrom", form="pint"), to_form="physipy")`
raises `NameError` for Å. With a litre it fails on the lower-case symbol l.
The nanometre control succeeds. Reproduced on Linux with Python 3.14.10,
Pint 0.25.3 and Physipy 0.2.8.

## How

Pint abbreviations were evaluated as Python expressions in the Physipy unit
dictionary. Look up the individual verified unit factors instead. Preserve
the angstrom scale and the native upper-case litre symbol. Use rational
exponents when translating a cube root so the symbolic dimension survives.

## Why

The missing unit names prevent the [redundant speed policy](redundant_length_standards.md)
and a [liter root](fractional_standard_powers.md) from working with Physipy.

## Acceptance criteria

Check SI values and round trips for bare units, scalars and arrays.
Verify derived policies with Physipy as the default. Unavailable factors
should have an explicit domain error. Keep the Physipy parser unsupported.

## Source resolution on 2026-12-28

[Correction](https://git.uibcdf.org/MolI/pyunitwizard/commit/fe0d214ea8d6309aaf5e0e9bf1db534cf8ae6c4e) · [Validation](../pending_proposals/local_ci_policy_receiving.md#derived-standards-and-adapter-validation)

The guard checks Physipy SI values and a return to the original Pint unit for
angstroms, litres, compound speeds and a named root. Scalars, arrays and bare
units passed. Companion tests cover Physipy as the active backend and the
explicit error for a missing factor.
