"""Standardization helpers for canonical units."""

from __future__ import annotations

from fractions import Fraction
from math import isclose
from typing import NamedTuple, Optional

import numpy as np
from smonitor import signal

from .. import kernel
from .._private.exceptions import NoStandardsError
from .._private.forms import digest_form
from .._private.parsers import digest_parser
from .._private.quantity_or_unit import QuantityOrUnit, UnitLike
from ..forms import dict_is_unit
from .comparison import are_compatible
from .conversion import convert
from .introspection import (
    _has_foreign_registry,
    _target_unit_from_string,
    get_dimensionality,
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
    # is already deduplicated by dimensionality at configuration time.
    source_unit = unit_of(quantity_or_unit, form_in)

    for standard_unit, dimensionality in kernel.canonical_standards:
        if unit_matches_target(source_unit, form_in, standard_unit) is True:
            return standard_unit, dict(dimensionality)

    return None


class _FractionalStandard(NamedTuple):
    """Keep the operands of a root so the target backend can apply it exactly."""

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
            factor = unit**power
            result = factor if result is None else result * factor
        if form == "string":
            return convert(result, to_form="string", to_type="unit")
        return result


def _standard_power(value: float) -> float:
    """Remove solver noise without truncating roots or arbitrary powers."""
    integer = round(value)
    if isclose(value, integer, rel_tol=0.0, abs_tol=kernel.DIMENSION_TOLERANCE):
        return integer
    # Equal powers from different rows must cancel exactly during unit algebra.
    rational = float(Fraction(value).limit_denominator(1000))
    return rational if isclose(value, rational, rel_tol=0.0, abs_tol=kernel.DIMENSION_TOLERANCE) else value


def _standard_units_lstsq(
    solution: np.ndarray, standards: dict, matrix: Optional[np.ndarray] = None, units: Optional[list] = None
) -> Optional[UnitLike | _FractionalStandard]:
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
    powers = [_standard_power(float(value)) for value in coefficients]
    if not np.allclose(matrix.T @ powers, solution, rtol=0, atol=kernel.DIMENSION_TOLERANCE):
        return None

    if any(not float(power).is_integer() for power in powers):
        return _FractionalStandard(tuple((name, power) for name, power in zip(standards, powers) if power))

    output: UnitLike = 1
    for unit, power in zip(standard_units, powers):
        if power:
            output *= unit**power
    return convert(output, to_form="string", to_type="unit")


def _select_standard(
    exponents: tuple[float, ...], quantity_or_unit: Optional[QuantityOrUnit]
) -> UnitLike | _FractionalStandard:
    """Choose the declared unit or derive one before resolving the output form."""
    dimensions = sum(abs(exponent) > kernel.DIMENSION_TOLERANCE for exponent in exponents)
    if dimensions == 0:
        for name in kernel.adimensional_standards:
            if quantity_or_unit is None or are_compatible(quantity_or_unit, name):
                return name
        raise NoStandardsError

    fundamental = kernel.dimensional_fundamental_standards
    candidates = fundamental if dimensions == 1 else kernel.dimensional_combinations_standards
    for name, vector in candidates.items():
        if all(abs(a - b) <= kernel.DIMENSION_TOLERANCE for a, b in zip(exponents, vector)):
            return name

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
        Dimension exponents. Omitted exponents are zero.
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

    implicit_form = form is None
    form = digest_form(form)
    parser = digest_parser(parser)

    if quantity_or_unit is not None:
        dimensionality = get_dimensionality(quantity_or_unit)
    elif dimensionality is None:
        dimensionality = {}

    # Cache the policy choice before any backend-specific conversion. A later
    # caller can request a different form without another scan or solve.
    key = tuple(float(dimensionality.get(axis, 0)) for axis in kernel.order_fundamental_units)
    cache = kernel.standard_units_by_dimensionality_cache
    standard = cache.get(key)
    if standard is None:
        standard = _select_standard(key, quantity_or_unit)
        cache[key] = standard

    if isinstance(standard, _FractionalStandard):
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
