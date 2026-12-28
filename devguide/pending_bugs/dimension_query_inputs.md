---
summary: Keep caller-owned dimension specifications unchanged.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/100
status: partial
opened: 2026-12-28
closed:
severity: medium
verification: reproduced
area: [api, validation]
guard: tests/test_ensure_quantity.py::test_dimension_queries_preserve_the_callers_mapping
normative:
blocked_by: []
supersedes: []
---

# Keep caller-owned dimension specifications unchanged

## What

A sparse length dictionary gained six zero exponents on a general validation
or standards query. The canonical shortcut left the same input unchanged.

## How

Overlay missing exponents during comparison and read default values during
lookup. Preserve unknown keys in the comparison. Both inputs stay read-only.

## Why

A caller can reuse the same sparse specification between queries without
its contents depending on a cache hit, quantity form or validation outcome.

## Verification and acceptance

The original implementation failed three focused tests. The guard covers
quantity and unit inputs, both standard and converted lengths, and a time
rejected as a length. The adjacent lookup guard covers cache misses and hits.

Run `python -B -m pytest --receptor=llm tests/test_ensure_quantity.py::test_dimension_queries_preserve_the_callers_mapping`.
Integration and candidate qualification remain pending.
