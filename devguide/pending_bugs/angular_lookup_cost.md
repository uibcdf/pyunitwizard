---
summary: Select angular standards without rendering measurement arrays.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/116
status: active
opened: 2026-12-29
closed:
severity: medium
verification: measured
area: [performance, standardization]
guard:
normative:
blocked_by: []
supersedes: []
---

# Angular standard lookup cost

## What

Warm Pint degree lookups with standards `["nm", "ps", "radian"]`
went from about 15 µs in 0.29.7 to 212 µs for a scalar and 632 µs for
2,048 values in 96070b8. Millimetres remained near 15 µs.

## How

The compatibility check converted arrays to text on every lookup.
A trace with `np.arange(2048, dtype=float)` showed 15,281 characters.
Cache the policy choice with enough information to distinguish ratios
and angles, using the unit alone.

## Why

The work required to choose an output unit should be independent of the
number of measurements. Retain the [ratio guard](../solved_bugs/quantities_angle_units.md).

## Acceptance criteria

Guard against rendering measurement data and repeated selection. Compare
median CPU time per lookup across five warm batches of 40 scalar calls
or 5 array calls. Use local timings as evidence only.
