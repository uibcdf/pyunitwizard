---
summary: Redundant length standards can prevent speed standardization.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/105
status: open
opened: 2026-12-28
closed:
severity: medium
verification: reproduced
area: [configure, standardization]
guard:
normative:
blocked_by: []
supersedes: []
---

# Redundant length standards can prevent speed standardization

## What

On [f952aba](https://git.uibcdf.org/MolI/pyunitwizard/commit/f952abae7f379d62cedbe21b48c4cb0607716f6c)
with Python 3.14.10, Pint 0.25.3 and NumPy 2.5.5, the following call raised
`NoStandardsError` in all 24 orders of the four standards.

```python
import pyunitwizard as puw

with puw.context(default_form="pint", default_parser="pint",
                 standard_units=["nm", "angstrom", "pm", "ps"]):
    print(puw.standardize(puw.quantity(1.0, "nm/ps")))
```

With just nm and ps the result was 1 nm/ps. Adding angstrom alone yielded
a physically equivalent but unexpected square root of nm times angstrom
per ps. Replacing angstrom and pm with `nm**2` and `nm**3` also failed
in all 24 orders.

## How

The [configuration code](../../pyunitwizard/configure/configure.py)
retains all single-axis rows in the matrices, even when they are linearly
dependent. For three length units the least-squares solution divides the
length exponent equally between them. Rounding three thirds to four decimal
places leaves a dimensional residual of about 0.0001.

## Why

Adding a redundant length should preserve the ability to derive speed.
[Preserving thirds](fractional_standard_powers.md) alone would still mix
length scales. Consider selecting independent rows once during configuration
and retaining all direct declarations for lookup.

## Acceptance criteria

- Check both standard lists across permutations, first use and repeated use.
- For equivalent lengths, prefer the first declared length and check the
  converted magnitude, including 10 angstrom/ps for 1 nm/ps.
- Preserve direct area and volume requests and the existing mass and power
  cases. A policy with length alone must still reject speed.
