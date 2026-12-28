---
summary: Preserve active standard units after invalid entries.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/99
status: partial
opened: 2026-12-28
closed:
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
Integration and candidate qualification remain pending.
