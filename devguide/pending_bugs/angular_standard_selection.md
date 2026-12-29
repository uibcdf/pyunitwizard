---
summary: Preserve angular powers when selecting and replacing standard units.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/115
status: active
opened: 2026-12-29
closed:
severity: high
verification: reproduced
area: [configuration, standardization]
guard:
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
