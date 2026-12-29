from math import isclose
from typing import Any, Dict, Union

from pyunitwizard._private.exceptions import LibraryNotFoundError, LibraryWithoutParserError, UnitDefinitionError
from pyunitwizard._private.quantity_or_unit import ArrayLike

try:
    import quantities as pq
    from quantities.quantity import Quantity as QuantitiesQuantity
    from quantities.unitquantity import UnitQuantity
except Exception as exc:  # pragma: no cover - optional dependency
    raise LibraryNotFoundError(library="quantities") from exc

form_name = "quantities"
parser = False

_PLANE_ANGLES = (pq.rad, pq.deg, pq.mrad, pq.urad, pq.turn, pq.grad, pq.arcmin, pq.arcsec)


def _is_quantity_obj(obj: Any) -> bool:
    return isinstance(obj, QuantitiesQuantity)


def is_form(quantity_or_unit: Any) -> bool:
    return _is_quantity_obj(quantity_or_unit)


def is_unit(quantity_or_unit: Any) -> bool:
    return isinstance(quantity_or_unit, UnitQuantity) or (
        _is_quantity_obj(quantity_or_unit) and getattr(quantity_or_unit, "_pyunitwizard_unit", False)
    )


def is_quantity(quantity_or_unit: Any) -> bool:
    return _is_quantity_obj(quantity_or_unit) and not is_unit(quantity_or_unit)


def dimensionality(quantity_or_unit: QuantitiesQuantity) -> Dict[str, int]:
    from .api_pint import dimensionality as dimensionality_pint

    return dimensionality_pint(quantity_to_pint(quantity_or_unit))


def compatibility(quantity_or_unit_1: QuantitiesQuantity, quantity_or_unit_2: QuantitiesQuantity) -> bool:
    if _angle_power(quantity_or_unit_1) != _angle_power(quantity_or_unit_2):
        return False
    return dimensionality(quantity_or_unit_1) == dimensionality(quantity_or_unit_2)


def make_quantity(value: Union[int, float, ArrayLike], unit: Union[str, QuantitiesQuantity]) -> QuantitiesQuantity:
    from .api_pint import make_quantity as make_pint_quantity

    if not _is_quantity_obj(unit):
        pint_quantity = make_pint_quantity(value, unit)
        return quantity_to_quantities(pint_quantity)
    return value * unit


def get_value(quantity: QuantitiesQuantity) -> Union[int, float, ArrayLike]:
    return quantity.magnitude


def get_unit(quantity: QuantitiesQuantity) -> QuantitiesQuantity:
    if is_unit(quantity):
        return quantity
    # quantities represents compound units and measurements of one with the
    # same type. Mark only the fresh unit returned by this explicit extraction.
    unit = quantity.units
    unit._pyunitwizard_unit = True
    return unit


def change_value(quantity: QuantitiesQuantity, value: Union[int, float, ArrayLike]) -> QuantitiesQuantity:
    return make_quantity(value, get_unit(quantity))


def convert(quantity_or_unit: QuantitiesQuantity, unit: Union[str, QuantitiesQuantity]) -> QuantitiesQuantity:
    from .api_pint import convert as pint_convert

    pint_quantity = quantity_to_pint(quantity_or_unit)
    pint_target = unit_to_pint(unit) if not isinstance(unit, str) else unit
    pint_converted = pint_convert(pint_quantity, pint_target)
    converted = quantity_to_quantities(pint_converted)
    return get_unit(converted) if is_unit(quantity_or_unit) else converted


def string_to_quantity(string: str):
    raise LibraryWithoutParserError(library="quantities")


def string_to_unit(string: str):
    raise LibraryWithoutParserError(library="quantities")


def quantity_to_string(quantity: QuantitiesQuantity) -> str:
    return str(quantity)


def unit_to_string(unit: QuantitiesQuantity) -> str:
    if isinstance(unit, UnitQuantity):
        return str(unit.symbol)
    return str(unit.dimensionality)


def _angle_power(value: QuantitiesQuantity) -> float:
    # Native equality treats a radian as one dimensionless unit. Only count
    # explicit angular factors, before simplification removes their names.
    power = 0
    for factor, exponent in value.dimensionality.items():
        if factor is pq.sr:
            power += 2 * exponent
        elif any(factor is angle for angle in _PLANE_ANGLES):
            power += exponent
    return power


def _simplified_to_pint(value: QuantitiesQuantity):
    from .api_pint import ureg

    simplified = value.simplified
    unit = ureg.Unit(str(simplified.dimensionality))
    power = _angle_power(value)
    if power:
        # The magnitude already includes the conversion from degrees.
        unit *= ureg.radian**power
    return ureg.Quantity(simplified.magnitude, unit)


def quantity_to_pint(quantity_or_unit: QuantitiesQuantity):
    from .api_pint import make_quantity as make_pint_quantity

    if is_unit(quantity_or_unit):
        return make_pint_quantity(1.0, unit_to_string(quantity_or_unit))

    return _simplified_to_pint(quantity_or_unit)


def unit_to_pint(unit: QuantitiesQuantity):
    from .api_pint import get_unit as get_pint_unit

    return get_pint_unit(quantity_to_pint(unit))


def _matching_unit(unit):
    """Select a native unit only when it preserves the source scale."""
    from .api_pint import ureg

    result = None
    for name, power in unit._units.items():
        factor = getattr(pq, name, None)
        if not isinstance(factor, UnitQuantity) or factor is pq.dimensionless:
            return None
        if power != 1:
            factor = factor**power
        result = factor if result is None else result * factor
    if result is None:
        return pq.dimensionless

    reference = ureg.Quantity(1.0, unit).to_base_units()
    native = _simplified_to_pint(result).to_base_units()
    if reference.units == native.units and isclose(reference.magnitude, native.magnitude, rel_tol=1e-12):
        return result
    return None


def quantity_to_quantities(quantity):
    native = _matching_unit(quantity.units)
    if native is not None:
        return pq.Quantity(quantity.magnitude, units=native)
    # A measurement can carry an otherwise unrepresentable scale in its value.
    base = quantity.to_base_units()
    return pq.Quantity(base.magnitude, units=f"{base.units:~}")


def unit_to_quantities(unit):
    from .api_pint import normalize_registry

    native = _matching_unit(normalize_registry(unit))
    if native is None:
        raise UnitDefinitionError(unit=str(unit), form=form_name)
    return get_unit(native)


def quantity_to_openmm_unit(quantity: QuantitiesQuantity):
    from .api_pint import quantity_to_openmm_unit as pint_to_openmm

    return pint_to_openmm(quantity_to_pint(quantity))


def unit_to_openmm_unit(unit: QuantitiesQuantity):
    from .api_openmm_unit import get_unit as get_openmm_unit

    quantity = quantity_to_openmm_unit(unit)
    return get_openmm_unit(quantity)


def quantity_to_unyt(quantity: QuantitiesQuantity):
    from .api_pint import quantity_to_unyt as pint_to_unyt

    return pint_to_unyt(quantity_to_pint(quantity))


def unit_to_unyt(unit: QuantitiesQuantity):
    from .api_unyt import get_unit as get_unyt_unit

    quantity = quantity_to_unyt(unit)
    return get_unyt_unit(quantity)


def quantity_to_astropy_units(quantity: QuantitiesQuantity):
    from .api_pint import quantity_to_astropy_units as pint_to_astropy

    return pint_to_astropy(quantity_to_pint(quantity))


def unit_to_astropy_units(unit: QuantitiesQuantity):
    from .api_astropy_unit import get_unit as get_astropy_unit

    quantity = quantity_to_astropy_units(unit)
    return get_astropy_unit(quantity)


def quantity_to_physipy(quantity: QuantitiesQuantity):
    from .api_pint import quantity_to_physipy as pint_to_physipy

    return pint_to_physipy(quantity_to_pint(quantity))


def unit_to_physipy(unit: QuantitiesQuantity):
    from .api_physipy import get_unit as get_physipy_unit

    quantity = quantity_to_physipy(unit)
    return get_physipy_unit(quantity)
