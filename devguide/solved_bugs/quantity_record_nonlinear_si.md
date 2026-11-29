---
summary: Reject nonlinear SI descriptors in QuantityRecord.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/90
status: resolved
opened: 2026-11-29
closed: 2026-11-29
severity: high
verification: reproduced
area: [records, interoperability]
guard: tests/test_record_unit_domain.py
normative:
blocked_by: []
supersedes: []
---

# Nonlinear SI descriptors in QuantityRecord

## What

PyUnitWizard 0.29.5 could seal a logarithmic quantity and accept the record
on read. For 20 decibels it described a magnitude of approximately 6.17851
in SI terms. Pint's conversion to a dimensionless ratio returned 100. The
affine control of 20 degrees Celsius returned 293.15 kelvin on both paths.

## How

The codec computes its SI scale and offset using the native conversion of
one and zero. It now requires each component unit to have a multiplicative
or offset converter in its Pint registry before computing those coefficients.
Homogeneous, tagged and bundled writers and readers share this descriptor
path. Metadata-only and typed-array readers apply the same unit check.

Conversion into a computing quantity validates the requested target's
dimensionality using Pint. This keeps explicit conversion of a verified
linear ratio to decibels available. Conversion in the other direction can be
requested at construction with an explicit representable storage unit.

## Why

The SI descriptor is part of the sealed physical contract. A valid seal
cannot make an affine approximation to a logarithmic unit physically valid.
An older nonlinear descriptor must be rejected by the current verifier.
The user guide documents recovery with the isolated 0.29.5 Pint-backed
reader followed by explicit conversion and resealing.

## Verification

The selected guard first reproduced the acceptance bug, then exercised
rejection by all three writers and all record readers using a frozen legacy
fixture. It also checks that explicit conversion preserves the correct
physical value in both directions. The published qrec vectors are still
verified and reproduced byte for byte by the existing tests.
The old 0.29.5 source reader recovered the homogeneous, tagged and bundle
fixtures by conversion to a linear ratio. The current reader verified all
three resealed records and recovered 100 from each.

Focused regression runs passed on Linux/Python 3.14 with Pint 0.26.2 and
the declared floor, Pint 0.25. The wider selection with 0.26.2 exercised
record extensions, measurement, dialect, storage and reporting tests.
Zarr and PyArrow cases were skipped because those providers were absent.
The local CI transition and its pending hosted checks stay tracked in
[issue 5](https://git.uibcdf.org/MolI/pyunitwizard/issues/5).

The homogeneous wire description and Python host example inform the separate
[browser-reader decision](https://git.uibcdf.org/MolI/pyunitwizard/issues/82).
