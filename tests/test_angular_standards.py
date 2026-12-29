"""Keep named angles distinct from ratios through the public API."""

import numpy as np
import pytest

import pyunitwizard as puw
from pyunitwizard._private.exceptions import NoStandardsError


@pytest.mark.parametrize("form", ["pint", "quantities"])
@pytest.mark.parametrize("reverse", [False, True])
def test_angular_standards_preserve_explicit_powers(form, reverse):
    if form == "quantities":
        pytest.importorskip(form)
    standards = ["Hz", "rad/s", "J/mol", "J/mol/rad**2", "radian", "dimensionless", "sr"]
    if reverse:
        standards.reverse()
    with puw.context(default_form=form, default_parser="pint", standard_units=standards):
        for value, source, expected, magnitude in [
            (180, "degree/s", "rad/s", np.pi),
            (2, "Hz", "Hz", 2),
            (1, "J/mol/rad**2", "J/mol/rad**2", 1),
            (3, "J/mol", "J/mol", 3),
            (50, "percent", "dimensionless", 0.5),
            (180, "degree", "radian", np.pi),
            (1, "sr", "sr", 1),
            (90, "degree/s", "rad/s", np.pi / 2),
        ]:
            q = puw.quantity(value, source)
            assert puw.has_unit(puw.get_standard_units(q, form=form), expected)
            result = puw.standardize(q)
            assert puw.has_unit(result, expected)
            assert result.magnitude == pytest.approx(magnitude)


def test_validated_input_keeps_angle_even_with_only_si_requirements():
    with puw.context(default_form="pint", default_parser="pint", standard_units=["Hz", "rad/s"]):
        result = puw.ensure_quantity("180 degree/s", dimensionality={"[T]": -1})
        assert result.units == puw.unit("rad/s")
        assert result.magnitude == pytest.approx(np.pi)


def test_angular_replacement_retains_other_kinds_and_restores_parent_cache():
    with puw.context(default_form="pint", default_parser="pint", standard_units=["rad", "dimensionless", "sr"]):
        ratio = puw.quantity(50, "percent")
        assert puw.get_standard_units(ratio) == puw.unit("dimensionless")
        assert puw.get_standard_units(dimensionality={}) == puw.unit("rad")
        with puw.context():
            puw.configure.add_standard_units("degree")
            assert puw.configure.report()["standard_units"] == ["dimensionless", "sr", "degree"]
            assert puw.standardize(ratio).magnitude == pytest.approx(0.5)
            assert puw.get_standard_units(puw.unit("rad")) == puw.unit("degree")
        assert puw.get_standard_units(ratio) == puw.unit("dimensionless")
        assert puw.get_standard_units(puw.unit("degree")) == puw.unit("rad")


@pytest.mark.parametrize("extra", [[], ["nm", "K", "mole", "dalton", "e", "kJ/(mol*nm)", "kJ/(mol*nm**2)"]])
def test_derive_angular_power_instead_of_discarding_it(extra):
    standards = [*extra, "kJ/mol", "rad", "ps"]
    with puw.context(default_form="pint", default_parser="pint", standard_units=standards):
        stiffness = puw.quantity(1.0, "kJ/mol/degree**2")
        result = puw.standardize(stiffness)
        assert result.units == puw.unit("kJ/mol/rad**2")
        assert result.magnitude == pytest.approx((180 / np.pi) ** 2)
        assert puw.get_standard_units(stiffness, form="string") == "kilojoule / mole / radian ** 2"
        assert puw.get_standard_units(puw.unit("degree/s")) == puw.unit("rad/ps")
        assert puw.get_standard_units(puw.unit("Hz")) == puw.unit("1/ps")


def test_implicit_policy_refuses_mismatched_angle_and_explicit_conversion_remains_available():
    with puw.context(default_form="pint", default_parser="pint", standard_units=["Hz", "rad"]):
        ratio = puw.quantity(50, "percent")
        with pytest.raises(NoStandardsError):
            puw.standardize(ratio)
        assert not puw.are_compatible(ratio, "radian")
        assert puw.standardize(ratio, to_unit="rad").magnitude == pytest.approx(0.5)
        assert puw.are_compatible("degree/s", "rad/s")
        assert not puw.are_compatible("degree/s", "Hz")
        assert not puw.are_compatible("sr", "radian")
    with puw.context(default_form="pint", default_parser="pint", standard_units=["Hz"]):
        with pytest.raises(NoStandardsError):
            puw.get_standard_units(puw.unit("degree/s"))
    with puw.context(default_form="pint", default_parser="pint", standard_units=["rad/s"]):
        with pytest.raises(NoStandardsError):
            puw.get_standard_units(puw.unit("Hz"))


@pytest.mark.parametrize("form", ["openmm.unit", "unyt", "astropy.units", "physipy", "openff.units"])
def test_native_angles_choose_the_angular_standard(form):
    pytest.importorskip(form)
    with puw.context(default_form="pint", default_parser="pint", standard_units=["Hz", "rad/s"]):
        source = puw.unit("degree/s", form=form)
        assert puw.get_standard_units(source, form="pint") == puw.unit("rad/s")
        assert puw.are_compatible(source, puw.unit("rad/s"))
        assert not puw.are_compatible(source, puw.unit("Hz"))


def test_foreign_angle_and_ratio_aliases_do_not_share_a_cached_choice():
    from pint import UnitRegistry

    angular = UnitRegistry()
    ratios = UnitRegistry()
    angular.define("reading = 0.1 * radian")
    ratios.define("reading = 0.1 * percent")
    with puw.context(default_form="pint", default_parser="pint", standard_units=["dimensionless", "rad"]):
        for registry, name in [(angular, "rad"), (ratios, "dimensionless"), (angular, "rad")]:
            assert puw.get_standard_units(registry.Unit("reading")) == puw.unit(name)


def test_lookup_uses_unit_metadata_without_rendering_or_reselecting(monkeypatch):
    from pyunitwizard.api import conversion, standardization

    with puw.context(default_form="pint", default_parser="pint", standard_units=["radian", "dimensionless"]):
        angle = puw.quantity(np.arange(2048.0), "degree")
        ratio = puw.quantity(25, "percent")
        original = conversion.convert
        rendered = []

        def guard_render(value, *args, **kwargs):
            if value is angle and kwargs.get("to_form") == "string":
                rendered.append(value)
            return original(value, *args, **kwargs)

        def fail_select(*args, **kwargs):
            pytest.fail("A warm lookup reselected the standard")

        monkeypatch.setattr(conversion, "convert", guard_render)
        assert puw.get_standard_units(angle) == puw.unit("rad")
        assert puw.get_standard_units(ratio) == puw.unit("dimensionless")
        monkeypatch.setattr(standardization, "_select_standard", fail_select)
        assert puw.get_standard_units(angle) == puw.unit("rad")
        assert puw.get_standard_units(ratio) == puw.unit("dimensionless")
        assert not rendered
