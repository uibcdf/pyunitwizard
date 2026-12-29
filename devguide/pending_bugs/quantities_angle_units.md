---
summary: Preserve radian and degree units when a quantities context declares an angular standard.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/113
status: active
opened: 2026-12-29
closed:
severity: medium
verification: reproduced
area: [forms, quantities]
guard:
normative:
blocked_by: []
supersedes: []
---

# Angular standards with quantities

## What

[MolSysMT](https://git.uibcdf.org/MolI/molsysmt/issues/26#issuecomment-22008)
reported that [0.29.7](https://git.uibcdf.org/MolI/pyunitwizard/src/tag/0.29.7)
refused bare radians and degrees. A quantities context with the standards
`["nm", "ps", "radian"]` failed on entry. The diagnostic suggested calories.
Measurements still converted back to their requested unit.

## How

The native simplification keeps the degree scale but drops the radian.
Pint retains the radian in its base unit. Comparing only dimensions and
scale would accept an ordinary ratio as a radian. Native equality also
considers one radian equal to one dimensionless unit.

## Why

Applications need to select an angular standard before reading coordinates.
An explicit angle must survive conversion without relabelling a ratio.

## Acceptance criteria

Reproduce with `python -B -m pytest --receptor=llm tests/quantities/ -k angle`.
On Linux with Python 3.14.10, Pint 0.25.3 and quantities 0.17.0 all 11 new
cases failed before the fix. Check both directions of the half turn,
bare and compound units, array conversion, ratios after a cached lookup,
and incompatible definitions. Keep the [scale checks](../solved_bugs/quantities_unit_scale.md).
