---
summary: Keep scalar one and single-element arrays as quantities in the quantities adapter.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/109
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [forms, quantities]
guard: tests/quantities/test_convert_quantities.py::test_quantities_magnitude_one_is_a_measurement
normative:
blocked_by: []
supersedes: []
---

# Keep scalar one and single-element arrays as quantities in the quantities adapter

## What

With quantities 0.17.0, NumPy 2.5.5 and Pint 0.25.3, converting
`1.0 * pq.m` to Pint centimetres selected a unit with no magnitude.
A vector with one value raised `TypeError` during scalar conversion.

## How

The adapter inferred unit identity from the magnitude. Recognize native
unit objects and mark explicit unit extractions on the fresh object
returned by quantities. Measurements retain their shape and value.

## Why

The same physical conversion must work for any magnitude. This affects
measurements passed back from the [derived speed](redundant_length_standards.md)
workflow even when the unit is already the requested standard.

## Acceptance criteria

Check 100 cm for 1 m, an adjacent float, one-element arrays and
compound speeds. A bare native unit and an explicitly extracted unit
must remain usable as units without changing the caller's measurement.

## Source resolution on 2026-12-28

[Correction](https://git.uibcdf.org/MolI/pyunitwizard/commit/48bd610b322dc41faf4374dd0f93f4390dcb4ae1) · [Validation](../pending_proposals/local_ci_policy_receiving.md#derived-standards-and-adapter-validation)

A measurement of one metre now yields 100 cm without losing the scalar or array
shape. The guard exercises the adjacent float and single-element arrays. An
explicit extraction leaves the source unchanged. Use PyUnitWizard's unit
constructor for a bare compound unit.
