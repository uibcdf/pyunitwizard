"""Conversion helpers bridging between different quantity backends."""

from __future__ import annotations

import inspect
import logging
from copy import copy
from functools import lru_cache
from typing import Any, Optional, Union

import numpy as np
import smonitor
from smonitor import signal

from .. import kernel
from .._private.exceptions import ArgumentError as BadCallError
from .._private.forms import digest_to_form
from .._private.parsers import digest_parser
from .._private.quantity_or_unit import QuantityOrUnit
from ..forms import (
    dict_convert,
    dict_get_unit,
    dict_get_value,
    dict_is_unit,
    dict_make_quantity,
    dict_translate_quantity,
    dict_translate_unit,
)
from ..parse import parse as _parse
from .introspection import get_form, has_unit

_LOGGER = logging.getLogger(__name__)
_REDUNDANT_CONVERSION_FALLBACK_EMITTED = False


def _convert_to_unit(quantity, unit, form, *, native_pint):
    if form == "pint" and native_pint:
        return dict_convert[form](quantity, unit, _use_exact_lengths=True)
    return dict_convert[form](quantity, unit)


def _external_callsite() -> str:
    frame = inspect.currentframe()
    try:
        frame = frame.f_back
        while frame is not None:
            module_name = str(frame.f_globals.get("__name__", ""))
            if not (
                module_name.startswith("pyunitwizard")
                or module_name.startswith("smonitor")
                or module_name.startswith("depdigest")
            ):
                return f"{module_name}:{frame.f_code.co_name}:{frame.f_lineno}"
            frame = frame.f_back
    finally:
        del frame
    return "unknown"


def _record_redundant_conversion(
    *,
    form_in: str,
    to_unit: Any,
    to_form: Optional[str],
    to_type: Optional[str],
) -> None:
    global _REDUNDANT_CONVERSION_FALLBACK_EMITTED

    capture_allowed = False
    policy = None
    callsite = "unknown"
    try:
        # Older supported SMonitor versions only have the global enable switch.
        get_policy = getattr(smonitor, "get_capture_policy", None)
        if get_policy is not None:
            policy = get_policy()
            if not (policy.inherited_context and policy.extra):
                return
        capture_allowed = True
        manager = smonitor.get_manager()
        if not manager.enabled:
            return

        callsite = _external_callsite()
        manager.record_redundant_conversion(
            callsite,
            form_in=form_in,
            to_unit=str(to_unit) if to_unit is not None else None,
            to_form=to_form,
            to_type=to_type,
        )
    except Exception as exc:
        if capture_allowed and not _REDUNDANT_CONVERSION_FALLBACK_EMITTED:
            detail = exc if policy is None or policy.exception_text else type(exc).__name__
            _LOGGER.warning(
                "Failed to record redundant-conversion telemetry (caller=%s, signal=redundant_conversion): %s",
                callsite,
                detail,
            )
            _REDUNDANT_CONVERSION_FALLBACK_EMITTED = True


# Backend availability is not declared here. `convert()` imports no backend:
# every route that needs one goes through `digest_form()` -> `load_library()`,
# which raises before the backend is touched. The form-to-library table lives
# in `pyunitwizard/_depdigest.py` (`LIBRARIES` and `MAPPING`), which is what
# DepDigest actually reads. See `devguide/dependency_declaration_placement.md`.
@signal(tags=["conversion"], exception_level="DEBUG")
def convert(
    quantity_or_unit: Any,
    to_unit: Optional[str] = None,
    to_form: Optional[str] = None,
    parser: Optional[str] = None,
    to_type: Optional[str] = "quantity",
) -> Union[QuantityOrUnit, float, np.ndarray]:
    """Convert a quantity or unit across unit systems, forms, and output types.

    Parameters
    ----------
    quantity_or_unit : Any
        Input quantity or unit to convert. It can be any supported runtime form,
        including strings when a compatible parser is configured.
    to_unit : str, optional
        Target unit. When provided, the quantity is converted to this unit before
        returning.
    to_form : {"unyt", "pint", "openmm.unit", "astropy.units", "openff.units", "string", "record"}, optional
        Target backend form. If omitted, the input form is preserved. ``"record"`` is
        the inert interchange form (:class:`pyunitwizard.record.QuantityRecord`).
    parser : {"pint", "openmm.unit", "astropy.units"}, optional
        Parser used when `quantity_or_unit` or `to_unit` is provided as a string.
    to_type : {"quantity", "unit", "value"}, optional, default="quantity"
        Output type to return.

    Returns
    -------
    QuantityOrUnit or float or numpy.ndarray
        Converted object in the requested unit/form/type.

    Raises
    ------
    BadCallError
        If `to_type` is not one of ``"quantity"``, ``"unit"``, or ``"value"``.

    Notes
    -----
    Conversions within PyUnitWizard's Pint registry between verified standard
    nanometer, angstrom and picometer units round once for binary64 magnitudes.
    This applies to float64 arrays and to integer scalars exactly representable
    in binary64. Other conversions use the selected backend's arithmetic.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> q = puw.quantity(1.0, "nanometer")
    >>> puw.convert(q, to_unit="angstrom")
    """

    output = None

    form_in = get_form(quantity_or_unit)
    native_pint = False
    if form_in == "pint":
        from ..forms import api_pint

        # Registry normalization can accept approximately matching definitions.
        # Keep that provenance before it rebuilds a foreign quantity in our registry.
        native_pint = quantity_or_unit._REGISTRY is api_pint.ureg
        # The record adapter calls convert again with a Pint destination.
        # Give that call the original registry so it can make the same choice.
        if to_form != "record":
            quantity_or_unit = api_pint.normalize_registry(quantity_or_unit)
    elif form_in == "openff.units":
        from ..forms import api_openff_units

        quantity_or_unit = api_openff_units.normalize_registry(quantity_or_unit)

    # --- High Performance Fast Path ---
    if form_in != "string" and to_unit is None and to_form is None and to_type == "quantity":
        _record_redundant_conversion(
            form_in=form_in,
            to_unit=to_unit,
            to_form=to_form,
            to_type=to_type,
        )
        return quantity_or_unit

    to_form = digest_to_form(to_form, form_in)

    if form_in != "string" and to_unit is None and form_in == to_form and to_type == "quantity":
        _record_redundant_conversion(
            form_in=form_in,
            to_unit=to_unit,
            to_form=to_form,
            to_type=to_type,
        )
        return quantity_or_unit

    if form_in == "record" or to_form == "record":
        from ..record import _convert_with_records

        return _convert_with_records(
            quantity_or_unit,
            form_in=form_in,
            to_unit=to_unit,
            to_form=to_form,
            parser=parser,
            to_type=to_type,
        )

    exact_unit_fast_path_is_eligible = (
        form_in != "string" and to_unit is not None and form_in == to_form and to_type == "quantity"
    )
    parser = digest_parser(parser)

    if exact_unit_fast_path_is_eligible:
        if has_unit(quantity_or_unit, to_unit, parser=parser) is True:
            _record_redundant_conversion(
                form_in=form_in,
                to_unit=to_unit,
                to_form=to_form,
                to_type=to_type,
            )
            return quantity_or_unit
    # ----------------------------------
    if to_type not in ["unit", "value", "quantity"]:
        raise BadCallError(argument="to_type")

    target_unit_form = None
    if isinstance(to_unit, str):
        to_unit = _parse_unit_string(to_unit, parser=parser, to_form=to_form)
        target_unit_form = to_form

    if form_in == "string":
        if to_form == "string":
            if to_type == "unit":
                unit = _parse_unit_string(quantity_or_unit, parser=parser, to_form=parser)
                output = dict_make_quantity[parser](1, unit)
            else:
                output = _parse(quantity_or_unit, parser=parser, to_form=parser)

            if to_unit is not None:
                output = _convert_to_unit(output, to_unit, parser, native_pint=parser == "pint")
            if to_type == "unit":
                if not dict_is_unit[parser](output):
                    output = dict_get_unit[parser](output)
                output = dict_translate_quantity[parser]["string"](output)
            elif to_type == "value":
                output = dict_get_value[parser](output)
                output = str(output)
            else:
                output = dict_translate_quantity[parser]["string"](output)
        else:
            if to_type == "unit":
                unit = _parse_unit_string(quantity_or_unit, parser=parser, to_form=to_form)
                if to_form == parser == "pint" and to_unit is None:
                    # A native unit needs no intermediate quantity of magnitude one.
                    # Return a fresh wrapper around the cached unit definition.
                    return copy(unit)
                output = dict_make_quantity[to_form](1, unit)
            else:
                output = _parse(quantity_or_unit, parser=parser, to_form=to_form)

            if to_unit is not None:
                output = _convert_to_unit(output, to_unit, to_form, native_pint=parser == "pint")
            if to_type == "unit":
                if not dict_is_unit[to_form](output):
                    output = dict_get_unit[to_form](output)
            elif to_type == "value":
                output = dict_get_value[to_form](output)
    else:
        if to_form == "string":
            output = quantity_or_unit

            if to_unit is not None:
                output = _convert_to_unit(output, to_unit, form_in, native_pint=native_pint)

            if to_type == "unit":
                if not dict_is_unit[form_in](output):
                    output = dict_get_unit[form_in](output)
                output = dict_translate_unit[form_in]["string"](output)
            elif to_type == "value":
                output = dict_get_value[form_in](output)
                output = str(output)
            else:
                if dict_is_unit[form_in](output):
                    output = dict_translate_quantity[form_in]["string"](output)
                else:
                    magnitude = dict_get_value[form_in](output)
                    if np.ndim(magnitude):
                        # NumPy's display omits commas and obeys global precision
                        # settings; neither is suitable for a parseable round trip.
                        unit = dict_get_unit[form_in](output)
                        unit_text = dict_translate_unit[form_in]["string"](unit)
                        output = f"{np.asarray(magnitude).tolist()!r} {unit_text}"
                    else:
                        output = dict_translate_quantity[form_in]["string"](output)
        else:
            if form_in == to_form:
                output = quantity_or_unit
            else:
                if dict_is_unit[form_in](quantity_or_unit):
                    output = dict_translate_unit[form_in][to_form](quantity_or_unit)
                else:
                    output = dict_translate_quantity[form_in][to_form](quantity_or_unit)

            if to_unit is not None:
                unit_form = target_unit_form or get_form(to_unit)
                if unit_form != to_form:
                    to_unit = dict_translate_unit[unit_form][to_form](to_unit)
                output = _convert_to_unit(output, to_unit, to_form, native_pint=native_pint and unit_form == "pint")

            if to_type == "unit":
                if not dict_is_unit[to_form](output):
                    output = dict_get_unit[to_form](output)
            elif to_type == "value":
                output = dict_get_value[to_form](output)

    return output


@signal(tags=["conversion"], exception_level="DEBUG")
def conversion_factor(
    from_unit: str,
    to_unit: str,
    parser: Optional[str] = None,
) -> float:
    """Return the multiplicative factor converting magnitudes between two units.

    The returned floating-point factor ``s`` approximates the scale in
    ``value_in_to_unit = s * value_in_from_unit``. Multiplying by it can round
    differently from converting the original magnitude with :func:`convert`.
    It is computed once per ``(from_unit, to_unit, parser, default_form)`` and cached,
    so repeated calls in hot loops avoid constructing a quantity on every conversion.
    This is the fast path for converting bare magnitudes; for full quantities (or
    one-off conversions) use :func:`convert`.

    Only offset-free (purely multiplicative) unit pairs are supported. Affine pairs,
    such as ``degC`` -> ``kelvin``, carry an additive offset that no single factor can
    express; those raise :class:`BadCallError` and must go through :func:`convert`.

    Parameters
    ----------
    from_unit : str
        Source unit of the magnitude.
    to_unit : str
        Target unit of the magnitude.
    parser : {"pint", "openmm.unit", "astropy.units"}, optional
        Parser used to interpret the unit strings.

    Returns
    -------
    float
        The multiplicative conversion factor.

    Raises
    ------
    BadCallError
        If the unit pair is affine (offset-bearing).

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.conversion_factor('nm', 'angstroms')
    10.0
    """

    resolved_parser = digest_parser(parser)
    cache = kernel.conversion_factor_cache
    key = (from_unit, to_unit, resolved_parser, kernel.default_form)
    cached = cache.get(key)
    if cached is not None:
        return cached

    from .construction import quantity

    offset = float(
        convert(
            quantity(0.0, from_unit, parser=resolved_parser),
            to_unit=to_unit,
            parser=resolved_parser,
            to_type="value",
        )
    )
    unit_value = float(
        convert(
            quantity(1.0, from_unit, parser=resolved_parser),
            to_unit=to_unit,
            parser=resolved_parser,
            to_type="value",
        )
    )
    if not np.isclose(offset, 0.0):
        raise BadCallError(
            f"conversion_factor requires offset-free units; '{from_unit}' -> "
            f"'{to_unit}' is affine. Use convert() for offset-bearing units."
        )

    factor = unit_value - offset
    cache[key] = factor
    return factor


@signal(tags=["conversion"], exception_level="DEBUG")
def to_string(
    quantity_or_unit: Any,
    to_unit: Optional[str] = None,
    parser: Optional[str] = None,
) -> str:
    """Return a quantity or unit converted to string form.

    Parameters
    ----------
    quantity_or_unit : Any
        Input quantity or unit to convert.
    to_unit : str, optional
        Target unit expressed as string.
    parser : {"pint", "openmm.unit", "astropy.units"}, optional
        Parser used when string inputs require explicit parsing.

    Returns
    -------
    str
        Quantity or unit represented in string form.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> q = puw.quantity(1.0, "nanometer")
    >>> puw.to_string(q, to_unit="angstrom")
    """

    return convert(
        quantity_or_unit,
        to_unit=to_unit,
        to_form="string",
        parser=parser,
        to_type="quantity",
    )


__all__ = ["convert", "conversion_factor", "to_string"]


@lru_cache(maxsize=256)
def _parse_unit_string(unit_string: str, parser: str, to_form: str):
    """Parse a unit string robustly across parsers.

    Some parsers (notably astropy) require a numeric prefix to parse a
    quantity-like string. We first try the raw unit string and then fallback to
    a ``"1 <unit>"`` quantity form to extract the unit token.

    Memoized because units are immutable and a conversion target is normally
    the same handful of strings over and over: resolving ``"angstrom"`` costs
    about 2.1 us, against 0.1 us to look it up.
    """
    try:
        candidate = _parse(unit_string, parser=parser, to_form=to_form)
    except Exception:
        candidate = _parse(f"1 {unit_string}", parser=parser, to_form=to_form)

    return dict_get_unit[to_form](candidate)
