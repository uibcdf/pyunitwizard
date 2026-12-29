# PyUnitWizard package contributor guide

This document gives human contributors a tour of the public package layout and explains how to make changes safely.

## Package overview

Importing `pyunitwizard` triggers `pyunitwizard.__init__`, which:
1. Boots the runtime by calling `kernel.initialize()` to zero out all module-level state.
2. Defers backend discovery and adapter loading until a form or external quantity first requires it.
3. Lazily re-exports the user-facing helpers from `api/` plus configuration utilities from `configure`, so most consumers only need `import pyunitwizard as puw`.
4. Registers `pyunitwizard.main` as a compatibility module for legacy imports.

The virtual `pyunitwizard.main` compatibility module identifies this initializer
as its creator through `__file__` and its module spec. Source introspection and
installed-origin checks can resolve that creator while public exports remain
lazy and retain their one-time deprecation warning (issue #146).

Because initialization happens at import time, edits to any of the modules below must preserve idempotence and backward compatibility.

The default form follows the first backend request. The default parser stays
unset until a parser-capable backend is loaded; loading OpenMM or another
non-parser backend first must not prevent a later Pint request from parsing
strings. Explicit parser choices remain unchanged by subsequent backend loads.
Pint, Astropy and optional OpenFF Units can supply the default parser.
With Pint, construct absolute Celsius and Fahrenheit temperatures from
separate values and units. Keep delta units explicit for differences.

When a requested optional backend such as OpenMM or Astropy is missing,
the dependency check emits the DepDigest diagnostic `DEP-ERR-MISS-001` with
installation commands before raising `ModuleNotFoundError`. The event identifies
the dependency and `pyunitwizard.configure.load_library`. OpenFF has a separate
compatibility check with its pinned Conda installation route.

Cache dimensionality for managed Pint and OpenFF registries only. Foreign
registries can reuse symbols with different meanings. Inspect their dimensions
in place and use the regular conversion path for standardization. The canonical
shortcut remains available for quantities from the configured registry.
Treat caller-provided dimensionality mappings as read-only, including on
failed validation and on cache hits.

Build the standard-unit tables and matrices before replacing the active
policy. Keep all direct matches and use the first declaration for equal
SI dimensions and angular powers. Derive units with one representative per axis, preferring a
first power such as length over area. Add independent combinations to this
basis and solve once per new dimensionality. Compound standards alone can
supply a derived unit, such as force times speed for power.

For fractional powers, cache the factors and evaluate the powers in the
requested backend. This keeps cube roots accurate through form changes.
Use the same absolute tolerance for exponent matching, policy updates and
solver residuals. Preserve the full exponent in Pint text when display
rounding would change the unit.

The OpenMM and Astropy bridges transfer fractional powers from the unit's
factors. OpenFF uses the same precise Pint expression for registry checks.

The Physipy bridge reads Pint factors and preserves the corresponding SI
scales, including angstrom and litre. It uses the Pint parser for strings
and translates roots using symbolic powers.

The quantities adapter recognizes native `UnitQuantity` objects and units
explicitly obtained through PyUnitWizard. A magnitude of one is a measurement
even for a one-element vector.
When a numeric string accompanies a native unit, render only the unit symbol
before parsing. The display of a native measurement can contain two names
for the same unit.
Check native unit scales against Pint before construction. The adapter can
rescale a measurement to SI when no native unit is available. A bare unit
without an equivalent representation raises `UnitDefinitionError`.
For angular standards the adapter keeps the radian power of explicit
angular factors alongside the native SI scale. This lets `180 degree`
standardize to π radians while a percentage remains a ratio. Declare
`"dimensionless"` alongside `"radian"` if the policy needs both.

Each native adapter supplies `_angle_power(unit)` to `dict_angle_power`.
The record adapter reads its canonical unit and strings are parsed before
dispatch. Cache the radian exponent alongside the seven SI dimensions.
Include the angular equation when deriving standards for an angular policy.
Keep a dimension-only query distinct from a measured ratio. A lookup must
avoid rendering array magnitudes. When classifying strings, preserve the
coefficient in `1 degree/s` and the reciprocal unit spelling in `1/s`.

Cache the selected standard independently of the requested output form.
For a direct compound match, `get_standard_units()` retains the declaration
when the form is omitted. With an explicit backend, both `get_standard_units()`
and `standardize()` return units usable by that backend. An explicit string
request preserves the configured compound spelling.

The Astropy adapter supports native thermochemical `cal`, `calorie`, `kcal`
and `kilocalorie` units, including compounds such as `kcal/mol`. It enables
only these native units during parsing and restores Astropy's registry after
success or failure. Adapter-owned registry writers are serialized; Astropy's
native unit contexts remain process-wide. Conflicting named calorie definitions
are refused before cross-backend translation.

## Layout highlights

- `api/` — Home of the top-level quantity/unit helpers (`convert`, `get_value`, `is_quantity`, etc.) grouped by concern (`conversion`, `construction`, `introspection`, `comparison`, etc.). Touch these modules when you add or modify high-level operations exposed to users.
- `__init__.py` — Lazy public re-export surface and import-time initialization (kernel bootstrap and `pyunitwizard.main` compatibility module).
- `parse.py` — Implements `parse()` and related helpers for string-to-quantity conversion. Use this module for parser-specific behavior. Keep changes in sync with the translation tables in `forms` when you add new representations.
- `kernel.py` — Defines `initialize()` and stores global registries (`loaded_libraries`, defaults, and dimensional standards). Only adjust it when you need to change how the runtime state is structured or reset.
- `configure/` — Hosts configuration utilities that manage the kernel (`load_library`, defaults setters/getters, standard unit helpers). Reach for this package when wiring new unit systems, customizing defaults, or resetting state for tests.
- Other packages:
  - `forms/` and `_private/` contain translation logic and implementation details used by the public modules.
  - `constants/` exposes physical constants and aliases.
  - `utils/` groups developer-facing helpers (I/O, conversions, and convenience routines).

Refer to `AGENTS.md` in the repository root for project-wide guidelines, and `pyunitwizard/AGENTS.md` for package-specific rules.

## Inert citation metadata

The package exposes offline software citation metadata without importing a
citation observer or unit backends. Ordinary scientific functions retain their
original callables and signatures. The bounded development pilot, tested lazy
activation and pending protocol review are documented in
`devguide/completed_proposals/function_citation_provider.md` (uibcdf/pyunitwizard#94).

## When to edit each module

- Start in `api/` if you are adding or adjusting APIs that users call directly. Keep signatures stable, introduce keyword-only parameters for new options, and backfill docstrings.
- Modify `configure/configure.py` when you need to change default library loading order, support a new library, or expose additional configuration helpers.
- Extend `parse.py` when parsing rules or grammar need to evolve. Add targeted tests that cover both string input and the resulting quantity form.
- Update `kernel.py` only when the core lifecycle or stored registries change. Ensure imports of `pyunitwizard` remain safe even if optional dependencies are missing.

## Testing expectations

- Run `python -m pytest tests` after modifying any of the public modules above.
- Add regression tests for any change in default behavior (e.g., different default form, new lazily loaded library, new parsing branch).
- When adjusting import-time side effects, include tests that exercise a fresh interpreter state (for example by using `importlib.reload`).
- Document user-visible changes in this README and the repository-level changelog or release notes as appropriate.

## Canonical-unit fast paths

`has_unit()` is the metadata-only exact-unit predicate used by `check(unit=...)`,
`convert()`, `standardize()`, `ensure_quantity()`, and registered `fast_track`
normalizers. When the input already has the requested canonical unit and output
form, these APIs preserve the original quantity object instead of extracting or
converting its magnitude. Requests that change backend form still use the full
conversion path.

Fast tracks check the units of quantity-bearing NumPy subclasses such as unyt
arrays. Trusted unitless arrays still pass through by identity.

When a string unit is parsed and returned as Pint, `unit()` reuses its cached
definition in a fresh unit object. `quantity(value, unit_string)` uses that
resolution to construct the requested Pint quantity directly.

Fast-track registration is idempotent: registering an existing name for the
same exact unit keeps the original normalizer. Reusing that name for a different
unit raises a catalog-backed `FastTrackConflictError` instead of silently
replacing process-global behavior.

Expected negative quantity and unit probes check the current SMonitor level
before constructing their DEBUG event payload. Admitted probe diagnostics
continue through the catalog with the requested capture policy.

## Quantities from another Pint registry

OpenMM-to-unyt quantities and units reuse the semantic Pint translation rather
than passing display symbols between libraries. In particular, OpenMM's `A`
means angstrom and must remain a length; unyt reserves `A` for ampere. This
also preserves compound length/time units and actual electrical-current inputs.

Pint-to-unyt atomic masses retain canonical names and prefix scales in a
conversion-local unyt registry. `dalton`/`Da`, `amu`, their prefixes and compound
units support quantity and unit round trips without changing either shared
registry. Native backend atomic-mass constants and the existing OpenMM mass
convention are preserved; this does not align the providers' CODATA revisions.

The same conversion-local registry supports elementary charge from Pint to
unyt. Both `e` and `elementary_charge` resolve through Pint and retain their
charge scale in unyt. The bridge supports scalar and array quantities, units,
and `QuantityRecord` reads into unyt.

The unyt-to-Astropy and unyt-to-OpenMM translators, and the unyt dimensionality
adapter, reuse the shared Pint registry through `quantity_to_pint`. These
operations do not construct a fresh registry for each call. The public
dimensionality cache remains in place; numerical translation, dtype/shape and
the molecular mass convention are preserved.

The optional `openff.units` form uses the actual OpenFF registry and shared
Pint definition verification, with native OpenMM parity and explicit unsealed
val/unit import/export in `forms/api_openff_units.py`. Install conda-forge
openff-units 0.4.0 (Python 3.12–3.14/Pint <0.26); importing PyUnitWizard does
not load it. Baseline dependencies and automatic backend probe order stay
unchanged. The optional Linux/macOS matrix is `openff_interop.yaml`, and the
maintained user contract is `docs/content/user/openff.md` (#86).

`is_quantity()` accepts Pint quantities from any `UnitRegistry`. `convert()`
rebuilds a foreign quantity or unit in PyUnitWizard's Pint registry before any
same-form fast path or translation. It compares named base units, dimensions,
scale and affine offset with relative tolerance `1e-12`; missing or different
definitions raise `ValueError`. This permits ordinary arithmetic with
PyUnitWizard-created Pint quantities after conversion.

For verified nm, angstrom and pm definitions in the managed Pint registry,
`convert()` and `get_value(..., to_unit=...)` scale the original binary64
magnitude in one operation. This includes float64 arrays and exactly
representable integer scalars and arrays. If any integer is inexact in
binary64, the entire array uses Pint's arithmetic. Registry identity is checked before foreign
quantities are normalized. An active Pint context uses native conversion so
its scale overrides apply.

## Concurrent first use

Cold form admission uses the existing reentrant registry lock. Concurrent
public quantity/unit requests wait for backend registration and default-parser
selection; same-thread recursive configuration remains permitted. The warm
admission path avoids the lock when no initialization is active. Original
backend failures propagate, and a later waiting reader can initialize normally.
Fresh-process guards cover factory, explicit and configured Pint, OpenMM,
unyt and Astropy. This does not make process-global unit-policy writers
thread-local or qualify free-threaded Python.

## NumPy object arrays of rows

Direct factory construction from NumPy object arrays of numeric row arrays
retains the row buffers in Pint, OpenMM, unyt and OpenFF. Pint, OpenMM and
OpenFF support unit scaling; populated unyt row containers cannot be scaled
natively. Astropy refuses this representation. Unsupported operations raise
the public TypeError subtype `UnsupportedRepresentationError`, with code
`PUW-ERR-REP-001` and flat/CSR or per-row guidance. Dense object arrays of
scalar numbers retain native behavior. The qualified shapes, ownership
contract and limits are documented in `docs/content/user/backend-coverage.md`.

## Provisional record extensions

`QuantityRecord` also supports a tagged inert layout (`qrec-tagged/0.1`), explicit
descriptor-based splitting, and homogeneous immutable append. Existing qrec/0.3
bytes remain unchanged. Optional `storage.zarr` provides verified snapshots and
first-axis partial reads; `storage.arrow` provides complete Arrow/Parquet records.
They reuse the codec's typed-array/metadata operations and remain lazy optional
providers. Contracts, failure behavior, consumer fixtures, qualified profile and
limits are documented in `docs/content/user/record-extensions.md`.

## Stated scalar uncertainty

`pyunitwizard.measurement.MeasurementRecord` is a provisional inert envelope
for a scalar value and its source-stated SD, SEM, unspecified ± half-width or
confidence interval. It binds the association and optional level/replicate count
to a QuantityRecordBundle under `qrec-measurement/0.1`, preserving existing
record formats. It performs no statistical inference or uncertainty arithmetic.
Reader expectations and affine difference-unit conversion are tested in
`tests/test_measurement_record.py`. Importing the module loads no unit backend.

## Array string form

When `convert(..., to_form="string")` receives an array quantity, the API
formats its magnitude as a nested Python list before appending the source
backend's unit text. This avoids NumPy's comma-free display and honors full
numeric precision independently of global NumPy print options. Parsing the
string preserves the values and shape; the inert `record` form carries dtype
metadata when exact dtype preservation is required.


## Optional attribution development pilot

Inside explicit `with puw.attribution():` blocks, when the Ackredit development
provider is available, completed dispatched Pint and unyt construction, conversion and translation operations contribute software
references to the application's current session. unyt also contributes its JOSS
description article. Versions identify the actual executed software; loading an
adapter alone earns no credit. The provider is loaded lazily after execution;
absence preserves values and units, and provider failures emit a catalog warning.

This bounded source pilot is tracked in uibcdf/pyunitwizard#92 and
uibcdf/ackredit#75. It does not cover every adapter/internal call, claim complete
transitive attribution, change QuantityRecord, or establish a published optional
installation. Applications may pair the provisional Ackredit capture payload
with a QuantityRecord; reading those saved records does not credit a new calculation.


```python
import pyunitwizard as puw

with puw.attribution():
    quantity = puw.quantity(2.0, "meter", form="pint")
    result = puw.convert(quantity, to_unit="centimeter")
```

`attribution()` is provisional. It is context-local and nests without replacing
the application's Ackredit session. Ordinary conversions outside it do not load
the provider or pay active tracking cost. Scientific exceptions propagate and
the enclosing choice is restored on exit.

## Optional CF/HDF5 tools

`pyunitwizard.dialects.cf` verifies explicitly negotiated CF physical unit labels
and imports values through actual UDUNITS. `pyunitwizard.storage.hdf5` stores a
sealed QuantityRecord snapshot beside numeric values and verified CF metadata.
Install optional `cf-units=3.3.1` and `h5py=3.16.0` from conda-forge.
Temperature requires explicit on-scale/difference semantics. These tools and
`qrec-hdf5/0.1` are provisional; existing qrec formats and core forms are unchanged.
See the user guide `docs/content/user/hdf5-cf.md`; guards live in
`tests/dialects/test_cf.py` and `tests/storage/test_hdf5.py`.

## Optional UCUM, ASDF and vocabulary tools

`dialects.ucum` validates explicit case-sensitive UCUM output codes and imports
values through actual ucumvert 0.3.2. `storage.asdf` binds native Astropy quantities
to sealed homogeneous multiplicative snapshots using asdf 6.0.0/asdf-astropy
0.11.0. `dialects.vocabulary` validates explicit QUDT/UO annotations against an
offline attributed three-meaning catalogue, without inferring scientific kinds.
All remain provisional, outside computing forms and session parser selection;
qrec/0.3 bytes are unchanged. See `docs/content/user/unit-dialects.md` for explicit
contracts, provider requirements, real consumer inputs and excluded scope.
