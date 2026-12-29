"""Factory helpers for creating quantities and units."""

from __future__ import annotations

from typing import Optional, Union

from smonitor import signal

from .._private.exceptions import (
    ArgumentError as BadCallError,
)
from .._private.exceptions import (
    NotImplementedMethodError,
    UnsupportedRepresentationError,
)
from .._private.forms import digest_form
from .._private.quantity_or_unit import ArrayLike, QuantityLike, UnitLike
from ..forms import dict_make_quantity
from .introspection import get_form, is_quantity, is_unit


@signal(tags=["construction"])
def quantity(
    value: Union[int, float, str, ArrayLike],
    unit: Optional[UnitLike] = None,
    form: Optional[str] = None,
    parser: Optional[str] = None,
    standardized: Optional[bool] = False,
) -> QuantityLike:
    """Returns a quantity.

    Parameters
    ----------
    value : int, float, str or arraylike
        A magnitude or a complete quantity expression. Numeric text can
        also be paired with a separate unit.

    unit : UnitLike
        Unit in of the quantity in any of the accepted form.

    form : {"unyt", "pint", "openmm.unit", "astropy.units", "openff.units", "string"}, optional
        Output form of the quantity.

    parser : {"unyt", "pint", "openmm.unit", "astropy.units"}, optional
        The parser to use.

    standardized : bool, optional
        Return a standardized quantity, default=False.

    Returns
    -------
    QuantityLike
        The quantity.

    Raises
    ------
    UnsupportedRepresentationError
        The selected backend refuses a NumPy object array of numeric rows.

    Notes
    -----
    Direct construction from an object array of numeric NumPy rows retains
    the row buffers in Pint, OpenMM, unyt and OpenFF. Conversion capabilities
    depend on the backend; Astropy refuses this representation. Use flat
    numeric values and CSR offsets for portable variable-length data.

    Examples
    --------
    >>> get_value(quantity(2.0, "nm", form="pint", parser="pint"))
    2.0
    """

    from .conversion import convert
    from .standardization import standardize

    output = None

    form = digest_form(form)

    if type(value) is str:
        if unit is None:
            output = convert(value, to_form=form, parser=parser)
            if not is_quantity(output):
                raise BadCallError(argument="value")
        elif type(unit) is str:
            output = convert(value + " " + unit, to_form=form, parser=parser)
        elif is_unit(unit):
            # A native quantity display may include both the symbol and its
            # long name, which a parser would multiply together.
            unit = convert(unit, to_form="string", parser=parser, to_type="unit")
            output = convert(value + " " + unit, to_form=form, parser=parser)
    else:
        if unit is None:
            raise BadCallError(argument="unit")

        # --- Fast construction if unit is already in the right form ---
        unit_form = get_form(unit)
        if unit_form != form:
            # The quantities adapter may need to rescale the value to SI
            # when its native registry lacks the requested unit.
            unit_target = "pint" if form == "quantities" else form
            unit = convert(unit, to_form=unit_target, parser=parser, to_type="unit")

        try:
            output = dict_make_quantity[form](value, unit)
        except UnsupportedRepresentationError:
            raise
        except Exception as exc:
            raise NotImplementedMethodError() from exc

    if standardized:
        output = standardize(output)

    return output


@signal(tags=["construction"])
def unit(unit: str, form: Optional[str] = None, parser: Optional[str] = None) -> UnitLike:
    """Returns a unit.

    Parameters
    ----------
    unit : str
        Name of the unit (i.e kcal/mol).

    form : {"unyt", "pint", "openmm.unit", "astropy.units", "string"}, optional
        The form of the unit. This is the type that will be returned

    parser : {"unyt", "pint", "openmm.unit", "astropy.units"}, optional
        The parser to use.

    Returns
    -------
    Unitlike
        The unit.
    """

    from .conversion import convert

    return convert(unit, to_form=form, parser=parser, to_type="unit")


__all__ = ["quantity", "unit"]
