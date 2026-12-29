from contextlib import contextmanager

import pytest

import pyunitwizard as puw
from pyunitwizard._private.exceptions import LibraryWithoutParserError


@contextmanager
def loaded_libraries(libraries):
    previous_libraries = list(puw.configure.get_libraries_loaded())
    previous_default_form = puw.configure.get_default_form()
    previous_default_parser = puw.configure.get_default_parser()

    puw.configure.reset()
    puw.configure.load_library(libraries)
    try:
        yield
    finally:
        puw.configure.reset()
        if previous_libraries:
            puw.configure.load_library(previous_libraries)
        else:
            for library in ["pint", "openmm.unit", "unyt"]:
                try:
                    puw.configure.load_library(library)
                except (ImportError, ModuleNotFoundError):
                    continue
        if previous_default_form is not None:
            puw.configure.set_default_form(previous_default_form)
        if previous_default_parser is not None:
            puw.configure.set_default_parser(previous_default_parser)


def test_api_string_basic_ops_with_pint_defaults():
    with loaded_libraries(["pint"]):
        puw.configure.set_default_form("pint")
        puw.configure.set_default_parser("pint")

        api = puw.forms.api_string

        assert api.is_form("1 meter")
        assert api.is_quantity("1 meter")
        assert api.is_unit("meter")
        assert api.compatibility("1 meter", "2 centimeter")

        dim = api.dimensionality("1 meter")
        assert dim["[L]"] == 1

        q = api.make_quantity(3.0, "meter")
        assert isinstance(q, str)
        assert "3.0" in q

        assert api.get_value("3 meter") == "3"
        assert api.get_unit("3 meter") == "meter"
        assert api.change_value("3 meter", 4.0) == "4.0 meter"
        assert api.convert("1 meter", "centimeter") == "100.0 centimeter"


@pytest.mark.parametrize("source", ["1 degree/s", "1.0 degree/s", "+1.00e0 * degree/s", "1degree/s"])
def test_explicit_one_standardizes_as_a_measurement(source):
    from math import pi

    with puw.context(default_form="pint", default_parser="pint", standard_units=["rad/s"]):
        assert not puw.forms.api_string.is_unit(source)
        assert not puw.is_unit(source)
        result = puw.standardize(source)
        assert puw.is_quantity(result)
        assert result.units == puw.unit("rad/s")
        assert result.magnitude == pytest.approx(pi / 180)


@pytest.mark.parametrize("source", ["1/s", "1 / second", "degree/s"])
def test_reciprocal_and_bare_unit_strings_remain_units(source):
    with puw.context(default_form="pint", default_parser="pint"):
        assert puw.forms.api_string.is_unit(source)
        assert puw.is_unit(source)


def test_vector_quantity_string_is_not_a_unit_and_standardizes():
    with loaded_libraries(["pint"]):
        puw.configure.set_default_form("pint")
        puw.configure.set_default_parser("pint")
        puw.configure.set_standard_units(["nm"])

        vector = "[0, 0, 0] nm"
        assert puw.forms.api_string.is_unit(vector) is False
        assert puw.is_unit(vector) is False
        standard = puw.standardize(vector)
        assert puw.is_quantity(standard)
        assert puw.get_value(standard).tolist() == [0, 0, 0]


def test_api_string_openmm_conversion_paths_raise_expected_error():
    with loaded_libraries(["openmm.unit"]):
        with pytest.raises(LibraryWithoutParserError):
            puw.forms.api_string.quantity_to_openmm_unit("1 meter")
        with pytest.raises(LibraryWithoutParserError):
            puw.forms.api_string.unit_to_openmm_unit("meter")


def test_api_string_unyt_stubs_raise_not_implemented():
    with pytest.raises(NotImplementedError):
        puw.forms.api_string.quantity_to_unyt("1 meter")
    with pytest.raises(NotImplementedError):
        puw.forms.api_string.unit_to_unyt("meter")


def test_api_string_pint_bridge_functions():
    with loaded_libraries(["pint"]):
        quantity = puw.forms.api_string.quantity_to_pint("2 meter")
        unit = puw.forms.api_string.unit_to_pint("meter")

        assert puw.forms.api_pint.get_value(quantity) == 2
        assert str(unit) == "meter"


def test_api_string_astropy_bridge_functions():
    pytest.importorskip("astropy.units")

    with loaded_libraries(["pint", "astropy.units"]):
        quantity = puw.forms.api_string.quantity_to_astropy_units("2 meter")
        unit = puw.forms.api_string.unit_to_astropy_units("1 meter")

        assert puw.forms.api_astropy_unit.get_value(quantity) == 2
        assert puw.forms.api_astropy_unit.unit_to_string(unit) == "m"


def test_api_string_physipy_bridge_functions():
    pytest.importorskip("physipy")

    with loaded_libraries(["pint", "physipy"]):
        quantity = puw.forms.api_string.quantity_to_physipy("2 meter")
        unit = puw.forms.api_string.unit_to_physipy("meter")

        assert puw.forms.api_physipy.get_value(quantity) == pytest.approx(2.0)
        assert puw.forms.api_physipy.is_unit(unit)


def test_api_string_quantities_bridge_functions():
    pytest.importorskip("quantities")

    with loaded_libraries(["pint", "quantities"]):
        quantity = puw.forms.api_string.quantity_to_quantities("2 meter")
        unit = puw.forms.api_string.unit_to_quantities("meter")

        assert puw.forms.api_quantities.get_value(quantity) == pytest.approx(2.0)
        assert puw.forms.api_quantities.is_unit(unit)
