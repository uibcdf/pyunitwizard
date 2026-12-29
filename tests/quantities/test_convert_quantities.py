import numpy as np
import pytest

import pyunitwizard as puw
from pyunitwizard._private.exceptions import LibraryWithoutParserError
from tests.helpers import loaded_libraries

pq = pytest.importorskip("quantities")


@pytest.mark.parametrize("value", [1.0, np.nextafter(1.0, 2.0), np.array([1.0]), np.array([2.0])])
def test_quantities_magnitude_one_is_a_measurement(value):
    with loaded_libraries(["pint", "quantities"]):
        measurement = value * pq.m
        assert puw.is_quantity(measurement)
        assert not puw.is_unit(measurement)
        result = puw.convert(measurement, to_form="pint", to_unit="cm")
        assert result.magnitude == pytest.approx(value * 100)
        assert np.shape(result.magnitude) == np.shape(value)
        assert puw.is_unit(puw.get_unit(measurement))
        assert not puw.is_unit(measurement)


def test_quantities_distinguishes_explicit_units_from_compound_measurements():
    with puw.context(default_form="quantities", default_parser="pint", standard_units=["m", "s"]):
        assert puw.is_unit(pq.m)
        assert not puw.is_quantity(pq.m)
        unit = puw.unit("m/s")
        assert puw.is_unit(unit)
        assert not puw.is_quantity(unit)
        for value in (1.0 * unit, 1.0 * pq.m / pq.s, puw.quantity(1.0, "m/s")):
            assert puw.is_quantity(value) and not puw.is_unit(value)
            result = puw.standardize(value)
            assert puw.convert(result, to_form="pint", to_unit="cm/s").magnitude == pytest.approx(100.0)


def test_convert_from_quantities_to_pint_and_back():
    with loaded_libraries(["pint", "quantities"]):
        q_quantities = 2.5 * pq.nm / pq.ps
        q_pint = puw.convert(q_quantities, to_form="pint")

        assert puw.get_form(q_pint) == "pint"
        assert puw.get_value(puw.convert(q_pint, to_form="pint", to_unit="meter/second")) == pytest.approx(2500.0)

        q_back = puw.convert(q_pint, to_form="quantities")
        assert puw.get_form(q_back) == "quantities"
        assert puw.are_compatible(q_quantities, q_back)
        assert puw.get_value(puw.convert(q_back, to_form="pint", to_unit="meter/second")) == pytest.approx(2500.0)


def test_convert_from_string_to_quantities_with_pint_parser():
    with loaded_libraries(["pint", "quantities"]):
        out = puw.convert("3 meter", parser="pint", to_form="quantities")
        assert puw.get_form(out) == "quantities"
        assert puw.get_value(puw.convert(out, to_form="pint", to_unit="meter")) == pytest.approx(3.0)


def test_quantities_parser_is_explicitly_unsupported():
    with loaded_libraries(["pint", "quantities"]):
        with pytest.raises(LibraryWithoutParserError):
            puw.convert("3 meter", parser="quantities", to_form="pint")
