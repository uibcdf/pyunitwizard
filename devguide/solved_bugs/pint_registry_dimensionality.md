---
summary: Isolate dimensionality lookups across Pint registries.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/94
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: high
verification: reproduced
area: [api, pint]
guard: tests/pint/test_foreign_registry.py::test_dimensionality_is_independent_of_registry_and_lookup_order
normative:
blocked_by: []
supersedes: []
---

# Isolate dimensionality lookups across Pint registries

## What

Looking up coulomb in a second registry raised `ValueError` after a lookup
in the first registry. A subsequent managed lookup also failed. See the
[MolSysMT replay](https://git.uibcdf.org/MolI/molsysmt/issues/764).

## How

Pint can hash two units identically and reject their comparison. Inspect
foreign units directly, leaving the cache to managed units. A text-only key
would conflate same-name definitions with different dimensions.

## Why

A previous caller must not determine whether a later dimension check works.
Keeping foreign objects outside this cache also avoids retaining them here.

## Verification and acceptance

On Linux with Python 3.14 and Pint 0.25.3 the regression failed on the
original implementation. It must pass for quantities, bare units, different
lookup orders and a custom name denoting length or time in separate registries.

Run `python -B -m pytest --receptor=llm tests/pint/test_foreign_registry.py::test_dimensionality_is_independent_of_registry_and_lookup_order`.

## Source resolution on 2026-12-28

Alternating external and managed registries preserves charge dimensions, even
for a bare unit. The custom-unit control keeps length and time distinct.

[Implementation](https://git.uibcdf.org/MolI/pyunitwizard/commit/4f79b4ed7c79cc7ddea053db137d652fc9c000dd) integrated
on `main` at `b730bb8`. The [Linux validation record](../pending_proposals/local_ci_policy_receiving.md#manual-validation-on-2026-12-28-cst)
covers source and installed checks. Distribution qualification remains separate.
