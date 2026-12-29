---
summary: Honor the requested backend for a directly matched compound unit.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/104
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [standardization]
guard: tests/test_standardize.py::test_direct_compound_standard_honors_the_requested_form
normative:
blocked_by: []
supersedes: []
---

# Backend selection for a compound standard

## What

With Pint and standards `["N", "m/s"]`, a bare `km/h` unit passed to
`standardize(..., to_form="pint")` produces the string `"m/s"`. The same
occurs in `get_standard_units(..., form="pint")`. A quantity of 1 km/h
converts correctly. Reproduced on `e26492d` and `b730bb8` with Python 3.14.10
and Pint 0.25.3.

## How

The direct compound match returned the configured spelling before backend
conversion. The cache now stores the policy choice. The caller's requested
form determines how to represent the result on every lookup.

## Why

Callers doing unit arithmetic expect a backend unit. Reparsing every result
in the caller duplicates the provider's unit construction work.

## Source resolution on 2026-12-28

[The correction](https://git.uibcdf.org/MolI/pyunitwizard/commit/8b02b1683a94b3558cebb0a292fd476e58542290)
passed all six previously failing cases. The guard alternates Pint, OpenMM,
unyt and string requests through both public functions, starting with each
form in turn. It also checks quantity conversion and the first declaration
when the form is omitted. Companion tests cover a native OpenMM declaration
and switching policies inside nested contexts.

The [timings](../pending_proposals/local_ci_policy_receiving.md#compound-unit-follow-up)
compare repeated calls against the original direct-match scan.
