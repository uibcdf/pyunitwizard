"""Numerical cleanup shared by the dimensional solver and symbolic adapters."""

from fractions import Fraction
from math import isclose

from ..kernel import DIMENSION_TOLERANCE


def normalized_power(value: float) -> int | float | Fraction:
    """Recover simple powers within solver noise and leave other powers intact."""
    integer = round(value)
    if isclose(value, integer, rel_tol=0.0, abs_tol=DIMENSION_TOLERANCE):
        return integer
    # Restrict reconstruction to simple fractions. Equal roots from different
    # rows must cancel exactly during unit algebra.
    rational = Fraction(value).limit_denominator(1000)
    return rational if isclose(value, rational, rel_tol=0.0, abs_tol=DIMENSION_TOLERANCE) else value
