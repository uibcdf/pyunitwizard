---
summary: Preserve angular powers when selecting and replacing standard units.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/115
status: resolved
opened: 2026-12-29
closed: 2026-12-29
severity: high
verification: reproduced
area: [configuration, standardization]
guard: tests/test_angular_standards.py::test_angular_standards_preserve_explicit_powers
normative:
blocked_by: []
supersedes: []
---

# Angle-aware standard selection

## What

With `["Hz", "rad/s"]`, 180 degrees per second became π Hz. Reversing the
list turned 1 Hz into 1 rad/s. A stiffness could lose its inverse square
radians and a ratio could become an angle. Reproduced on 96070b8 using
Pint 0.25.3 and quantities 0.17.0 for rates, and Pint for ratios.

## How

Keep the public SI dimensionality and use the angular power when choosing
a standard. Distinguish a missing angle exponent in a dimensionality-only
request from an observed ratio. Preserve explicit conversion targets.

## Why

A common dimension vector can describe a frequency or an angular rate.
The application owns any convention relating cycles to angular displacement.

## Acceptance criteria

Test both declaration orders, alternating lookups, incremental replacement,
derived units, mismatched policies and explicit conversions. Keep first
declaration priority for equivalent standards.

## Source resolution on 2026-12-29

[Correction](https://git.uibcdf.org/MolI/pyunitwizard/commit/dc7a808b8abbcabfc99936d59210d43346a12076) · [Candidate validation](https://git.uibcdf.org/MolI/pyunitwizard/issues/118)

The lookup now keeps the native radian exponent alongside the SI mapping.
An extra equation in angular policies preserves factors in derived units.
The guard exercises frequency, angular velocity, energy, stiffness, ratio,
plane angle and solid angle in both orders with Pint and quantities.
The same module covers the other native backends, foreign registries,
validated inputs, nested policies and explicit targets. Explicit conversion
remains a backend operation. No universal conversion between cycles and
angular displacement is assumed.

All 291 focused tests passed on Linux x86_64, Python 3.14.10 with Pint
0.25.3 and quantities 0.17.0. The release issue tracks the independent
installed checks and the full suite.

## Installed check correction on 2026-12-29

The first private wheel from `52efe06` retained the correct magnitude
and angular power, but the full MolSysMT policy selected dalton·nm²
per mole, ps² and radian² for angular stiffness. An independent basis
had displaced the requested kJ/mol. The selector now prefers an exact
angular declaration, then a matching named standard combined with the
declared plane angle. The extended
`test_derive_angular_power_instead_of_discarding_it` covers both the
minimal and redundant policies. The first wheel was never distributed.
