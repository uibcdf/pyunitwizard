---
summary: Preserve unit scale when constructing quantities objects from values and units.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/110
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: high
verification: reproduced
area: [forms, quantities]
guard: tests/quantities/test_convert_quantities.py::test_quantities_separate_values_and_units_preserve_scale
normative:
blocked_by: []
supersedes: []
---

# Preserve unit scale when constructing quantities objects from values and units

## What

On [0b63c42](https://git.uibcdf.org/MolI/pyunitwizard/commit/0b63c42101c54f89053e1a23abdc1170012f35d3),
`puw.quantity(2.0, "nm", form="quantities")` represented 2 m. Converting to
Pint nanometres gave about two billion. The corresponding litre input
returned 2000 litres. Metres passed. Reproduced with Python 3.14.10,
quantities 0.17.0 and Pint 0.25.3.

## How

The conversion to base units applied a factor to the magnitude before the
constructor extracted just the SI unit for reuse with the original value.
Keep the factor and magnitude together during translation. Verify the
dimensions and scale of a native target before returning a bare unit.

## Why

A physically incorrect value can pass a dimension check. This affects
non-unit magnitudes independently of the [measurement of one](quantities_measurement_one.md).
Users of previous revisions should verify affected values against their
original unit declarations.

## Acceptance criteria

Compare SI values independently and convert back to the declared units.
Include scalar and array inputs in nm, angstrom, litre, nm/ps, nm³ and
kcal/mol. Preserve explicit unit identity when available. Refuse bare
units that would lose their scale.

## Source resolution on 2026-12-28

[Correction](https://git.uibcdf.org/MolI/pyunitwizard/commit/c05ead93927e47cc000233b1d4e41f2f565a223a) · [Validation](../pending_proposals/local_ci_policy_receiving.md#derived-standards-and-adapter-validation)

Both string and Pint unit inputs preserve SI magnitudes across all six cases,
checked independently before conversion back to the original unit. Two
nanometres now represent 2 × 10⁻⁹ m. When a native unit is unavailable, the
measurement carries the scale in SI and a bare unit request fails explicitly.
Historical values still require comparison with original inputs.
