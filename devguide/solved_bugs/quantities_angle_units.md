---
summary: Preserve radian and degree units when a quantities context declares an angular standard.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/113
status: resolved
opened: 2026-12-29
closed: 2026-12-29
severity: medium
verification: reproduced
area: [forms, quantities]
guard: tests/quantities/test_convert_quantities.py::test_quantities_angle_context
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
On Linux with Python 3.14.10, Pint 0.25.3 and quantities 0.17.0 all 11 initial
cases failed before the fix. Check both directions of the half turn,
bare and compound units, array conversion, ratios after a cached lookup,
and incompatible definitions. Keep the [scale checks](quantities_unit_scale.md).

## Source resolution on 2026-12-29

[63994f6](https://git.uibcdf.org/MolI/pyunitwizard/commit/63994f6d81157e9ab9d21edeefb18402f84c938b)
restores explicit angular powers after native simplification. The simplified
magnitude already carries the scale. The adapter still requires a match in
both Pint base units and magnitude. Exact unit checks compare native factors.
For dimensionless inputs the standard selector checks compatibility on
each lookup because the same exponent vector can describe a ratio and an
angle. The diagnostic now recommends checking the requested unit scale.

The guard enters the reported context, standardizes native units and
converts 180 degrees to π radians and back. The [angle tests](../../tests/quantities/test_convert_quantities.py)
also cover aliases, angular rates, solid angles, both standard declaration
orders and conflicting definitions. The [configuration example](../../docs/content/user/configuration.md)
shows how to declare both angle and ratio standards.

## Validation

Ixtlilton, 29 December 2026, 16:41–16:47 CDMX. Linux x86_64, CPython
3.14.10 and quantities 0.17.0. The full source run used the MolI development
environment with temporary providers. The private wheel was built offline
from a clean clone of the same commit. Imports and version were checked
outside the source tree. The installation tests used the same 186 cases
in each profile.

| Run | Pint | Passed | Skipped | Failed |
| --- | --- | ---: | ---: | ---: |
| Full source with OpenFF | 0.25.3 | 1,569 | 1 | 0 |
| Installed wheel with OpenFF | 0.25.3 | 186 | 0 | 0 |
| First wheel run with incompatible OpenFF | 0.26.2 | 184 | 0 | 2 |
| Isolated wheel without OpenFF | 0.26.2 | 184 | 2 | 0 |

Strict JSON excludes NaN and the separate rejection test passed. OpenFF
0.4.0 requires Pint below 0.26. Both OpenFF cases passed on 0.25.3.
The isolated environment passed `pip check`. The shared environment still
lacks `openff-forcefields`, `openff-nagl` and `openff-nagl-models` required
by OpenFF Toolkit. All 21 angle cases passed on
each run. Both Pint versions passed a 10,001-element degree round trip
and the configuration example. Strict Sphinx HTML passed. Source coverage
was 93.64% of lines and 87.89% of branches.

Private wheel `pyunitwizard-0.29.7+1.g63994f6-py3-none-any.whl`, SHA-256
`d6c3551bb4c5d9de10ac65bebef97adbbe2262475b925133749c832228af01ad`.
The [common tag](https://git.uibcdf.org/MolI/pyunitwizard/issues/111)
predates this fix. No package was published. [MolSysSuite #160](https://git.uibcdf.org/MolI/MolSysSuite/issues/160)
tracks client adoption.
