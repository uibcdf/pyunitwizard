---
summary: Rounding fractional powers rejects length derived from volume.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/106
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [standardization]
guard: tests/test_standardize.py::test_derive_length_from_powered_standards
normative:
blocked_by: []
supersedes: []
---

# Rounding fractional powers rejects length derived from volume

## What

On [f952aba](https://git.uibcdf.org/MolI/pyunitwizard/commit/f952abae7f379d62cedbe21b48c4cb0607716f6c)
with Python 3.14.10, Pint 0.25.3 and NumPy 2.5.5, explicit conversion returned
1 nm and standardization raised `NoStandardsError`.

```python
import pyunitwizard as puw

with puw.context(default_form="pint", default_parser="pint", standard_units=["nm**3"]):
    length = puw.quantity(1.0, "nm")
    print(puw.convert(length, to_unit=puw.unit("nm**3") ** (1 / 3)))
    print(puw.standardize(length))
```

## How

The [solver](../../pyunitwizard/api/standardization.py) rounds the solution
to four decimals before reconstructing the target dimensions. For a cubic
unit the coefficient 1/3 satisfies the length equation. Rounding it to
0.3333 changes the residual from zero to about 0.0001. A single row already
exhibits this failure independently of [redundant standards](redundant_length_standards.md).

## Why

Both orders of kg and kg/m³ yield volume correctly and fail for length.
The square root of nm² already works. Preserve the precision of valid
fractional coefficients while removing numerical noise near integers.
A looser tolerance alone could accept units with the wrong dimensions.

## Acceptance criteria

- Derive length from cubic nanometres and from both orders of mass and
  density. Check quantity, bare unit and dimension-only requests.
- Check physical scale with 1000 pm expressed as 1 nm, including a cache hit.
- Keep square roots and integer powers working. Reject a request for time
  with only a volume standard.

## Source resolution on 2026-12-28

[Correction](https://git.uibcdf.org/MolI/pyunitwizard/commit/620b8c8525504659cc0374ca0c9298cb785ca63f) · [Validation](../pending_proposals/local_ci_policy_receiving.md#derived-standards-and-adapter-validation)

Length now follows from nm³ or either order of mass and density. The guard
checks units and values across repeated calls and rejects time with that basis.
Additional cases cover a named litre root, arrays, string precision, near
matches and changes of backend. A [Pint 0.26.2
follow-up](https://git.uibcdf.org/MolI/pyunitwizard/commit/8d8d5e9fb11cb93ffe1ed536bcf781777c972047)
separates a scalar from a parenthesized root with an explicit multiplication
sign.
