from math import isclose
from typing import Any, Dict, Optional, Union

import numpy as np

from pyunitwizard._private.exceptions import LibraryNotFoundError, UnitDefinitionError

try:
    import pint
except ImportError:
    raise LibraryNotFoundError(library="pint")

from pyunitwizard._private.backend_settings import resolve_pint_cache_folder
from pyunitwizard._private.quantity_or_unit import ArrayLike

## Create a unit UnitRegistry
## See: https://pint.readthedocs.io/en/stable/tutorial.html#using-pint-in-your-projects


def _build_registry() -> "pint.UnitRegistry":
    """Build the registry, optionally letting pint cache its parsed definitions.

    Parsing pint's definitions costs about 180 ms of every process that uses
    units; from a warm on-disk cache it costs about 17 ms. The cache is keyed by
    the content of the definitions file plus the pint, Python and platform
    versions, so it cannot serve a stale registry -- a pint upgrade simply
    misses and rebuilds.

    It is opt-in, through ``puw.configure.set_pint_registry_cache()`` or the
    ``PYUNITWIZARD_PINT_CACHE`` environment variable, because it is a side
    effect on the user's filesystem that a units library has no business
    causing uninvited: read-only containers, ephemeral CI, and shared HPC home
    directories all have opinions about that.

    pint raises rather than degrading when the folder cannot be used, so a
    failure here falls back to an uncached registry: a cache that cannot be
    written is a missed optimization, not an error.
    """

    cache_folder = resolve_pint_cache_folder()

    if cache_folder is None:
        return pint.UnitRegistry()

    try:
        return pint.UnitRegistry(cache_folder=cache_folder)
    except Exception:
        return pint.UnitRegistry()


ureg = _build_registry()
Q_ = ureg.Quantity
U_ = ureg.Unit


def _verified_length_definitions() -> dict[str, tuple[Any, int]]:
    """Retain the standard definitions so registry edits can disable the shortcut."""
    definitions = {}
    for name, exponent in (("nanometer", -9), ("angstrom", -10), ("picometer", -12)):
        try:
            ureg.Unit(name)  # Pint materializes prefixed definitions on demand.
        except pint.UndefinedUnitError:
            continue
        definition = ureg._units[name]
        if (
            definition.reference == {"meter": 1}
            and definition.converter.is_multiplicative
            and definition.converter.scale == 10.0**exponent
        ):
            definitions[name] = (definition, exponent)
    return definitions


_METER_DEFINITION = ureg._units.get("meter")
_LENGTH_DEFINITIONS = _verified_length_definitions()

##

form_name = "pint"
parser = True

# is_form={
#    pint.Quantity:form_name,
#    pint.Unit:form_name,
#    Q_:form_name,
#    U_:form_name,
#    }


def is_form(quantity_or_unit: Any) -> bool:
    """Check whether an object belongs to pint form.

    Parameters
    ----------
    quantity_or_unit : Any
        Candidate object.

    Returns
    -------
    bool
        ``True`` if the object is a pint quantity or unit.
    """
    return is_quantity(quantity_or_unit) or is_unit(quantity_or_unit)


def is_quantity(quantity_or_unit: Any) -> bool:
    """Check whether a quantity or unit is an pint quantity.

    Parameters
    -----------
    quantity_or_unit : Any
        A quanitity or a unit

    Returns
    -------
    bool
        True if it's an pint quantity.
    """
    return isinstance(quantity_or_unit, pint.Quantity)


def is_unit(quantity_or_unit: Any) -> bool:
    """Check whether a quantity or unit is a pint unit.

    Parameters
    -----------
    quantity_or_unit : Any
        A quanitity or a unit

    Returns
    -------
    bool
        True if its an openmm.unit.Unit
    """
    return isinstance(quantity_or_unit, pint.Unit)


def normalize_registry(
    quantity_or_unit: Union[pint.Quantity, pint.Unit], *, registry: Optional[pint.UnitRegistry] = None
) -> Union[pint.Quantity, pint.Unit]:
    """Rebuild a foreign Pint object after checking its unit definition.

    The comparison uses base-unit names, dimensionality, and the conversions
    of zero and one unit. This catches both changed scales and affine offsets.
    Differences within 1e-12 relative tolerance are accepted.
    ``registry`` selects an explicit destination; the default is this adapter's
    shared registry. Optional Pint-based forms reuse the same definition checks.

    Parameters
    ----------
    quantity_or_unit : pint.Quantity or pint.Unit
        Source object, possibly owned by another registry.
    registry : pint.UnitRegistry, optional
        Destination; defaults to PyUnitWizard's dedicated registry.

    Returns
    -------
    pint.Quantity or pint.Unit
        Object rebuilt with the destination's verified unit definition.

    Raises
    ------
    ValueError
        For missing units or disagreement in dimensions, base units, scale or
        affine offset. Relative tolerance is 1e-12.

    Examples
    --------
    >>> normalize_registry(pint.UnitRegistry().Quantity(3, 'nanometer'))
    """

    destination = ureg if registry is None else registry
    if quantity_or_unit._REGISTRY is destination:
        return quantity_or_unit

    source_unit = quantity_or_unit.units if is_quantity(quantity_or_unit) else quantity_or_unit
    unit_name = unit_to_string(source_unit)
    try:
        target_unit = destination.Unit(unit_name)
        source_zero = quantity_or_unit._REGISTRY.Quantity(0, source_unit).to_base_units()
        source_one = quantity_or_unit._REGISTRY.Quantity(1, source_unit).to_base_units()
        target_zero = destination.Quantity(0, target_unit).to_base_units()
        target_one = destination.Quantity(1, target_unit).to_base_units()
    except Exception as exc:
        raise ValueError(f"Cannot verify Pint unit {unit_name!r} in the destination registry.") from exc

    same_definition = (
        source_unit.dimensionality == target_unit.dimensionality
        and str(source_zero.units) == str(target_zero.units)
        and str(source_one.units) == str(target_one.units)
        and isclose(float(source_zero.magnitude), float(target_zero.magnitude), rel_tol=1e-12, abs_tol=1e-12)
        and isclose(
            float(source_one.magnitude - source_zero.magnitude),
            float(target_one.magnitude - target_zero.magnitude),
            rel_tol=1e-12,
        )
    )
    if not same_definition:
        raise ValueError(f"Pint unit {unit_name!r} has a different definition in the destination registry.")

    if is_unit(quantity_or_unit):
        return target_unit
    return destination.Quantity(quantity_or_unit.magnitude, target_unit)


_dimensions_translator = {
    "[length]": "[L]",
    "[mass]": "[M]",
    "[time]": "[T]",
    "[temperature]": "[K]",
    "[substance]": "[mol]",
    "[current]": "[A]",
    "[luminosity]": "[Cd]",
}


def _angle_power(unit: pint.Unit) -> float:
    # Resolve aliases and scaled factors in their own registry. The root
    # unit of a steradian is radian squared, even though both are SI ratios.
    _, roots = unit._REGISTRY.get_root_units(unit)
    return float(roots._units.get("radian", 0))


def dimensionality(quantity_or_unit: Union[pint.Quantity, pint.Unit]) -> Dict[str, int]:
    """Returns the dimensionality of the quantity or unit.

    Parameters
    -----------
    quantity_or_unit : pint.Quantity or pint.Unit
        A quanitity or a unit

    Returns
    -------
    dimensionality_dict : dict
        Dictionary which keys are fundamental units and values are the exponent of
        each unit in the quantity.

    """
    dimensionality_dict = {"[L]": 0, "[M]": 0, "[T]": 0, "[K]": 0, "[mol]": 0, "[A]": 0, "[Cd]": 0}

    for dim, exponent in quantity_or_unit.dimensionality.items():
        dimensionality_dict[_dimensions_translator[dim]] = exponent

    return dimensionality_dict


def compatibility(
    quantity_or_unit_1: Union[pint.Quantity, pint.Unit], quantity_or_unit_2: Union[pint.Quantity, pint.Unit]
) -> bool:
    """Check whether two quantities or units are compatible.

    Parameters
    -----------
    quantity_or_unit_1 : openmm_unit.Quantity or openmm_unit.Quantity
        A quanitity or a unit.

    quantity_or_unit_2 : openmm_unit.Quantity or openmm_unit.Quantity
        A quanitity or a unit.

    Returns
    -------
    bool
        True if they are compatible.
    """
    if is_quantity(quantity_or_unit_1):
        tmp_unit_1 = get_unit(quantity_or_unit_1)
    else:
        tmp_unit_1 = quantity_or_unit_1

    if is_quantity(quantity_or_unit_2):
        tmp_unit_2 = get_unit(quantity_or_unit_2)
    else:
        tmp_unit_2 = quantity_or_unit_2

    return tmp_unit_1.is_compatible_with(tmp_unit_2)


def make_quantity(value: Union[float, int, ArrayLike], unit: str) -> pint.Quantity:
    """Returns a pint quantity.

    Parmeters
    ---------
    value: int, float or ArrayLike
        The value of the quantity.

    unit : str
        Name of the unit.

    Returns
    -------
    pint.Quantity
        The quantity.

    Examples
    --------
    >>> make_quantity(1.0, "nanometer")
    """

    return Q_(value, unit)


def get_value(quantity: pint.Quantity) -> Union[int, float, ArrayLike]:
    """Returns the value of the quantity.

    Parameters
    -----------
    quantity : pint.Quantity
        A quanitity or a unit.

    Returns
    -------
    int, float or ArrrayLike
        The value.
    """
    return quantity.magnitude


def get_unit(quantity: pint.Quantity) -> pint.Unit:
    """Returns the units of the quantity.

    Parameters
    -----------
    quantity : pint.Quantity
        A quanitity or a unit.

    Returns
    -------
    pint.Unit
        The unit.
    """
    return quantity.units


def change_value(quantity: pint.Quantity, value: Union[int, float, ArrayLike]) -> pint.Quantity:
    """Return a pint quantity with updated value and preserved unit.

    Parameters
    ----------
    quantity : pint.Quantity
        Input quantity.
    value : int or float or ArrayLike
        New numeric value.

    Returns
    -------
    pint.Quantity
        Quantity with replaced magnitude and same unit.
    """

    return make_quantity(value, get_unit(quantity))


def _length_exponent(unit: pint.Unit) -> int | None:
    if not isinstance(unit, pint.Unit) or unit._REGISTRY is not ureg or len(unit._units) != 1:
        return None
    ((name, power),) = unit._units.items()
    known = _LENGTH_DEFINITIONS.get(name)
    if power != 1 or known is None:
        return None
    definition, exponent = known
    # Pint can rematerialize a prefixed definition when resolving an alias.
    return exponent if ureg._units.get(name) == definition else None


def _integer_length_values(values: np.ndarray) -> np.ndarray | None:
    """Return a private binary64 buffer only if all integers survive conversion."""
    result = values.astype(np.float64)
    if not values.size or values.dtype.itemsize <= 4:
        return result

    # All integers through 2**53 are exact. Inspect the original extrema so
    # rounding 2**53 + 1 down to 2**53 cannot hide an unsafe input.
    largest = int(values.max())
    if largest <= 2**53 and (values.dtype.kind == "u" or int(values.min()) >= -(2**53)):
        return result

    # The largest signed or unsigned integer can round *past* the dtype
    # limit. Reject it before casting the remaining large values back.
    if int(float(largest)) != largest or not np.array_equal(result.astype(values.dtype), values):
        return None
    return result


def _convert_exact_length(quantity: pint.Quantity, target: str | pint.Unit) -> pint.Quantity | None:
    """Scale verified lengths once in binary64, preserving native fallback cases."""
    if type(quantity) is not Q_ or ureg._active_ctx or ureg._units.get("meter") is not _METER_DEFINITION:
        return None
    source_exponent = _length_exponent(quantity.units)
    if source_exponent is None:
        return None
    target_unit = U_(target) if isinstance(target, str) else target
    target_exponent = _length_exponent(target_unit)
    if target_exponent is None or target_exponent == source_exponent:
        return None

    exponent = source_exponent - target_exponent
    value = quantity.magnitude
    if type(value) is np.ndarray:
        if value.dtype.kind in "iu":
            scaled = _integer_length_values(value)
            if scaled is None:
                return None
            if exponent > 0:
                scaled *= 10**exponent
            else:
                scaled /= 10**-exponent
            return Q_(scaled, target_unit)
        if value.dtype.type is not np.float64:
            return None
    elif type(value) is int or isinstance(value, np.integer):
        try:
            scalar = float(value)
        except OverflowError:
            return None
        if int(scalar) != int(value):
            return None
        value = scalar
    elif type(value) not in (float, np.float64):
        return None

    # Divide by an exact integer instead of multiplying by a rounded reciprocal.
    scaled = value * 10**exponent if exponent > 0 else value / 10**-exponent
    return Q_(scaled, target_unit)


def convert(quantity: pint.Quantity, unit_name: str | pint.Unit, *, _use_exact_lengths: bool = False) -> pint.Quantity:
    """Converts the quantity to a different unit.

    Parameters
    -----------
    quantity : pint.Quantity
        A quanitity or a unit.

    unit_name : str or pint.Unit
        The unit to convert to.

    Returns
    -------
    pint.Quantity
        The converted quantity.
    """
    if _use_exact_lengths:
        exact = _convert_exact_length(quantity, unit_name)
        if exact is not None:
            return exact
    return quantity.to(unit_name)


## Parser


def string_to_quantity(string: str) -> pint.Quantity:
    """Get a quantity from a string.

    Parameters
    ----------
    string : str
        A string with the quantity.

    Returns
    -------
    pint.Quantity
        The quantity.
    """
    return Q_(string)


def string_to_unit(string: str) -> pint.Unit:
    """Get a unit from a string.

    Parameters
    ----------
    string : str
        A string with the unit.

    Returns
    -------
    pint.Unit
        The unit.
    """
    return U_(string)


# To string


def _power_expression(factors) -> str:
    """Write the actual powers of a unit product in Pint syntax."""
    return " * ".join(name if p == 1 else f"({name}) ** {float(p)!r}" for name, p in factors)


def _precise_unit_text(unit_or_quantity) -> Optional[str]:
    """Use round-trippable exponents when Pint's display would shorten them."""
    powers = unit_or_quantity._units
    if all(float(p).is_integer() or float(f"{float(p):g}") == p for p in powers.values()):
        return None
    return _power_expression(powers.items())


def quantity_to_string(quantity_or_item) -> str:
    """Convert a quantity to string.

    Parameters
    -----------
    quantity_or_item : pint.Quantity
        A quanitity or a unit.

    Returns
    -------
    str
        The quantitity as a string.
    """
    unit = _precise_unit_text(quantity_or_item)
    if unit is None:
        return str(quantity_or_item)
    if isinstance(quantity_or_item, pint.Unit):
        return unit
    # Pint 0.26 can parse "10 (liter) ** p" as "(10 * liter) ** p".
    return f"{quantity_or_item.magnitude} * {unit}"


def unit_to_string(unit_or_item) -> str:
    """Convert a unit to string.

    Parameters
    -----------
    unit_or_item : pint.Unit
        A unit.

    Returns
    -------
    str
        The unit as a string.
    """
    return _precise_unit_text(unit_or_item) or str(unit_or_item)


## To openmm.unit


def quantity_to_openff_units(quantity: pint.Quantity) -> Any:
    """Translate through the shared definition verifier to the OpenFF registry."""
    from .api_openff_units import quantity_to_openff_units as translate

    return translate(quantity)


def unit_to_openff_units(unit: pint.Unit) -> Any:
    """Verify and rebuild a Pint unit in the optional OpenFF registry."""
    from .api_openff_units import unit_to_openff_units as translate

    return translate(unit)


def quantity_to_openmm_unit(quantity: pint.Quantity):
    """Transform a quantity from a pint quantity to a openmm.unit quantity.

    Parameters
    -----------
    quantity : pint.Quantity
        A quanitity.

    Returns
    -------
    openmm_unit.Quantity
        The quantity.
    """
    try:
        import openmm.unit as openmm_unit
    except ImportError:
        raise LibraryNotFoundError(library="openmm")

    value = quantity.magnitude

    tmp_quantity = 1
    for unit_name, exponent in quantity._units.items():
        if unit_name == "unified_atomic_mass_unit":
            unit_name = "amu"
        tmp_quantity *= getattr(openmm_unit, unit_name) ** exponent

    tmp_quantity *= value

    return tmp_quantity


def unit_to_openmm_unit(unit: pint.Unit):
    """Transform a unit from a pint unit to a openmm.unit unit.

    Parameters
    -----------
    unit : pint.Unit
        A unit.

    Returns
    -------
    openmm_unit.Unit
        The unit.
    """

    from .api_openmm_unit import get_unit as get_openmm_unit_unit

    quantity = quantity_to_openmm_unit(1.0 * unit)

    return get_openmm_unit_unit(quantity)


## To Unyt

_UNYT_REFERENCE_UNITS = {
    "dalton": "amu",
    "unified_atomic_mass_unit": "amu",
    "elementary_charge": "coulomb",
}


def quantity_to_unyt(quantity: pint.Quantity) -> Any:
    """Translate to unyt, including atomic-mass and elementary-charge units.

    Parameters
    -----------
    quantity : pint.Quantity
        A quantity.

    Returns
    -------
    unyt_array or unyt_quantity
        Quantity with the source magnitude and equivalent unyt units.

    Raises
    ------
    unyt.exceptions.UnitParseError
        If a remaining source unit is unsupported by unyt.
    pint.DimensionalityError
        If a translated name has an incompatible source definition.

    Examples
    --------
    >>> quantity_to_unyt(Q_(12.0, "dalton"))
    unyt_quantity(12., 'dalton')
    """
    from unyt import Unit, UnitRegistry, unyt_array
    from unyt.unit_registry import default_unit_registry

    registry = quantity._REGISTRY
    destination = None
    for name in quantity._units:
        reference_name = next(
            (
                _UNYT_REFERENCE_UNITS[base]
                for _, base, _ in registry.parse_unit_name(name)
                if base in _UNYT_REFERENCE_UNITS
            ),
            None,
        )
        if reference_name is None:
            continue

        # Keep the Pint name and prefix scale for reversible unit translation.
        # Register it on this conversion's registry only.
        if destination is None:
            destination = UnitRegistry(
                lut=default_unit_registry.lut.copy(),
                add_default_symbols=False,
                unit_system=default_unit_registry.unit_system,
            )
        reference = Unit(reference_name)
        scale = registry.Quantity(1, name).to(reference_name).magnitude
        destination.add(name, float(scale) * reference.base_value, reference.dimensions)

    return unyt_array.from_pint(quantity, unit_registry=destination)


def unit_to_unyt(unit: pint.Unit) -> Any:
    """Transform a unit from a pint unit to a unyt unit.

    Parameters
    -----------
    unit : pint.Unit
        A unit.

    Returns
    -------
    unyt.Unit
        Equivalent unit, retaining atomic-mass and elementary-charge prefix scales.
    """

    from .api_unyt import get_unit as get_unyt_unit

    quantity = quantity_to_unyt(1.0 * unit)

    return get_unyt_unit(quantity)


## To astropy.units


def quantity_to_astropy_units(quantity: pint.Quantity):
    """Transform a pint quantity into an Astropy quantity.

    Parameters
    ----------
    quantity : pint.Quantity
        Input quantity in pint form.

    Returns
    -------
    astropy.units.Quantity
        Converted quantity in Astropy form.
    """

    from .api_astropy_unit import _CALORIE_NAME
    from .api_astropy_unit import _parse_unit as parse_astropy_unit
    from .api_astropy_unit import make_quantity as make_astropy_quantity

    if _CALORIE_NAME.search(str(quantity.units)):
        # Reuse the registry verifier before a named calorie crosses backends.
        quantity = normalize_registry(quantity)
        for name in quantity._units:
            if _CALORIE_NAME.search(name):
                expected = parse_astropy_unit(name).to("J")
                source_zero = quantity._REGISTRY.Quantity(0, name).to("joule").magnitude
                source_one = quantity._REGISTRY.Quantity(1, name).to("joule").magnitude
                if not isclose(source_zero, 0.0, abs_tol=1e-12) or not isclose(source_one, expected, rel_tol=1e-12):
                    raise UnitDefinitionError(unit=name, form="pint")

    value = get_value(quantity)
    if any(not float(power).is_integer() for power in quantity._units.values()):
        # Astropy expects its own syntax for roots. Translate each base
        # before applying the power, after the calorie checks above.
        astropy_unit = parse_astropy_unit("")
        for name, power in quantity._units.items():
            astropy_unit *= parse_astropy_unit(name) ** power
        return make_astropy_quantity(value, astropy_unit)
    unit_name = unit_to_string(get_unit(quantity))

    return make_astropy_quantity(value, unit_name)


def unit_to_astropy_units(unit: pint.Unit):
    """Transform a pint unit into an Astropy unit.

    Parameters
    ----------
    unit : pint.Unit
        Input unit in pint form.

    Returns
    -------
    astropy.units.UnitBase
        Converted unit in Astropy form.
    """

    from .api_astropy_unit import get_unit as get_astropy_unit

    quantity = quantity_to_astropy_units(1.0 * unit)

    return get_astropy_unit(quantity)


## To physipy


def quantity_to_physipy(quantity: pint.Quantity):
    """Transform a pint quantity into a physipy quantity."""
    from .api_physipy import quantity_to_physipy as _quantity_to_physipy

    return _quantity_to_physipy(quantity)


def unit_to_physipy(unit: pint.Unit):
    """Transform a pint unit into a physipy unit-like object."""
    from .api_physipy import unit_to_physipy as _unit_to_physipy

    return _unit_to_physipy(unit)


## To quantities


def quantity_to_quantities(quantity: pint.Quantity):
    """Transform a pint quantity into a quantities quantity."""
    from .api_quantities import quantity_to_quantities as _quantity_to_quantities

    return _quantity_to_quantities(quantity)


def unit_to_quantities(unit: pint.Unit):
    """Transform a pint unit into a quantities unit-like object."""
    from .api_quantities import unit_to_quantities as _unit_to_quantities

    return _unit_to_quantities(unit)
