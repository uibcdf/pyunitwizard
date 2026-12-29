import re
from contextlib import contextmanager
from math import isclose
from threading import RLock
from typing import Any, Dict, Union

from pyunitwizard._private.exceptions import LibraryNotFoundError, UnitDefinitionError, UnsupportedRepresentationError
from pyunitwizard._private.object_rows import is_object_row_array
from pyunitwizard._private.quantity_or_unit import ArrayLike

try:
    from astropy import units as astropy_units
except Exception as exc:  # pragma: no cover - handled through exception
    raise LibraryNotFoundError(library="astropy") from exc

AstropyQuantity = astropy_units.Quantity
AstropyUnitBase = astropy_units.UnitBase

form_name = "astropy.units"
parser = True

_CALORIE_NAME = re.compile(r"(?<![A-Za-z_])(?:kilocalorie|calorie|kcal|cal)(?![A-Za-z_])")
_CALORIE_LOCK = RLock()


@contextmanager
def _calorie_context(value):
    """Enable only native caloric units for this parse, then restore Astropy."""
    if isinstance(value, str) and _CALORIE_NAME.search(value):
        # Astropy's supported unit contexts are process-wide. Serialize our
        # writers and never permanently enable the entire imperial namespace.
        with _CALORIE_LOCK:
            native_units = [astropy_units.imperial.cal, astropy_units.imperial.kcal]
            # Astropy pushes a registry before validating aliases. Refuse a
            # conflict first, so a failing context constructor cannot leak it.
            for unit in native_units:
                for name in unit.names:
                    try:
                        existing = astropy_units.Unit(name)
                    except ValueError:
                        continue
                    if existing != unit:
                        raise UnitDefinitionError(unit=name, form="astropy.units")
            with astropy_units.add_enabled_units(native_units):
                yield
    else:
        yield


def _check_calorie_definition(unit):
    """Refuse a named calorie with a different physical meaning."""
    meanings = {"cal": 4.184, "calorie": 4.184, "kcal": 4184.0, "kilocalorie": 4184.0}
    for base in unit.bases:
        name = base.to_string()
        if name in meanings:
            if not base.is_equivalent(astropy_units.J) or not isclose(
                base.to(astropy_units.J), meanings[name], rel_tol=1e-12, abs_tol=0.0
            ):
                raise UnitDefinitionError(unit=name, form="astropy.units")


def _parse_unit(unit):
    with _calorie_context(unit):
        result = astropy_units.Unit(unit)
    _check_calorie_definition(result)
    return result


# is_form = {
#    AstropyQuantity: form_name,
#    AstropyUnitBase: form_name,
# }


def is_form(quantity_or_unit: Any) -> bool:
    """Check whether an object belongs to Astropy form.

    Parameters
    ----------
    quantity_or_unit : Any
        Candidate object.

    Returns
    -------
    bool
        ``True`` if the object is an Astropy quantity or unit.
    """
    return is_quantity(quantity_or_unit) or is_unit(quantity_or_unit)


def _to_unit(quantity_or_unit: Union[AstropyQuantity, AstropyUnitBase]) -> AstropyUnitBase:
    if is_quantity(quantity_or_unit):
        return get_unit(quantity_or_unit)
    if is_unit(quantity_or_unit):
        return quantity_or_unit
    raise TypeError("Expected an astropy quantity or unit")


def is_quantity(quantity_or_unit: Any) -> bool:
    """Check whether an object is an Astropy quantity.

    Parameters
    ----------
    quantity_or_unit : Any
        Candidate object.

    Returns
    -------
    bool
        ``True`` when the object is ``astropy.units.Quantity``.
    """
    return isinstance(quantity_or_unit, AstropyQuantity)


def is_unit(quantity_or_unit: Any) -> bool:
    """Check whether an object is an Astropy unit.

    Parameters
    ----------
    quantity_or_unit : Any
        Candidate object.

    Returns
    -------
    bool
        ``True`` when the object is ``astropy.units.UnitBase``.
    """
    return isinstance(quantity_or_unit, AstropyUnitBase)


_dimensions_translator = {
    "m": "[L]",
    "kg": "[M]",
    "s": "[T]",
    "K": "[K]",
    "mol": "[mol]",
    "A": "[A]",
    "cd": "[Cd]",
}


def _angle_power(unit: AstropyUnitBase) -> float:
    parts = unit.decompose(bases=astropy_units.si.bases)
    return next((float(power) for base, power in zip(parts.bases, parts.powers) if base == astropy_units.rad), 0)


def dimensionality(quantity_or_unit: Union[AstropyQuantity, AstropyUnitBase]) -> Dict[str, float]:
    """Return dimensional exponents for an Astropy quantity or unit.

    Parameters
    ----------
    quantity_or_unit : astropy.units.Quantity or astropy.units.UnitBase
        Input quantity or unit.

    Returns
    -------
    dict
        Mapping of fundamental dimensions to exponents.
    """
    unit = _to_unit(quantity_or_unit)
    decomposed = unit.decompose(bases=astropy_units.si.bases)
    dimensionality_dict = {"[L]": 0, "[M]": 0, "[T]": 0, "[K]": 0, "[mol]": 0, "[A]": 0, "[Cd]": 0}

    for base, power in zip(decomposed.bases, decomposed.powers):
        if base == astropy_units.rad:
            continue
        key = _dimensions_translator.get(base.to_string())
        if key is None:
            raise ValueError(f"Unrecognized base unit: {base.to_string()} in {unit}")
        dimensionality_dict[key] += float(power)
    return dimensionality_dict


def compatibility(
    quantity_or_unit_1: Union[AstropyQuantity, AstropyUnitBase],
    quantity_or_unit_2: Union[AstropyQuantity, AstropyUnitBase],
) -> bool:
    """Check dimensional compatibility between two Astropy objects.

    Parameters
    ----------
    quantity_or_unit_1 : astropy.units.Quantity or astropy.units.UnitBase
        First input.
    quantity_or_unit_2 : astropy.units.Quantity or astropy.units.UnitBase
        Second input.

    Returns
    -------
    bool
        ``True`` when both objects are equivalent.
    """
    unit_1 = _to_unit(quantity_or_unit_1)
    unit_2 = _to_unit(quantity_or_unit_2)
    return unit_1.is_equivalent(unit_2)


def make_quantity(value: Union[int, float, ArrayLike], unit: Union[str, AstropyUnitBase]) -> AstropyQuantity:
    """Create an Astropy quantity from value and unit.

    Parameters
    ----------
    value : int or float or ArrayLike
        Quantity value.
    unit : str or astropy.units.UnitBase
        Unit definition.

    Returns
    -------
    astropy.units.Quantity
        Constructed quantity.

    Raises
    ------
    UnsupportedRepresentationError
        Astropy refuses an object array containing numeric row arrays.
    """
    unit_obj = _parse_unit(unit)
    try:
        return astropy_units.Quantity(value, unit_obj)
    except (TypeError, ValueError, IndexError) as exc:
        if is_object_row_array(value):
            raise UnsupportedRepresentationError(form=form_name, operation="construct") from exc
        raise


def get_value(quantity: AstropyQuantity) -> Union[int, float, ArrayLike]:
    """Return numeric value of an Astropy quantity.

    Parameters
    ----------
    quantity : astropy.units.Quantity
        Input quantity.

    Returns
    -------
    int or float or ArrayLike
        Numeric magnitude.
    """
    return quantity.value


def get_unit(quantity: AstropyQuantity) -> AstropyUnitBase:
    """Return unit of an Astropy quantity.

    Parameters
    ----------
    quantity : astropy.units.Quantity
        Input quantity.

    Returns
    -------
    astropy.units.UnitBase
        Quantity unit.
    """
    return quantity.unit


def change_value(quantity: AstropyQuantity, value: Union[int, float, ArrayLike]) -> AstropyQuantity:
    """Return an Astropy quantity with updated value and preserved unit.

    Parameters
    ----------
    quantity : astropy.units.Quantity
        Input quantity.
    value : int or float or ArrayLike
        New value.

    Returns
    -------
    astropy.units.Quantity
        Quantity with replaced value and same unit.
    """
    return make_quantity(value, get_unit(quantity))


def convert(quantity: AstropyQuantity, unit: Union[str, AstropyUnitBase]) -> AstropyQuantity:
    """Convert an Astropy quantity to another unit.

    Parameters
    ----------
    quantity : astropy.units.Quantity
        Input quantity.
    unit : str or astropy.units.UnitBase
        Target unit.

    Returns
    -------
    astropy.units.Quantity
        Converted quantity.
    """
    unit_obj = _parse_unit(unit)
    return quantity.to(unit_obj)


# Parser


def string_to_quantity(string: str) -> AstropyQuantity:
    """Parse a string into an Astropy quantity.

    Parameters
    ----------
    string : str
        Input quantity string.

    Returns
    -------
    astropy.units.Quantity
        Parsed quantity.
    """
    with _calorie_context(string):
        result = astropy_units.Quantity(string)
    _check_calorie_definition(result.unit)
    return result


def string_to_unit(string: str) -> AstropyUnitBase:
    """Parse a string into an Astropy unit.

    Parameters
    ----------
    string : str
        Input unit string.

    Returns
    -------
    astropy.units.UnitBase
        Parsed unit.
    """
    return _parse_unit(string)


# To string


def quantity_to_string(quantity: AstropyQuantity) -> str:
    """Convert an Astropy quantity to string form.

    Parameters
    ----------
    quantity : astropy.units.Quantity
        Input quantity.

    Returns
    -------
    str
        Quantity represented as string.
    """
    return str(quantity)


def unit_to_string(unit: AstropyUnitBase) -> str:
    """Convert an Astropy unit to string form.

    Parameters
    ----------
    unit : astropy.units.UnitBase
        Input unit.

    Returns
    -------
    str
        Unit represented as string.
    """
    return unit.to_string()


# To pint


def quantity_to_pint(quantity: AstropyQuantity):
    """Convert an Astropy quantity to a pint quantity.

    Parameters
    ----------
    quantity : astropy.units.Quantity
        Input quantity.

    Returns
    -------
    pint.Quantity
        Quantity in pint backend.
    """
    from .api_pint import make_quantity as make_pint_quantity

    value = get_value(quantity)
    unit = get_unit(quantity)
    _check_calorie_definition(unit)
    if unit.scale == 1 and any(not float(power).is_integer() for power in unit.powers):
        from .api_pint import _power_expression

        factors = (
            ("angstrom" if base == astropy_units.angstrom else base.to_string(), power)
            for base, power in zip(unit.bases, unit.powers)
        )
        return make_pint_quantity(value, _power_expression(factors))
    # Astropy's canonical spelling is capitalized; Pint uses the lowercase name.
    unit_name = "angstrom" if unit == astropy_units.angstrom else unit_to_string(unit)
    return make_pint_quantity(value, unit_name)


def unit_to_pint(unit: AstropyUnitBase):
    """Convert an Astropy unit to a pint unit.

    Parameters
    ----------
    unit : astropy.units.UnitBase
        Input unit.

    Returns
    -------
    pint.Unit
        Unit in pint backend.
    """
    from .api_pint import get_unit as get_pint_unit

    quantity = quantity_to_pint(1.0 * unit)
    return get_pint_unit(quantity)


# To openmm.unit


def quantity_to_openmm_unit(quantity: AstropyQuantity):
    """Convert an Astropy quantity to an OpenMM quantity.

    Parameters
    ----------
    quantity : astropy.units.Quantity
        Input quantity.

    Returns
    -------
    openmm.unit.Quantity
        Quantity in OpenMM backend.
    """
    from .api_pint import quantity_to_openmm_unit as pint_to_openmm_unit

    pint_quantity = quantity_to_pint(quantity)
    return pint_to_openmm_unit(pint_quantity)


def unit_to_openmm_unit(unit: AstropyUnitBase):
    """Convert an Astropy unit to an OpenMM unit.

    Parameters
    ----------
    unit : astropy.units.UnitBase
        Input unit.

    Returns
    -------
    openmm.unit.Unit
        Unit in OpenMM backend.
    """
    from .api_openmm_unit import get_unit as get_openmm_unit

    quantity = quantity_to_openmm_unit(1.0 * unit)
    return get_openmm_unit(quantity)


# To unyt


def quantity_to_unyt(quantity: AstropyQuantity):
    """Convert an Astropy quantity to a unyt quantity.

    Parameters
    ----------
    quantity : astropy.units.Quantity
        Input quantity.

    Returns
    -------
    unyt.unyt_array or unyt.unyt_quantity
        Quantity in unyt backend.
    """
    from .api_pint import quantity_to_unyt as pint_to_unyt

    pint_quantity = quantity_to_pint(quantity)
    return pint_to_unyt(pint_quantity)


def unit_to_unyt(unit: AstropyUnitBase):
    """Convert an Astropy unit to a unyt unit.

    Parameters
    ----------
    unit : astropy.units.UnitBase
        Input unit.

    Returns
    -------
    unyt.Unit
        Unit in unyt backend.
    """
    from .api_unyt import get_unit as get_unyt_unit

    quantity = quantity_to_unyt(1.0 * unit)
    return get_unyt_unit(quantity)
