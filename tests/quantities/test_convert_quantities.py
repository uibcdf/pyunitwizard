import numpy as np
import pytest

import pyunitwizard as puw
from pyunitwizard._private.exceptions import LibraryWithoutParserError, NoStandardsError, UnitDefinitionError
from tests.helpers import loaded_libraries

pq = pytest.importorskip("quantities")


@pytest.mark.parametrize("form", ["pint", "quantities"])
@pytest.mark.parametrize("native", [pq.nm, pq.s, pq.K, pq.deg], ids=["length", "time", "temperature", "angle"])
def test_numeric_text_with_native_unit_matches_numeric_value(form, native):
    with puw.context(default_form=form, default_parser="pint"):
        actual = puw.quantity("2", native)
        expected = puw.quantity(2.0, native)
        assert puw.get_form(actual) == form
        assert puw.has_unit(actual, puw.get_unit(expected))
        assert actual.magnitude == expected.magnitude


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


@pytest.mark.parametrize(
    ("name", "native"),
    [("radian", pq.rad), ("rad", pq.rad), ("degree", pq.deg), ("deg", pq.deg), ("degree/s", pq.deg / pq.s)],
)
def test_quantities_bare_angle_keeps_its_native_factors(name, native):
    with puw.context(default_form="pint", default_parser="pint"):
        for unit in (puw.unit(name, form="quantities"), puw.convert(puw.unit(name), to_form="quantities")):
            assert puw.is_unit(unit)
            assert unit.dimensionality == native.dimensionality
            assert puw.convert(unit, to_form="pint", to_type="unit") == puw.unit(name)


@pytest.mark.parametrize(
    ("standard", "source", "expected"),
    [("radian", 180.0 * pq.deg, np.pi * pq.rad), ("degree", np.pi * pq.rad, 180.0 * pq.deg)],
)
def test_quantities_angle_context(standard, source, expected):
    with puw.context(default_form="quantities", default_parser="pint", standard_units=["nm", "ps", standard]):
        assert puw.get_standard_units(source).dimensionality == expected.dimensionality
        native = pq.deg if standard == "radian" else pq.rad
        assert puw.standardize(native).dimensionality == expected.dimensionality
        result = puw.standardize(source)
        assert result.dimensionality == expected.dimensionality
        assert result.magnitude == pytest.approx(expected.magnitude)
        assert puw.convert(result, to_form="pint", to_unit="radian").magnitude == pytest.approx(np.pi)


def test_quantities_angle_measurements_keep_radians_on_return_to_pint():
    with puw.context(default_form="pint", default_parser="pint"):
        angles = puw.quantity([0.0, 90.0, 180.0], "degree", form="quantities")
        assert angles.dimensionality == pq.deg.dimensionality
        result = puw.convert(angles, to_form="pint")
        assert result.units == puw.unit("radian")
        np.testing.assert_allclose(result.magnitude, [0, np.pi / 2, np.pi])
        ratio = puw.convert(1.0 * pq.dimensionless, to_form="pint")
        assert ratio.units == puw.unit("dimensionless")


@pytest.mark.parametrize(
    ("native", "radians"),
    [
        (pq.mrad, 1e-3),
        (pq.urad, 1e-6),
        (pq.turn, 2 * np.pi),
        (pq.grad, np.pi / 200),
        (pq.arcmin, np.pi / 10800),
        (pq.arcsec, np.pi / 648000),
    ],
)
def test_quantities_native_plane_angles_remain_angles(native, radians):
    with puw.context(default_form="quantities", default_parser="pint", standard_units=["dimensionless", "radian"]):
        result = puw.standardize(1.0 * native)
        assert result.dimensionality == pq.rad.dimensionality
        assert result.magnitude == pytest.approx(radians)


def test_quantities_solid_angle_preserves_its_radian_power():
    with puw.context(default_form="pint", default_parser="pint"):
        assert not puw.are_compatible(pq.sr, pq.rad)
        assert not puw.are_compatible(pq.sr, pq.dimensionless)
        assert puw.convert(2 * pq.sr, to_form="pint").units == puw.unit("radian**2")


def test_quantities_angle_standard_does_not_relabel_ratios():
    with puw.context(default_form="quantities", default_parser="pint", standard_units=["radian"]):
        puw.get_standard_units(1.0 * pq.deg)
        for ratio in (1.0 * pq.dimensionless, 50 * pq.percent):
            assert puw.has_unit(ratio, "radian") is False
            assert not puw.are_compatible(ratio, pq.rad)
            with pytest.raises(NoStandardsError):
                puw.standardize(ratio)


def test_quantities_angles_compare_symmetrically_across_forms():
    with puw.context(default_form="pint", default_parser="pint"):
        for angle in ("radian", puw.unit("radian")):
            assert puw.are_compatible(pq.deg, angle)
            assert puw.are_compatible(angle, pq.deg)
            assert not puw.are_compatible(50 * pq.percent, angle)
            assert not puw.are_compatible(angle, 50 * pq.percent)


@pytest.mark.parametrize("standards", [["radian", "dimensionless"], ["dimensionless", "radian"]])
def test_quantities_ratio_and_angle_standards_use_separate_choices(standards):
    with puw.context(default_form="quantities", default_parser="pint", standard_units=standards):
        for value, target in [(180 * pq.deg, pq.rad), (50 * pq.percent, pq.dimensionless), (90 * pq.deg, pq.rad)]:
            assert puw.get_standard_units(value).dimensionality == target.dimensionality


@pytest.mark.parametrize(("name", "wrong"), [("radian", pq.dimensionless), ("degree", pq.rad)])
def test_quantities_rejects_conflicting_angle_definitions(monkeypatch, name, wrong):
    with puw.context(default_form="pint", default_parser="pint"):
        monkeypatch.setattr(pq, name, wrong)
        with pytest.raises(UnitDefinitionError) as error:
            puw.convert(puw.unit(name), to_form="quantities", to_type="unit")
        assert name in str(error.value)
        assert "calorie" not in str(error.value)
        assert "joule" not in str(error.value)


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
