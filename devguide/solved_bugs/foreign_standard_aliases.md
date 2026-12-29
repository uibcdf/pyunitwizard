---
summary: Verify foreign unit definitions before accepting canonical quantities.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/98
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: critical
verification: reproduced
area: [api, pint]
guard: tests/pint/test_foreign_registry.py::test_foreign_alias_cannot_pass_canonical_dimension_validation
normative:
blocked_by: []
supersedes: []
---

# Verify foreign unit definitions before accepting canonical quantities

## What

With local standards `A` and `nm`, a foreign registry aliasing `A` to
angstrom let a length satisfy a current requirement in `ensure_quantity`.
`standardize` returned the original angstrom quantity. Both failures were
reproduced on Linux with Python 3.14 and Pint 0.25.3.

## How

Restrict the canonical shortcut to the managed registry. For other registries,
check the actual dimensions and let conversion verify the destination definition.
`has_unit` still interprets a string in the source registry.

## Why

An alias match alone cannot establish physical meaning across registries.
This silent acceptance can affect downstream checks even on a cold cache.

## Verification and acceptance

The guard requires `ArgumentError` for the current request, 0.3 nm for
3 angstrom and object identity for the resulting canonical value. The adjacent
scale test requires both public operations to reject a redefined nanometre.

Run `python -B -m pytest --receptor=llm tests/pint/test_foreign_registry.py::test_foreign_alias_cannot_pass_canonical_dimension_validation`.

## Source resolution on 2026-12-28

A foreign angstrom can no longer pass as an ampere. The guard checks
rejection, conversion to 0.3 nm for a length, and reuse of the managed result.

[Implementation](https://git.uibcdf.org/MolI/pyunitwizard/commit/4f79b4ed7c79cc7ddea053db137d652fc9c000dd) integrated
on `main` at `b730bb8`. The [Linux validation record](../pending_proposals/local_ci_policy_receiving.md#manual-validation-on-2026-12-28-cst)
covers source and installed checks. Distribution qualification remains separate.
