"""Standardization helpers for canonical units."""

from __future__ import annotations

from typing import Optional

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


def _standard_units_lstsq(
    solution: np.ndarray, standards: dict, matrix: Optional[np.ndarray] = None, units: Optional[list] = None
) -> Optional[UnitLike]:
    """Auxiliary function for get_standard_units.
    Returns standard units by using least squares method.
    """

    if matrix is None:
        matrix_list = []
        standard_units = []
        for aux_unit, aux_dim_array in standards.items():
            standard_units.append(convert(aux_unit, to_type="unit"))
            matrix_list.append(aux_dim_array)
        matrix = np.array(matrix_list)
    else:
        standard_units = units

    x, _, _, _ = np.linalg.lstsq(matrix.T, solution, rcond=None)

    x = x.round(4)

    if np.allclose(np.dot(matrix.T, x), solution):
        output: UnitLike = 1
        for u, exponent in zip(standard_units, x):
            if not np.isclose(0.0, exponent):
                output *= u**exponent

        return convert(output, to_form="string", to_type="unit")

    return None


@signal(tags=["standardization"])
def get_standard_units(
    quantity_or_unit: Optional[QuantityOrUnit] = None,
    dimensionality: Optional[dict] = None,
    form: Optional[str] = None,
    parser: Optional[str] = None,
) -> UnitLike:
    """Returns standard unit of the quantity or unit passed.

    Parameters
    ----------
    quantity_or_unit: Any
        A quantity or unit

    Returns
    -------
    str
        The standard unit.

    Raises
    ------
    NoStandardsError
        If no standard units were defined.
    """

    form = digest_form(form)
    parser = digest_parser(parser)

    if quantity_or_unit is not None:
        dimensionality = get_dimensionality(quantity_or_unit)
    else:
        if dimensionality is None:
            dimensionality = {}
        for unit in kernel.order_fundamental_units:
            dimensionality.setdefault(unit, 0)

    # The cache key is built in plain Python and consulted before any array
    # work: on a hit none of it is needed, and `np.isclose` over these seven
    # values costs more than everything else in this function put together.
    exponents = [float(dimensionality[unit]) for unit in kernel.order_fundamental_units]
    solution_key = tuple(exponents)

    cached_output = kernel.standard_units_by_dimensionality_cache.get(solution_key)
    if cached_output is not None:
        # The cache holds the standard as a string, so resolving it back to a
        # unit is the whole remaining cost of a hit. `_target_unit_from_string`
        # is the memoized form of exactly this conversion.
        return _target_unit_from_string(cached_output, form, parser)

    solution = np.array(exponents, dtype=float)
    # Equivalent to `np.isclose(exponent, 0.0)`, whose default tolerances
    # reduce to `abs(exponent) <= atol` when comparing against zero.
    n_dims_solution = sum(1 for exponent in exponents if abs(exponent) > 1e-08)

    output: Optional[UnitLike] = None

    if n_dims_solution == 0:
        if len(kernel.adimensional_standards) == 0:
            raise NoStandardsError

        for standard_unit, _ in kernel.adimensional_standards.items():
            if quantity_or_unit is None or are_compatible(quantity_or_unit, standard_unit):
                output = standard_unit
                break

    elif n_dims_solution == 1:
        for standard_unit, dim_array in kernel.dimensional_fundamental_standards.items():
            if np.allclose(solution, dim_array):
                output = standard_unit
                break

        if output is None:
            if len(kernel.tentative_base_standards) == 0:
                raise NoStandardsError

            output = _standard_units_lstsq(
                solution,
                kernel.tentative_base_standards,
                kernel.tentative_base_standards_matrix,
                kernel.tentative_base_standards_units,
            )

    else:
        for standard_units, dim_array in kernel.dimensional_combinations_standards.items():
            if np.allclose(solution, dim_array):
                return standard_units

        if len(kernel.dimensional_fundamental_standards) == 0:
            raise NoStandardsError

        output = _standard_units_lstsq(
            solution,
            kernel.dimensional_fundamental_standards,
            kernel.dimensional_fundamental_standards_matrix,
            kernel.dimensional_fundamental_standards_units,
        )

        if output is None:
            if len(kernel.tentative_base_standards) == 0:
                raise NoStandardsError

            output = _standard_units_lstsq(
                solution,
                kernel.tentative_base_standards,
                kernel.tentative_base_standards_matrix,
                kernel.tentative_base_standards_units,
            )

    if output is None:
        raise NoStandardsError

    if isinstance(output, str):
        kernel.standard_units_by_dimensionality_cache[solution_key] = output
    else:
        kernel.standard_units_by_dimensionality_cache[solution_key] = convert(
            output, to_form="string", parser=parser, to_type="unit"
        )

    output = convert(output, to_form=form, parser=parser, to_type="unit")

    return output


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
