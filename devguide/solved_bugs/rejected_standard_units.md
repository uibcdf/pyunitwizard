---
summary: Preserve active standard units after invalid entries.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/99
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: high
verification: reproduced
area: [configure]
guard: tests/test_configure.py::test_invalid_standard_entry_preserves_active_policy
normative:
blocked_by: []
supersedes: []
---

# Preserve active standard units after invalid entries

## What

On Python 3.14 with Pint 0.25.3, replacing `nm, ps` with `m` and an unknown
unit raised `UndefinedUnitError` while changing the provenance and some
standards. Speed still used the old cached basis.

## How

Prepare parsed units, dimensional maps, canonical entries and both matrices
locally. Replace the policy only after successful preparation. Successfully
loaded backend modules remain available as in an ordinary context.

## Why

Handling a rejected configuration must leave subsequent quantities governed
by one consistent policy. The earlier [container fix](https://git.uibcdf.org/MolI/pyunitwizard/issues/38)
covered input types only.

## Verification and acceptance

The original setter failed four cases. Both setters must now preserve the
report, matrix and lookup cache for cold and warm policies with an invalid
first or later entry. The eight combinations passed locally.

Run `python -B -m pytest --receptor=llm tests/test_configure.py::test_invalid_standard_entry_preserves_active_policy`.

## Source resolution on 2026-12-28

Both setters preserve the active report, lookup cache and matrix after an
invalid entry. All eight combinations of setter, input order and cache state
passed.

[Implementation](https://git.uibcdf.org/MolI/pyunitwizard/commit/972974453f95f733669984fc418e8a3c2c91b59b) integrated
on `main` at `b730bb8`. The [Linux validation record](../pending_proposals/local_ci_policy_receiving.md#manual-validation-on-2026-12-28-cst)
covers source and installed checks. Distribution qualification remains separate.
