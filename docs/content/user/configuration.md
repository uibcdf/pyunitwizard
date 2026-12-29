# Configuration

`puw.configure` defines runtime behavior. Treat it as application/library
configuration, not as per-call business logic.

A reliable integration starts with one centralized initialization path. That
single decision removes a large amount of hidden runtime drift.

## Who owns the policy

Every library in a Python process shares **one** PyUnitWizard kernel. The active
policy — default form, default parser, standard units — is therefore session-wide,
and authority over it runs from strongest to weakest:

1. an explicit unit, form, or parser passed to a call;
2. an explicitly entered `puw.context(...)`;
3. the policy chosen by you, your application, or your session;
4. PyUnitWizard's factory defaults.

Importing a library is not on that list. A well-behaved library configures
PyUnitWizard only when no policy is active yet, so **your choice survives any
import that happens afterwards**.

```python
puw.configure.report()
# {'default_form': 'pint', 'default_parser': 'pint',
#  'standard_units': ['nm', 'ps', ...], 'provenance': 'molsysmt',
#  'loaded_libraries': ['pint'], 'loaded_parsers': ['pint'],
#  'fast_tracks': ['nanometers']}
```

`report()` answers "which units am I getting, and who decided that?" — the
`provenance` field names whoever set the active policy.

## Loading backends and choosing a parser

`puw.configure.load_library()` keeps the first loaded backend as the default
form. It selects a default parser only from backends that support string
parsing, currently Pint, Astropy and [optional OpenFF Units](openff.md).
For example, loading `openff.units` first lets `puw.quantity("2 nanometer")`
use OpenFF's registry directly. Loading OpenMM, unyt, physipy, or quantities
alone leaves the default parser unset; loading a parser-capable backend later
fills it without changing the default form.

It accepts a string, list, or tuple of library names, normalizes aliases, and
preserves the caller's sequence and its order. For example, passing
`("PINT", "openmm.unit")` selects Pint as the default form without modifying
the input.

```python
puw.configure.reset()
puw.configure.load_library("openmm.unit")
assert puw.configure.get_default_parser() is None

# Requesting Pint loads its adapter and selects its parser on first demand.
quantity = puw.quantity(3.0, "nM", form="pint")
assert puw.configure.get_default_form() == "openmm.unit"
assert puw.configure.get_default_parser() == "pint"
```

An explicitly selected parser is preserved. Requesting a backend without parser
support as a parser still raises `LibraryWithoutParserError` when parsing.

With Physipy as the output form, use Pint to parse strings. The adapter
supports angstroms and litres in compound units. Physipy stores the value in
SI units, so compare quantities in a common unit when checking a round trip.

```python
distance = puw.quantity(2.0, "angstrom", form="physipy", parser="pint")
back = puw.convert(distance, to_form="pint", to_unit="angstrom")
assert abs(back.magnitude - 2.0) < 1e-12
```

In the quantities backend, a measurement such as `1.0 * pq.m` keeps its
value and shape. Use `puw.unit("m/s", form="quantities", parser="pint")`
for a bare compound unit. The native expression `pq.m / pq.s` produces
the same type of object as a measurement of one metre per second.

When building a measurement, PyUnitWizard checks the scale of the native
unit. If the quantities registry lacks a matching unit, the adapter converts
the value and unit together to SI. A bare unit cannot carry this change in
magnitude, so a request for that unit raises `UnitDefinitionError`.

```python
distance = puw.quantity(2.0, "nm", form="quantities", parser="pint")
back = puw.convert(distance, to_form="pint", to_unit="nm", parser="pint")
assert abs(back.magnitude - 2.0) < 1e-12
```

When reading a numeric field from a text file, you can pair it with a
native unit. Both calls below produce a length of two nanometres.

```python
import quantities as pq

with puw.context(default_form="pint", default_parser="pint"):
    assert puw.quantity("2", pq.nm) == puw.quantity(2.0, pq.nm)
```

An explicit coefficient of one also identifies a measurement.
`puw.standardize("1 degree/s")` retains the magnitude, while
`"degree/s"` and `"1/s"` describe units.

With `quantities` as the output form, use `"radian"` or `"degree"` for an
angular standard. PyUnitWizard retains the named angle when the backend
simplifies a measurement. To standardize ratios in the same context,
include `"dimensionless"` as a separate standard.

```python
from math import isclose, pi

with puw.context(
    default_form="quantities", default_parser="pint",
    standard_units=["nm", "ps", "radian", "dimensionless"],
):
    angle = puw.standardize(puw.quantity(180.0, "degree"))
    assert puw.has_unit(angle, "radian")
    assert isclose(float(angle.magnitude), pi)
    ratio = puw.standardize(puw.quantity(50.0, "percent"))
    assert puw.has_unit(ratio, "dimensionless")
    assert isclose(float(ratio.magnitude), 0.5)
```

If you used versions before 0.29.7 to construct quantities objects from
separate values and units, check the scale against the original data.
Two nanometres could have become two metres. Through 0.29.7, a numeric
string paired with `pq.nm` could also produce an area. Reconstruct affected
measurements from the source values and units.

## Angular standards

From 0.29.8, implicit standardization preserves the power of an explicit
angle. A ratio, a plane angle and a solid angle have the same seven SI
exponents. For standard selection they carry zero, one and two powers of
the radian respectively. This distinction also applies in compound units.

```python
from math import isclose, pi

with puw.context(default_form="pint", default_parser="pint",
                 standard_units=["nm", "ps", "mol", "dalton", "Hz", "rad/s", "kJ/mol", "rad"]):
    rate = puw.standardize("180 degree/s")
    assert rate.units == puw.unit("rad/s")
    assert isclose(rate.magnitude, pi)
    assert puw.standardize("2 Hz").units == puw.unit("Hz")
    stiffness = puw.standardize(puw.quantity(1.0, "kJ/mol/degree**2"))
    assert stiffness.units == puw.unit("kJ/mol/rad**2")
```

An exact declaration takes priority. Otherwise the selection keeps a
matching named standard such as `kJ/mol` and applies the configured
plane angle before trying the general dimensional solver.

Supply the quantity or unit to `get_standard_units()` to preserve that
information. A dimensionality dictionary alone selects the first matching
declaration. When no standard or combination can express the requested
angular power, implicit standardization raises `NoStandardsError`.

`are_compatible()` checks the angular power too. An explicit
`convert(..., to_unit=...)` or `standardize(..., to_unit=...)` asks the
backend to perform that conversion. Pint can accept a ratio as radians.
Applications own any physical convention relating frequency to angular
velocity. PyUnitWizard applies no implicit factor of 2π.

Unit construction and `puw.convert(..., to_type="unit")` accept bare unit names
with the Astropy parser, even though Astropy's quantity parser requires a numeric
prefix. PyUnitWizard uses the same unit-string resolution as conversion targets.
For example, after loading `["astropy.units", "pint"]`,
`puw.quantity(3.5, "angstrom", form="pint")` works without changing the parser
policy. The Astropy-to-Pint bridge maps Astropy's canonical `Angstrom` unit to
Pint's `angstrom` spelling.

## Absolute temperatures and differences

With Pint, pass the numeric value and unit separately for an absolute
temperature in Celsius or Fahrenheit. Pint reads `"25 celsius"` as a
multiplication involving an offset unit. In that case `is_quantity()`
returns `False` and conversion raises `OffsetUnitCalculusError`.
For a temperature difference, choose a delta unit explicitly.

```python
with puw.context(default_form="pint", default_parser="pint"):
    sample = puw.quantity(25, "celsius")       # Also 77 degrees Fahrenheit
    change = puw.quantity(25, "delta_degC")
    puw.get_value(sample, to_unit="kelvin")   # 298.15
    puw.get_value(change, to_unit="kelvin")   # 25
    puw.get_value("298 K", to_unit="kelvin")  # 298
```

For Fahrenheit, use `fahrenheit` for a temperature and `delta_degF` for
a difference. The application decides which meaning the measurement has.

## Changing the policy

For the rest of the session:

```python
puw.configure.set_standard_units(["angstrom", "fs"])   # replace the whole set
puw.configure.add_standard_units(["angstrom"])         # replace the length standard
```

Both functions accept strings, lists, or tuples. An unsupported container type
raises `ValueError`. PyUnitWizard parses every entry and prepares the conversion
matrices before replacing the active standards. If a unit is invalid, the
previous standards, provenance and cached conversions remain available.

For equal SI dimensions and angular powers, the first declaration selects
the output unit. Adding degrees replaces a radian standard while keeping
a ratio standard. When deriving speed, PyUnitWizard uses a length
standard in preference to an area or volume. An explicit area or volume
standard still applies when you request that quantity directly.

```python
with puw.context(default_form="pint", default_parser="pint",
                 standard_units=["cm**2", "nm", "angstrom", "pm", "ps"]):
    speed = puw.standardize(puw.quantity(10.0, "angstrom/ps"))
    assert speed.units == puw.unit("nm/ps")
    assert puw.get_standard_units(puw.unit("m**2")) == puw.unit("cm**2")
```

Derived units can also use independent combinations of standards.
For example, multiplying a density by a volume gives a mass.
With Pint, both orders below yield one kilogram.

```python
for units in (["m", "kg/m**3", "J"], ["m", "J", "kg/m**3"]):
    with puw.context(default_form="pint", default_parser="pint", standard_units=units):
        mass = puw.standardize(puw.quantity(1000.0, "g"))
        assert mass == puw.quantity(1.0, "kg")
```

Metres and joules alone cannot express a mass. PyUnitWizard raises
`NoStandardsError` when it cannot derive the requested unit.

PyUnitWizard can take roots when the configured standards require them.
For example, a cubic nanometre supplies a length standard even when you
omit `nm`. You can also derive length from mass and density.

```python
with puw.context(default_form="pint", default_parser="pint", standard_units=["nm**3"]):
    length = puw.standardize(puw.quantity(1000, "pm"))
    assert length.units == puw.unit("nm")
    assert abs(length.magnitude - 1.0) < 1e-12
```

For a named volume such as a litre, the cube root still carries a fractional
power. Use `puw.get_standard_units(length, form="string")` with a Pint parser
to obtain a label you can read back at full precision. A backend's display
may shorten the exponent.

You can also pass the resulting unit or quantity directly between Pint
and OpenMM, Astropy or OpenFF Units. The translators retain the exponent
when returning a litre root to Pint.

You can also use compound standards alone. Force times speed gives power,
so newtons and metres per second suffice to standardize kilowatts.

```python
with puw.context(default_form="pint", default_parser="pint", standard_units=["N", "m/s"]):
    power = puw.standardize(puw.quantity(1.0, "kW"))
    assert power == puw.quantity(1000.0, "N*m/s")
```

For a direct compound match, `puw.get_standard_units()` preserves the
configured declaration if you omit `form`. Request a backend explicitly
when you need a unit for arithmetic. You can switch forms between calls.

```python
with puw.context(default_form="pint", default_parser="pint", standard_units=["m/s"]):
    speed = puw.unit("km/h")
    assert puw.get_standard_units(speed, form="string") == "m/s"
    target = puw.get_standard_units(speed, form="pint")
    assert puw.get_form(target) == "pint"
    assert puw.standardize(speed, to_form="pint") == target
```

Temporarily, restoring the previous policy on exit:

```python
with puw.context(standard_units=["angstrom", "fs"]):
    ...
```

Contexts remain process-global. Overlapping context writers are serialized and
nested contexts restore correctly, but unrelated threads can observe the
temporary policy while a context is active. Do not use `puw.context()` as
thread- or async-task-local isolation.

## Locating a configuration module

`puw.configure.resolve_config_module(...)` resolves *which* module holds a
package's configuration, following the ecosystem precedence rule
`runtime > env > file`:

1. runtime override (explicit argument),
2. environment variable (`PYUNITWIZARD_CONFIG`),
3. auto-discovered file (`<root_package>._pyunitwizard`).

It is a resolution helper for integrators to call: it returns a module path and
does not import or apply anything. Setting `PYUNITWIZARD_CONFIG` on its own has
no effect on the active policy — to change that, use the calls above.

## Faster startup with pint

Parsing pint's unit definitions costs about 180 ms in every process that uses
units. Pint can cache the parsed result on disk, which brings that down to
about 17 ms. It is off by default -- writing to your filesystem is not
something importing a units library should do uninvited -- and enabled with:

```bash
export PYUNITWIZARD_PINT_CACHE=1        # pint's own per-user cache location
export PYUNITWIZARD_PINT_CACHE=/path    # or a location you choose
```

The cache is keyed by the content of pint's definitions file plus the pint,
Python and platform versions, so it cannot serve a stale registry: upgrading
pint simply misses and rebuilds. Old entries are left behind rather than
removed, so the folder can be deleted at any time with no consequence beyond
one slower start.

If the folder cannot be written -- read-only containers, ephemeral CI -- the
registry is built without it and nothing fails.

## Core controls

- `load_library(...)`: register backend adapters.
- `set_default_form(...)`: define canonical output form.
- `set_default_parser(...)`: define parser for string inputs.
- `set_standard_units(...)`: define normalization targets.
- `reset()`: clear mutable configuration (useful in tests).
- `has_active_policy()`: whether standard units are already configured.
- `report()`: the active policy and its provenance.
- `resolve_config_module(...)`: resolve config module path with
  `runtime > env > file` precedence.

## Fast-track ownership

`register_fast_track(name, target_unit)` adds a process-global canonical-unit
normalizer. Registering the same name and exact target unit again is a no-op.
Registering that name for a different unit raises `FastTrackConflictError`, so
library import order cannot silently redefine an existing fast track. Use a
namespaced name when two integrations require different semantics.

A fast track converts quantities, including unyt arrays, to its registered
unit under any session policy. An already matching quantity or a trusted
unitless NumPy array passes through by identity.

## Recommended baseline

```python
import pyunitwizard as puw

puw.configure.reset()
puw.configure.load_library(["pint"])
puw.configure.set_default_form("pint")
puw.configure.set_default_parser("pint")
puw.configure.set_standard_units(["nm", "ps", "kcal", "mole"])
```

## Read-back checks

```python
print(puw.configure.get_libraries_loaded())
print(puw.configure.get_default_form())
print(puw.configure.get_default_parser())
print(puw.configure.get_standard_units())
```

Use these checks in CI tests to ensure deterministic setup.

## Operational guidance

- Keep one canonical initialization path in your package.
- Guard it with `has_active_policy()`: never overwrite a policy someone else
  already set. See the canonical integration guide for the required pattern.
- Do not reconfigure inside computational functions.
- In tests, call `reset()` before scenario-specific setup.
- If you support multiple backends, define one canonical production backend
  first, then expand with explicit cross-backend tests.

For backend-specific expectations, continue with
[Backend Coverage and Expectations](backend-coverage.md).
