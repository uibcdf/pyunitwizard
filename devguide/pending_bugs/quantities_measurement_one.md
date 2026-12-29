---
summary: Keep scalar one and single-element arrays as quantities in the quantities adapter.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/109
status: open
opened: 2026-12-28
closed:
severity: medium
verification: reproduced
area: [forms, quantities]
guard:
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
