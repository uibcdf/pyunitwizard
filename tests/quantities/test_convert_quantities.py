import numpy as np
import pytest

import pyunitwizard as puw
from pyunitwizard._private.exceptions import LibraryWithoutParserError, UnitDefinitionError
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


@pytest.mark.parametrize(
    ("name", "scale"),
    [("nm", 1e-9), ("angstrom", 1e-10), ("liter", 1e-3), ("nm/ps", 1e3), ("nm**3", 1e-27), ("kcal/mol", 4184.0)],
)
def test_quantities_separate_values_and_units_preserve_scale(name, scale):
    with puw.context(default_form="pint", default_parser="pint"):
        for unit in (name, puw.unit(name)):
            for values in (1.0, 2.0, np.array([0.0, -2.0, 3.5])):
                result = puw.quantity(values, unit, form="quantities")
                assert puw.is_quantity(result) and not puw.is_unit(result)
                np.testing.assert_allclose(result.simplified.magnitude, values * scale, rtol=1e-12, atol=0)
                back = puw.convert(result, to_form="pint", to_unit=name)
                np.testing.assert_allclose(back.magnitude, values, rtol=1e-12, atol=0)


@pytest.mark.parametrize("name", ["nm", "angstrom", "liter", "nm/ps", "nm**3"])
def test_quantities_explicit_unit_preserves_its_scale(name):
    with puw.context(default_form="pint", default_parser="pint"):
        for unit in (puw.unit(name, form="quantities"), puw.convert(puw.unit(name), to_form="quantities")):
            assert puw.is_unit(unit)
            assert puw.convert(unit, to_form="pint", to_type="unit") == puw.unit(name)


def test_quantities_refuses_a_bare_unit_that_would_lose_its_scale():
    with puw.context(default_form="pint", default_parser="pint"):
        with pytest.raises(UnitDefinitionError):
            puw.unit("kcal/mol", form="quantities")
        with pytest.raises(UnitDefinitionError):
            puw.convert(puw.unit("kcal/mol"), to_form="quantities")


@pytest.mark.parametrize("standards", [["nm**3"], ["liter"], ["kg", "kg/m**3"]])
def test_quantities_derived_roots_remain_units(standards):
    with puw.context(default_form="quantities", default_parser="pint", standard_units=standards):
        unit = puw.get_standard_units(dimensionality={"[L]": 1})
        assert puw.is_unit(unit)
        assert not puw.is_quantity(unit)
        result = puw.standardize(puw.quantity(1.0, "m"))
        assert puw.is_quantity(result)
        assert puw.convert(result, to_form="pint", to_unit="m").magnitude == pytest.approx(1.0)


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
