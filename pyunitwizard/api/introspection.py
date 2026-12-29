"""Introspection helpers for PyUnitWizard quantities and units."""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING, Any, Dict, Optional

import numpy as np

from .. import forms, kernel
from .._private.exceptions import NotImplementedFormError
from .._private.quantity_or_unit import QuantityOrUnit
from .._private.smonitor.emitter import emit_probe_miss
from ..forms import (
    dict_dimensionality,
    dict_get_unit,
    dict_is_form,
    dict_is_quantity,
    dict_is_unit,
    dict_translate_unit,
)

if TYPE_CHECKING:  # pragma: no cover - circular import guard
    pass


from smonitor import signal

_TYPE_TO_FORM_CACHE: Dict[type, str] = {}
_DIMENSIONALITY_CACHE: Dict[tuple[str, Any], Dict[str, int]] = {}

# Whether a unit type can key a dict directly. This is a property of the type,
# not of the runtime configuration, so unlike the caches above it is never
# invalidated.
_UNIT_IS_HASHABLE: Dict[type, bool] = {}


def _cache_key_for_unit(unit: Any) -> Any:
    """Return the cheapest usable dictionary key for a unit.

    Rendering a unit is expensive on several backends -- a pint unit costs
    about 5.9 us to format against 0.16 us to hash -- and the dimensionality
    cache needs a key, not a name. Units that can key a dict do so directly;
    the rest fall back to their rendered form.

    Callers must first exclude units from foreign Pint registries. Comparing
    identically named units from different registries can raise ValueError.
    """

    unit_type = type(unit)
    hashable = _UNIT_IS_HASHABLE.get(unit_type)

    if hashable is None:
        try:
            hash(unit)
        except TypeError:
            hashable = False
        else:
            hashable = True
        _UNIT_IS_HASHABLE[unit_type] = hashable

    return unit if hashable else str(unit)


def _has_foreign_registry(obj: Any, form: str) -> bool:
    """Check ownership after form dispatch has loaded the relevant adapter."""
    if form == "pint":
        return obj._REGISTRY is not forms.api_pint.ureg
    if form == "openff.units":
        return obj._REGISTRY is not forms.api_openff_units.require_openff()
    return False


@lru_cache(maxsize=256)
def _target_unit_from_string(target_unit: str, form: str, parser: Optional[str]):
    from .construction import unit

    return unit(target_unit, form=form, parser=parser)


@lru_cache(maxsize=256)
def _target_unit_from_pint_registry(target_unit: str, registry):
    return registry.Unit(target_unit)


def _register_detected_form(form: str) -> str:
    if form not in ("string", "record") and form not in kernel.loaded_libraries:
        from pyunitwizard.configure import load_library

        load_library(form)
    return form


@signal(tags=["introspection"], exception_level="DEBUG")
def get_form(quantity_or_unit: QuantityOrUnit, raise_exception: bool = True) -> Optional[str]:
    """Returns the form of a quantity as a string.

    Parameters
    ---------
    quantity_or_unit : QuantityOrUnit
        A quanitity or a unit

    raise_exception : bool, default=True
        Whether to raise NotImplementedFormError if the form is not found.

    Returns
    -------
    {"string", "pint", "openmm.unit", "unyt", None}
        The form of the quantity
    """

    obj_type = type(quantity_or_unit)
    # OpenFF's dynamically generated classes may be named pint.Quantity/Unit.
    # The owning registry identifies the form without importing an optional backend.
    registry = getattr(quantity_or_unit, "_REGISTRY", None)
    if type(registry).__module__.startswith("openff.units"):
        return _register_detected_form("openff.units")
    if obj_type in _TYPE_TO_FORM_CACHE:
        return _TYPE_TO_FORM_CACHE[obj_type]

    if isinstance(quantity_or_unit, str):
        _TYPE_TO_FORM_CACHE[obj_type] = "string"
        return "string"

    if obj_type.__name__ == "QuantityRecord" and obj_type.__module__ == "pyunitwizard.record":
        _TYPE_TO_FORM_CACHE[obj_type] = "record"
        return "record"

    # Fast class name detection to avoid loading all libraries or calling many functions
    type_str = str(obj_type)
    if "pint" in type_str:
        _TYPE_TO_FORM_CACHE[obj_type] = "pint"
        return _register_detected_form("pint")
    if "openmm" in type_str:
        _TYPE_TO_FORM_CACHE[obj_type] = "openmm.unit"
        return _register_detected_form("openmm.unit")
    if "unyt" in type_str:
        _TYPE_TO_FORM_CACHE[obj_type] = "unyt"
        return _register_detected_form("unyt")
    if "astropy" in type_str:
        _TYPE_TO_FORM_CACHE[obj_type] = "astropy.units"
        return _register_detected_form("astropy.units")
    if "physipy" in type_str:
        _TYPE_TO_FORM_CACHE[obj_type] = "physipy"
        return _register_detected_form("physipy")
    if "quantities" in type_str:
        _TYPE_TO_FORM_CACHE[obj_type] = "quantities"
        return _register_detected_form("quantities")

    for form_name, aux_is_form in dict_is_form.items():
        if aux_is_form(quantity_or_unit):
            _TYPE_TO_FORM_CACHE[obj_type] = form_name
            return _register_detected_form(form_name)

    if raise_exception:
        raise NotImplementedFormError(form=type(quantity_or_unit))
    return None


@signal(tags=["introspection"], exception_level="DEBUG")
def is_quantity(quantity_or_unit: QuantityOrUnit, parser: Optional[str] = None) -> bool:
    """Check whether an object is a quantity

    Parameters
    ---------
    quantity_or_unit : QuantityOrUnit
        A quanitity or a unit

    parser :  {"unyt", "pint", "openmm.unit", "astropy.units"}, optional
        The parser for string quantities

    Returns
    -------
    bool
        False if it's not a quantity
    """

    from .conversion import convert  # Local import to avoid circular dependency

    probe_input = quantity_or_unit

    if isinstance(quantity_or_unit, str):
        try:
            quantity_or_unit = convert(quantity_or_unit, to_form=kernel.default_form, parser=parser)
            output = dict_is_quantity[kernel.default_form](quantity_or_unit)
        except Exception:
            emit_probe_miss(probe_input, "pyunitwizard.api.introspection.is_quantity")
            return False
    else:
        try:
            form = get_form(quantity_or_unit, raise_exception=False)
            if form is None:
                emit_probe_miss(probe_input, "pyunitwizard.api.introspection.is_quantity")
                return False
            output = dict_is_quantity[form](quantity_or_unit)
        except Exception:
            emit_probe_miss(probe_input, "pyunitwizard.api.introspection.is_quantity")
            return False

    if not output:
        emit_probe_miss(probe_input, "pyunitwizard.api.introspection.is_quantity")

    return output


@signal(tags=["introspection"], exception_level="DEBUG")
def is_unit(quantity_or_unit: QuantityOrUnit, parser: Optional[str] = None) -> bool:
    """Check whether an object is a unit

    Parameters
    ---------
    quantity_or_unit : QuantityOrUnit
        A quantity or a unit

    parser :  {"unyt", "pint", "openmm.unit", "astropy.units"}, optional
        The parser for string quantities

    Returns
    -------
    bool
        False if it's not a unit
    """

    from .conversion import convert  # Local import to avoid circular dependency
    from .extraction import get_value

    probe_input = quantity_or_unit

    if isinstance(quantity_or_unit, str):
        try:
            quantity_or_unit = convert(quantity_or_unit, parser=parser)
            value = get_value(quantity_or_unit)
            output = bool(np.ndim(value) == 0 and value == 1)
        except Exception:
            emit_probe_miss(probe_input, "pyunitwizard.api.introspection.is_unit")
            return False
    else:
        try:
            form = get_form(quantity_or_unit)
            output = dict_is_unit[form](quantity_or_unit)
        except Exception:
            emit_probe_miss(probe_input, "pyunitwizard.api.introspection.is_unit")
            return False

    if not output:
        emit_probe_miss(probe_input, "pyunitwizard.api.introspection.is_unit")

    return output


@signal(tags=["introspection"], exception_level="DEBUG")
def has_unit(
    quantity_or_unit: QuantityOrUnit,
    target_unit: Any,
    parser: Optional[str] = None,
) -> Optional[bool]:
    """Check whether an object already uses an exact target unit.

    This predicate inspects only unit metadata and never extracts or converts
    the magnitude. String quantities return ``None`` because answering for
    them requires parsing the input rather than inspecting existing metadata.

    Parameters
    ----------
    quantity_or_unit : QuantityOrUnit
        Quantity or unit whose current unit is inspected.
    target_unit : str or UnitLike
        Exact unit expected on the input object.
    parser : str, optional
        Parser used once when caching a string target unit.

    Returns
    -------
    bool or None
        ``True`` for an exact unit match, ``False`` for a different unit, and
        ``None`` when the input is textual and cannot be inspected cheaply.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> quantity = puw.quantity(1.0, "nanometer")
    >>> puw.has_unit(quantity, "nm")
    True
    """

    if isinstance(quantity_or_unit, str):
        return None

    object_type = type(quantity_or_unit)
    form = _TYPE_TO_FORM_CACHE.get(object_type)
    if form is None:
        form = get_form(quantity_or_unit)

    return unit_matches_target(unit_of(quantity_or_unit, form), form, target_unit, parser=parser)


def unit_of(quantity_or_unit: QuantityOrUnit, form: str):
    """Return the unit of an object whose form is already known.

    Parameters
    ----------
    quantity_or_unit : QuantityOrUnit
        Quantity or unit, in `form`.
    form : str
        Form of `quantity_or_unit`, already resolved by the caller.

    Returns
    -------
    UnitLike
        The object itself when it is a unit, otherwise its unit.
    """

    return quantity_or_unit if dict_is_unit[form](quantity_or_unit) else dict_get_unit[form](quantity_or_unit)


def unit_matches_target(
    source_unit: Any,
    form: str,
    target_unit: Any,
    parser: Optional[str] = None,
) -> Optional[bool]:
    """Compare an already-extracted unit against a target unit.

    This carries the whole tri-state contract of :func:`has_unit`; that
    function is the public, instrumented entry point onto it. Callers that
    test one object against several targets extract the source unit once and
    come here directly, rather than re-extracting it per target.

    Parameters
    ----------
    source_unit : UnitLike
        Unit already extracted from the object under test.
    form : str
        Form of `source_unit`.
    target_unit : str or UnitLike
        Unit expected on the object.
    parser : str, optional
        Parser used once when caching a string target unit.

    Returns
    -------
    bool or None
        ``True`` on an exact match, ``False`` on a different unit, and
        ``None`` when the comparison cannot be made cheaply.
    """

    if isinstance(target_unit, str) and form == "pint":
        registry = getattr(source_unit, "_REGISTRY", None)
        if registry is not None:
            try:
                target_unit = _target_unit_from_pint_registry(target_unit, registry)
            except (AttributeError, TypeError, ValueError):
                return None
    elif isinstance(target_unit, str):
        try:
            target_unit = _target_unit_from_string(target_unit, form, parser)
        except Exception:
            return None
    else:
        target_form = get_form(target_unit)
        if not dict_is_unit[target_form](target_unit):
            target_unit = dict_get_unit[target_form](target_unit)
        if target_form != form:
            target_unit = dict_translate_unit[target_form][form](target_unit)

    if form == "quantities":
        # Native equality can rescale units and even equate radians with
        # ratios. Exact matches require the original factors and exponents.
        return source_unit.dimensionality == target_unit.dimensionality

    try:
        comparison = source_unit == target_unit
        return bool(comparison)
    except (TypeError, ValueError):
        if form != "pint":
            return None
        registry = getattr(source_unit, "_REGISTRY", None)
        if registry is None:
            return None
        try:
            normalized_target = _target_unit_from_pint_registry(str(target_unit), registry)
            return bool(source_unit == normalized_target)
        except (AttributeError, TypeError, ValueError):
            return None


@signal(tags=["introspection"])
def get_dimensionality(quantity_or_unit: QuantityOrUnit) -> Dict[str, int]:
    """Return dimensional exponents for a quantity or unit.

    Parameters
    ----------
    quantity_or_unit : QuantityOrUnit
        Quantity or unit to inspect. String values are parsed when possible.

    Returns
    -------
    dict
        Mapping of fundamental dimensions to integer exponents.

    Raises
    ------
    NotImplementedFormError
        If the input form is not supported by current runtime adapters.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.get_dimensionality("1 nanometer")
    """

    from .conversion import convert

    if isinstance(quantity_or_unit, str):
        if is_quantity(quantity_or_unit):
            quantity_or_unit = convert(quantity_or_unit, to_type="quantity")
        elif is_unit(quantity_or_unit):
            quantity_or_unit = convert(quantity_or_unit, to_type="unit")

    form = get_form(quantity_or_unit)
    # An external registry may define its own units. Inspect them in place
    # without retaining that registry or comparing its units with local ones.
    if _has_foreign_registry(quantity_or_unit, form):
        return dict_dimensionality[form](quantity_or_unit)

    # The unit is only an ingredient of the cache key, so it is extracted
    # through the form dispatch already resolved above. Routing this through
    # the public `get_unit()` would re-enter `convert()` and resolve the same
    # form twice more, and it would render the unit in the default form while
    # the key states `form`.
    unit = quantity_or_unit if dict_is_unit[form](quantity_or_unit) else dict_get_unit[form](quantity_or_unit)
    cache_key = (form, _cache_key_for_unit(unit))

    cached = _DIMENSIONALITY_CACHE.get(cache_key)
    if cached is not None:
        return cached.copy()

    dim = dict_dimensionality[form](quantity_or_unit)
    _DIMENSIONALITY_CACHE[cache_key] = dict(dim)
    return dict(dim)


@signal(tags=["introspection"])
def is_dimensionless(quantity_or_unit: QuantityOrUnit) -> bool:
    """Check wheter a quantity or unit is dimensionless.

    Parameters
    ----------
    quantity_or_unit : QuantityOrUnit
        A quantity or a unit

    Returns
    -------
    bool
        Whether the quantity or unit is dimensionless.
    """

    dim = get_dimensionality(quantity_or_unit)
    for exponent in dim.values():
        if exponent != 0:
            return False
    return True


__all__ = [
    "_DIMENSIONALITY_CACHE",
    "_TYPE_TO_FORM_CACHE",
    "get_form",
    "is_quantity",
    "is_unit",
    "has_unit",
    "unit_matches_target",
    "unit_of",
    "get_dimensionality",
    "is_dimensionless",
]
