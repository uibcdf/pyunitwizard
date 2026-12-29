"""Pint quantities from other registries must enter the shared kernel safely."""

import pint
import pytest

import pyunitwizard as puw
from pyunitwizard._private.exceptions import ArgumentError
from pyunitwizard.forms import api_pint


def test_foreign_pint_quantity_is_recognized_and_rebuilt_in_kernel_registry():
    foreign = pint.UnitRegistry()
    quantity = foreign.Quantity(3.0, "nanometer")

    assert puw.get_form(quantity) == "pint"
    assert puw.is_quantity(quantity)
    assert puw.is_unit(quantity.units)

    converted = puw.convert(quantity, to_form="pint")
    assert converted._REGISTRY is api_pint.ureg
    assert converted.magnitude == pytest.approx(3.0)
    assert converted + api_pint.ureg.Quantity(1.0, "nanometer") == api_pint.ureg.Quantity(4.0, "nanometer")
    assert puw.convert(quantity)._REGISTRY is api_pint.ureg
    assert puw.convert(quantity, to_unit="angstrom").magnitude == pytest.approx(30.0)


def test_foreign_pint_quantity_with_different_definition_is_rejected():
    foreign = pint.UnitRegistry(on_redefinition="ignore")
    foreign.define("nanometer = 2e-9 * meter = nm")
    quantity = foreign.Quantity(3.0, "nanometer")

    with pytest.raises(ValueError, match="different definition"):
        puw.convert(quantity, to_form="pint")


def test_foreign_affine_pint_unit_retains_its_offset():
    foreign = pint.UnitRegistry()
    quantity = foreign.Quantity(25.0, "degree_Celsius")

    converted = puw.convert(quantity, to_unit="kelvin", to_form="pint")
    assert converted._REGISTRY is api_pint.ureg
    assert converted.magnitude == pytest.approx(298.15)


def test_dimensionality_is_independent_of_registry_and_lookup_order():
    first, second = pint.UnitRegistry(), pint.UnitRegistry()
    first.define("sensor_unit = 2 * meter")
    second.define("sensor_unit = 3 * second")
    charge = {"[A]": 1, "[T]": 1}
    for registry in (first, second, api_pint.ureg, second, first):
        quantity = registry.Quantity(1, "coulomb")
        for obj in (quantity, quantity.units):
            dims = puw.get_dimensionality(obj)
            assert {name: power for name, power in dims.items() if power} == charge
            dims.clear()
    for registry, dimension in ((first, "[L]"), (second, "[T]"), (first, "[L]")):
        assert puw.get_dimensionality(registry.Unit("sensor_unit"))[dimension] == 1


def test_foreign_alias_cannot_pass_canonical_dimension_validation():
    external = pint.UnitRegistry(on_redefinition="ignore")
    external.define("@alias angstrom = A")
    length = external.Quantity(3, "angstrom")
    with puw.context(default_form="pint", default_parser="pint", standard_units=["A", "nm"]):
        # has_unit interprets aliases in the source registry. The policy uses amperes.
        assert puw.has_unit(length, "A")
        assert not puw.check(length, dimensionality={"[A]": 1})
        with pytest.raises(ArgumentError):
            puw.ensure_quantity(length, dimensionality={"[A]": 1})
        result = puw.standardize(length)
        assert result._REGISTRY is api_pint.ureg
        assert result.units == api_pint.ureg.nanometer
        assert result.magnitude == pytest.approx(0.3)
        assert puw.standardize(result) is result


def test_canonical_name_does_not_bypass_foreign_scale_verification():
    external = pint.UnitRegistry(on_redefinition="ignore")
    external.define("nanometer = 2e-9 * meter = nm")
    length = external.Quantity(3, "nm")
    with puw.context(default_form="pint", default_parser="pint", standard_units=["nm"]):
        for operation in (puw.standardize, puw.ensure_quantity):
            with pytest.raises(ValueError, match="different definition"):
                operation(length)
