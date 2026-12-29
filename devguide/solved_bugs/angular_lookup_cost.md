---
summary: Select angular standards without rendering measurement arrays.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/116
status: resolved
opened: 2026-12-29
closed: 2026-12-29
severity: medium
verification: measured
area: [performance, standardization]
guard: tests/test_angular_standards.py::test_lookup_uses_unit_metadata_without_rendering_or_reselecting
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
number of measurements. Retain the [ratio guard](quantities_angle_units.md).

## Acceptance criteria

Guard against rendering measurement data and repeated selection. Compare
median CPU time per lookup across five warm batches of 40 scalar calls
or 5 array calls. Use local timings as evidence only.

## Source resolution on 2026-12-29

[Correction](https://git.uibcdf.org/MolI/pyunitwizard/commit/dc7a808b8abbcabfc99936d59210d43346a12076) · [Candidate validation](https://git.uibcdf.org/MolI/pyunitwizard/issues/118)

Unit metadata now drives both selection and caching. The guard observes
conversion calls and rejects any attempt to repeat selection on a warm
lookup. Angle and ratio requests alternate. With the same local method,
Pint scalar degrees took 13.0 µs and 2,048 values took 13.4 µs. The
millimetre control took 13.6 µs. The guard uses behavior, avoiding a
machine-dependent timing threshold.

All 291 focused tests passed on Linux x86_64, Python 3.14.10 with Pint
0.25.3 and quantities 0.17.0. The release issue tracks the independent
installed checks and the full suite.
