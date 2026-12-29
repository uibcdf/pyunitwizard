"""Standardization helpers for canonical units."""

from __future__ import annotations

from typing import NamedTuple, Optional

import numpy as np
from smonitor import signal

from .. import kernel
from .._private.exceptions import NoStandardsError
from .._private.forms import digest_form
from .._private.parsers import digest_parser
from .._private.powers import normalized_power
from .._private.quantity_or_unit import QuantityOrUnit, UnitLike
from ..forms import dict_is_unit
from .conversion import convert
from .introspection import (
    _dimensions_and_angle,
    _has_foreign_registry,
    _target_unit_from_string,
    get_form,
    unit_matches_target,
    unit_of,
)


def _matching_configured_standard(
    quantity_or_unit: QuantityOrUnit,
    to_form: Optional[str] = None,
    form_in: Optional[str] = None,
) -> Optional[tuple[UnitLike, dict]]:
    """Return matching canonical-unit metadata without inspecting dimensionality.

    `form_in` lets a caller that has already resolved the input form pass it in
    rather than have it resolved a second time.
    """

    resolved_form = digest_form(to_form)
    if form_in is None:
        form_in = get_form(quantity_or_unit)
    if form_in != resolved_form:
        return None

    # A string alias may have another meaning in the source registry. Foreign
    # inputs must go through dimensional validation and registry conversion.
    if not kernel.canonical_standards or _has_foreign_registry(quantity_or_unit, form_in):
        return None

    # The source unit is the same for every candidate, so it is extracted once
    # here instead of once per standard inside has_unit(). The candidate list
    # is already deduplicated by dimensions and angle at configuration time.
    source_unit = unit_of(quantity_or_unit, form_in)

    for standard_unit, dimensionality in kernel.canonical_standards:
        if unit_matches_target(source_unit, form_in, standard_unit) is True:
            return standard_unit, dict(dimensionality)

    return None


class _StandardProduct(NamedTuple):
    """Retain named factors and precise powers until the backend is known."""

    factors: tuple[tuple[UnitLike, float], ...]

    def resolve(self, form: str, parser: str) -> UnitLike:
        # Transferring a powered unit through its display text can turn a
        # third into 0.333333 and change the dimensionality of a litre root.
        target = parser if form == "string" else form
        result = None
        for name, power in self.factors:
            if isinstance(name, str):
                unit = _target_unit_from_string(name, target, parser)
            else:
                unit = convert(name, to_form=target, parser=parser, to_type="unit")
            # Physipy retains symbolic fractions. Other adapters use floats.
            factor = unit ** (normalized_power(power) if target == "physipy" else power)
            result = factor if result is None else result * factor
        if form == "string":
            return convert(result, to_form="string", to_type="unit")
        return unit_of(result, target)


def _standard_units_lstsq(
    solution: np.ndarray, standards: dict, matrix: Optional[np.ndarray] = None, units: Optional[list] = None
) -> Optional[UnitLike | _StandardProduct]:
    """Solve the independent basis and reject unsatisfied dimensions."""

    if matrix is None:
        matrix_list = []
        standard_units = []
        for aux_unit, aux_dim_array in standards.items():
            standard_units.append(convert(aux_unit, to_type="unit"))
            matrix_list.append(aux_dim_array)
        matrix = np.array(matrix_list)
    else:
        standard_units = units

    coefficients, _, _, _ = np.linalg.lstsq(matrix.T, solution, rcond=None)
    powers = [float(normalized_power(float(value))) for value in coefficients]
    if not np.allclose(matrix.T @ powers, solution, rtol=0, atol=kernel.DIMENSION_TOLERANCE):
        return None

    if any(not power.is_integer() for power in powers):
        return _StandardProduct(tuple((name, power) for name, power in zip(standards, powers) if power))

    output: UnitLike = 1
    for unit, power in zip(standard_units, powers):
        if power:
            output *= unit ** int(power)
    return convert(output, to_form="string", to_type="unit")


def _select_standard(exponents: tuple[float, ...], angle: Optional[float]) -> UnitLike | _StandardProduct:
    """Choose the declared unit or derive one before resolving the output form."""
    dimensions = sum(abs(exponent) > kernel.DIMENSION_TOLERANCE for exponent in exponents)
    if dimensions == 0:
        candidates = kernel.adimensional_standards
    elif dimensions == 1:
        candidates = kernel.dimensional_fundamental_standards
    else:
        candidates = kernel.dimensional_combinations_standards
    base = None
    for name, vector in candidates.items():
        if not all(abs(a - b) <= kernel.DIMENSION_TOLERANCE for a, b in zip(exponents, vector)):
            continue
        power = kernel.standard_angle_powers.get(name, 0)
        if angle is None or abs(power - angle) <= kernel.DIMENSION_TOLERANCE:
            return name
        if not power and base is None:
            base = name

    # Prefer a named standard such as kJ/mol times the angular factor even
    # when the independent basis can also express it in mass, length and time.
    if dimensions and angle and base is not None:
        for name in kernel.adimensional_standards:
            if kernel.standard_angle_powers.get(name) == 1:
                return _StandardProduct(((base, 1), (name, angle)))

    # An empty product would manufacture a ratio without a declared standard.
    if dimensions == 0 and not angle:
        raise NoStandardsError
    if kernel.standard_angle_powers:
        exponents += (angle or 0.0,)
    elif angle:
        raise NoStandardsError

    # The prepared rows are independent. A solution using only fundamental
    # units has zero coefficients on the additional rows.
    basis = kernel.tentative_base_standards
    if basis:
        result = _standard_units_lstsq(
            np.array(exponents, dtype=float),
            basis,
            kernel.tentative_base_standards_matrix,
            kernel.tentative_base_standards_units,
        )
        if result is not None:
            return result

    raise NoStandardsError


@signal(tags=["standardization"])
def get_standard_units(
    quantity_or_unit: Optional[QuantityOrUnit] = None,
    dimensionality: Optional[dict] = None,
    form: Optional[str] = None,
    parser: Optional[str] = None,
) -> UnitLike:
    """Find a standard unit for a quantity, unit or dimensionality.

    Parameters
    ----------
    quantity_or_unit : QuantityOrUnit, optional
        A quantity or unit whose dimensions take precedence over `dimensionality`.
    dimensionality : dict, optional
        SI exponents. Omitted exponents are zero. Without a quantity or unit
        there is no angular information, so the first direct match wins.
    form : str, optional
        Requested backend or ``"string"``. A direct compound match retains its
        configured representation when omitted. Other results use the default
        form.
    parser : str, optional
        Parser for unit expressions. Defaults to the configured parser.

    Returns
    -------
    UnitLike
        The selected unit. An explicit string request preserves the spelling
        of a directly matched compound standard.

    Raises
    ------
    NoStandardsError
        If the configured standards cannot express the requested dimensions.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> with puw.context(default_form="pint", default_parser="pint", standard_units=["m/s"]):
    ...     speed = puw.unit("km/h")
    ...     puw.get_form(puw.get_standard_units(speed, form="pint"))
    'pint'
    """

    angle = None
    if quantity_or_unit is not None:
        dimensionality, angle = _dimensions_and_angle(quantity_or_unit)
    elif dimensionality is None:
        dimensionality = {}
    return _resolve_standard(dimensionality, angle, form, parser)


def _resolve_standard(
    dimensionality: dict, angle: Optional[float], form: Optional[str] = None, parser: Optional[str] = None
) -> UnitLike:
    """Resolve a policy from unit metadata, including already validated input."""
    implicit_form = form is None
    form = digest_form(form)
    parser = digest_parser(parser)

    # Cache the policy choice before any backend-specific conversion. A later
    # caller can request a different form without another scan or solve.
    exponents = tuple(float(dimensionality.get(axis, 0)) for axis in kernel.order_fundamental_units)
    # A dimension-only request (None) and an observed ratio (0) may have
    # different answers when the policy includes angular standards.
    key = exponents + (angle,) if kernel.standard_angle_powers or angle else exponents
    cache = kernel.standard_units_by_dimensionality_cache
    standard = cache.get(key)
    if standard is None:
        standard = _select_standard(exponents, angle)
        cache[key] = standard

    if isinstance(standard, _StandardProduct):
        return standard.resolve(form, parser)

    if implicit_form or (form == "string" and isinstance(standard, str)):
        if standard in kernel.dimensional_combinations_standards:
            return standard

    if isinstance(standard, str):
        return _target_unit_from_string(standard, form, parser)
    return convert(standard, to_form=form, parser=parser, to_type="unit")


@signal(tags=["standardization"])
def standardize(
    quantity_or_unit: QuantityOrUnit,
    to_form: Optional[str] = None,
    to_unit: Optional[str] = None,
) -> QuantityOrUnit:
    """Convert a quantity or unit to standard units.

    Parameters
    ----------
    quantity_or_unit : QuantityOrUnit
        The quantity or a unit that will be converted.

    to_form : str, optional.
        The form to transform to.  When omitted the configured default form
        is used.

    to_unit : str, optional.
        Target unit expressed as a string (e.g. ``"ms"``, ``"angstrom"``).
        When provided the output is converted to this unit instead of the
        configured standard unit for the corresponding dimensionality.
        The form standardization controlled by *to_form* still applies.

    Returns
    -------
    QuantityOrUnit
        The quantity or unit converted to standard (or requested) units.

    Raises
    ------
    NoStandardsError
        If no standard units were defined and *to_unit* was not supplied.

    """

    to_form = digest_form(to_form)

    form_in = get_form(quantity_or_unit)

    if to_unit is None and _matching_configured_standard(quantity_or_unit, to_form, form_in=form_in) is not None:
        return quantity_or_unit

    if dict_is_unit[form_in](quantity_or_unit):
        if to_unit is not None:
            return convert(quantity_or_unit, to_unit=to_unit, to_form=to_form)
        return get_standard_units(quantity_or_unit, form=to_form)

    if to_unit is not None:
        return convert(quantity_or_unit, to_unit=to_unit, to_form=to_form)

    standard = get_standard_units(quantity_or_unit, form=to_form)
    return convert(quantity_or_unit, to_unit=standard, to_form=to_form)


__all__ = ["get_standard_units", "standardize"]
