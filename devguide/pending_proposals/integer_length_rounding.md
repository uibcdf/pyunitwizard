---
summary: Round exactly representable integer length arrays once.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/95
status: partial
opened: 2026-12-28
closed:
verification: reproduced
area: [pint, conversion]
guard: tests/pint/test_length_rounding.py::test_integer_length_arrays_round_once
normative:
blocked_by: []
supersedes: []
---

# Round exactly representable integer length arrays once

## What

An integer array containing 250 pm yielded 0.24999999999999994 nm while a
scalar yielded 0.25 nm. The difference changes a strict threshold in
[MolSysSketcher](https://git.uibcdf.org/MolI/molsyssketcher/issues/67).
The previous contract covered integer scalars and binary64 arrays.

## How

Use a private float64 output buffer for standard managed nm, angstrom and pm
conversions. Integer types up to 32 bits are exact. For wider types, inspect
the original extrema, then round-trip large values when needed. One unsafe
integer keeps the entire array on the native path. Keep context, registry,
other dtype and definition safeguards.

## Why

The same physical input should give the same boundary decision regardless
of its container. Callers retain control of strict or inclusive comparisons.
The record format and stored bytes are unchanged.

## Verification and acceptance

On Linux with Python 3.14 and Pint 0.25.3, 20 new cases failed initially.
The module now checks all nine unit pairs against rational reference values,
read-only strided inputs, policy preservation, empty arrays and large signed
and unsigned controls. The consumer must verify its own workflow before
retiring its workaround.

Run `python -B -m pytest --receptor=llm tests/pint/test_length_rounding.py::test_integer_length_arrays_round_once`.
Integration and candidate qualification remain pending.
