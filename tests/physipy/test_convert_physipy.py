import numpy as np
import pytest

import pyunitwizard as puw
from pyunitwizard._private.exceptions import LibraryWithoutParserError, UnitDefinitionError
from tests.helpers import loaded_libraries

physipy = pytest.importorskip("physipy")
from physipy import units as physipy_units


@pytest.mark.parametrize(
    ("unit", "si_scale"),
    [("angstrom", 1e-10), ("liter", 1e-3), ("angstrom/ps", 100.0), ("liter**(1/3)", 0.1)],
)
def test_physipy_preserves_pint_unit_scale(unit, si_scale):
    with puw.context(default_form="pint", default_parser="pint"):
        source = puw.unit(unit)
        target = puw.convert(source, to_form="physipy", to_type="unit")
        assert target.value == pytest.approx(si_scale, rel=1e-14, abs=0)
        assert puw.convert(target, to_form="pint", to_type="unit") == source
        for values in (2.0, np.array([0.0, 2.0, -3.0])):
            translated = puw.convert(puw.quantity(values, source), to_form="physipy")
            np.testing.assert_allclose(translated.value, values * si_scale, rtol=1e-14, atol=0)
            restored = puw.convert(translated, to_form="pint", to_unit=source)
            np.testing.assert_allclose(restored.magnitude, values)


@pytest.mark.parametrize(
    ("standards", "unit"),
    [(["nm**3"], "nm"), (["liter"], "m"), (["nm", "angstrom", "pm", "ps"], "nm/ps")],
)
def test_physipy_can_use_derived_standards(standards, unit):
    with puw.context(default_form="physipy", default_parser="pint", standard_units=standards):
        source = puw.quantity(2.0, unit, form="physipy")
        result = puw.standardize(source)
        assert puw.get_form(result) == "physipy"
        assert puw.convert(result, to_form="pint", to_unit=unit).magnitude == pytest.approx(2.0)


def test_missing_physipy_unit_has_a_domain_error():
    with puw.context(default_form="pint", default_parser="pint"):
        with pytest.raises(UnitDefinitionError):
            puw.convert(puw.quantity(1.0, "furlong"), to_form="physipy")


def test_convert_from_physipy_to_pint_and_back():
    with loaded_libraries(["pint", "physipy"]):
        q_physipy = 2.5 * physipy_units["nm"] / physipy_units["ps"]
        q_pint = puw.convert(q_physipy, to_form="pint")

        assert puw.get_form(q_pint) == "pint"
        assert puw.get_value(puw.convert(q_pint, to_form="pint", to_unit="meter/second")) == pytest.approx(2500.0)

        q_back = puw.convert(q_pint, to_form="physipy")
        assert puw.get_form(q_back) == "physipy"
        assert puw.are_compatible(q_physipy, q_back)
        assert puw.get_value(puw.convert(q_back, to_form="pint", to_unit="meter/second")) == pytest.approx(2500.0)


def test_convert_from_string_to_physipy_with_pint_parser():
    with loaded_libraries(["pint", "physipy"]):
        out = puw.convert("3 meter", parser="pint", to_form="physipy")
        assert puw.get_form(out) == "physipy"
        assert puw.get_value(puw.convert(out, to_form="pint", to_unit="meter")) == pytest.approx(3.0)


def test_physipy_parser_is_explicitly_unsupported():
    with loaded_libraries(["pint", "physipy"]):
        with pytest.raises(LibraryWithoutParserError):
            puw.convert("3 meter", parser="physipy", to_form="pint")
