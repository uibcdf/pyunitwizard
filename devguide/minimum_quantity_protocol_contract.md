# Minimum Quantity Protocol Contract (Pre-1.0)

This document defines the minimum interoperability contract that PyUnitWizard
guarantees before `1.0.0`.

## Purpose

Provide a stable, backend-agnostic baseline so integrators can rely on core
quantity behavior without depending on backend internals.

## Mandatory capabilities

A quantity handled by PyUnitWizard must support, through public API:

1. Value extraction
- `get_value(quantity_like, ...)`

2. Unit extraction
- `get_unit(quantity_like, ...)`

3. Dimensional compatibility checks
- `are_compatible(a, b)`
- `check(quantity_like, dimensionality=...)`

4. Unit conversion
- `convert(quantity_like, to_unit=..., ...)`

5. Backend form introspection
- `get_form(quantity_like)`

## Behavioral guarantees

1. Determinism
- Given the same configuration (`libraries`, default parser/form, standard
  units), results are deterministic.

2. Explicit failure
- Incompatible dimensional operations must fail with explicit exceptions.
- Unsupported parser/backend routes must fail explicitly (no silent fallback).

3. No silent unit stripping in core API
- Core API calls must preserve or transform units explicitly; they must not
  discard units silently.

4. Unit-string robustness across parsers
- `to_unit` accepts canonical unit strings (for example, `"meter"`) even when
  the active parser requires quantity-like strings internally.

5. Dimension checks and policy changes
- Read caller-supplied dimension mappings without adding default exponents.
- Inspect foreign Pint quantities in their source registry. A spelling shared
  by two registries cannot by itself establish dimensional compatibility.
- Preserve the active standards if a replacement contains an invalid unit.
  For a direct match, the first declared standard of that dimension wins.
- A compound result can be derived from compound standards alone. Direct
  matches must honor the requested backend even after a lookup in another form.
  For compound standards declared as text, an explicit string request preserves
  the configured spelling.
- Redundant scales must not prevent derivation. Prefer an explicit first
  power over area or volume when deriving speed. Preserve fractional powers
  through conversion and reject a target with missing dimensions.
- Preserve both the scale and the shape of a measurement of one. An
  explicitly requested bare unit must retain its scale or fail explicitly.

## Managed Pint length conversions

With the verified nanometer, angstrom and picometer definitions, binary64
arrays and exactly representable integer arrays use a single scaling step.
For example, 250 pm converts to 0.25 nm. If any integer would lose precision
in binary64, the whole array uses Pint's native path. Active Pint contexts
and foreign registries are outside this numerical guarantee. The caller
chooses the comparison operator.

## Out of scope for this minimum contract

- Full parity of semantics across all backend-native edge cases.
- Implicit parser inference beyond configured/explicit parser policy.
- Advanced protocol extensions (array broadcasting semantics, serialization
  schema, dataframe/plotting behavior details).

Those belong to separate contracts and extension guides.

## Evidence requirement before `1.0.0`

- Contract tests exist and are green for supported runtime backends.
- Known deviations are documented with explicit scope.
- Current contract evidence module:
  - `tests/test_minimum_quantity_protocol_contract.py`
  - `tests/test_conversion_branches.py` (unit-string conversion regression path)
  - `tests/pint/test_foreign_registry.py` and `tests/pint/test_length_rounding.py`
  - `tests/test_ensure_quantity.py`, `tests/test_configure.py` and `tests/test_standardize.py`
  - `tests/physipy/test_convert_physipy.py`, `tests/quantities/test_convert_quantities.py`
    and `tests/pint/test_string_array_roundtrip.py`
