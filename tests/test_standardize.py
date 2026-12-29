# This file contains test for get_standard_units and standardize
from itertools import permutations

import numpy as np
import openmm.unit as openmm_unit
import pytest
import unyt

import pyunitwizard as puw
from pyunitwizard._private.exceptions import NoStandardsError
from pyunitwizard.api.standardization import _standard_units_lstsq

puw.configure.reset()
puw.configure.load_library(["pint", "openmm.unit", "unyt"])

### Tests for get standard units ####


def test_raises_no_standard_error():
    puw.configure.reset()
    puw.configure.load_library(["pint"])

    with pytest.raises(NoStandardsError):
        quantity = puw.quantity(value=3.0, unit="radian", form="pint")
        puw.get_standard_units(quantity)

    with pytest.raises(NoStandardsError):
        quantity = puw.quantity(value=3.0, unit="meter", form="pint")
        puw.get_standard_units(quantity)


def test_get_standard_units_pint_quantity():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm", "ps", "kcal", "mole"])

    quantity = puw.quantity(value=[3.0, 5.0, 5.0], unit="joules", form="pint")
    standard_unit = puw.get_standard_units(quantity)
    assert standard_unit == "kcal"


def test_get_standard_units_openmm_quantity():
    puw.configure.reset()
    puw.configure.load_library(["pint", "openmm.unit"])
    puw.configure.set_standard_units([openmm_unit.meter, openmm_unit.second, openmm_unit.joule])

    quantity = puw.quantity(value=5.0, unit=openmm_unit.centimeter / openmm_unit.picosecond, form="openmm.unit")
    standard_unit = puw.get_standard_units(quantity)
    assert standard_unit == "meter/second"


def test_get_standard_units_unyt_quantity():
    puw.configure.reset()
    puw.configure.load_library(["pint", "unyt"])
    puw.configure.set_standard_units([unyt.m, unyt.s, unyt.J])

    quantity = puw.quantity(value=5.0, unit=unyt.cm / unyt.ps, form="unyt")
    standard_unit = puw.get_standard_units(quantity, form="string")
    assert standard_unit == "meter / second"


def test_get_standard_units_dimensionality():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm", "ps", "kcal", "mole"])

    standard_unit = puw.get_standard_units(dimensionality={"[L]": 1}, form="string")
    assert standard_unit == "nanometer"

    standard_unit = puw.get_standard_units(dimensionality={"[L]": 1})
    unit = puw.unit("nanometer", form="pint")
    assert standard_unit == unit


def test_get_standard_units_adimensional_from_dimensionality_only():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["radian"])

    standard_unit = puw.get_standard_units(dimensionality={}, form="string")
    assert standard_unit == "radian"


def test_get_standard_units_populates_dimensionality_cache():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm", "ps"])

    assert puw.kernel.standard_units_by_dimensionality_cache == {}

    standard_unit = puw.get_standard_units(dimensionality={"[L]": 1}, form="string")

    assert standard_unit == "nanometer"
    assert puw.kernel.standard_units_by_dimensionality_cache[(1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)] == "nm"


def test_set_standard_units_invalidates_dimensionality_cache():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm"])

    assert puw.get_standard_units(dimensionality={"[L]": 1}, form="string") == "nanometer"
    assert puw.kernel.standard_units_by_dimensionality_cache

    puw.configure.set_standard_units(["angstrom"])

    assert puw.kernel.standard_units_by_dimensionality_cache == {}
    assert puw.get_standard_units(dimensionality={"[L]": 1}, form="string") == "angstrom"


### Tests for standardize ###


def test_standardize_pint_quantity():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm", "ps", "kcal", "mole"])

    quantity = puw.quantity(1.0, "meter", form="pint")
    quantity = puw.standardize(quantity)
    assert np.allclose(puw.get_value(quantity), 1e9)
    assert quantity.units == "nanometer"

    quantity = puw.quantity([1e-12, 2e-12], "second", form="pint")
    quantity = puw.standardize(quantity)
    assert np.allclose(puw.get_value(quantity), [1.0, 2.0])
    assert quantity.units == "picosecond"


def test_standardize_already_canonical_quantity_returns_same_object():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm"])

    quantity = puw.quantity([1.0, 2.0], "nm", form="pint")

    assert puw.standardize(quantity) is quantity


def test_standardize_canonical_fast_path_does_not_recompute_dimensionality(
    monkeypatch,
):
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm"])
    quantity = puw.quantity([1.0, 2.0], "nm", form="pint")

    def fail_if_called(_quantity):
        raise AssertionError("dimensionality lookup is forbidden on the fast path")

    monkeypatch.setattr("pyunitwizard.api.standardization._dimensions_and_angle", fail_if_called)

    assert puw.standardize(quantity) is quantity


def test_standardize_does_not_bypass_first_standard_for_same_dimensionality():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm", "angstrom"])
    quantity = puw.quantity(1.0, "angstrom", form="pint")

    output = puw.standardize(quantity)

    assert output is not quantity
    assert puw.has_unit(output, "nm") is True


def test_standardize_keeps_form_conversion_for_canonical_unit():
    puw.configure.reset()
    puw.configure.load_library(["pint", "openmm.unit"])
    puw.configure.set_default_form("pint")
    puw.configure.set_standard_units(["nm"])

    quantity = puw.quantity([1.0, 2.0], "nm", form="openmm.unit")
    output = puw.standardize(quantity)

    assert output is not quantity
    assert puw.get_form(output) == "pint"
    assert puw.has_unit(output, "nm") is True


def test_standardize_openmm_quantity():
    puw.configure.reset()
    puw.configure.load_library(["pint", "openmm.unit"])
    puw.configure.set_standard_units(["nm", "ps", "kcal", "mole"])

    quantity = puw.quantity(1.0, openmm_unit.meter, form="openmm.unit")
    quantity = puw.standardize(quantity)
    assert np.allclose(puw.get_value(quantity), 1e9)
    assert puw.get_unit(quantity) == "nanometer"

    quantity = puw.quantity([1e-12, 2e-12], openmm_unit.second, form="openmm.unit")
    quantity = puw.standardize(quantity)
    assert np.allclose(puw.get_value(quantity), [1.0, 2.0])
    assert puw.get_unit(quantity) == "picosecond"


def test_standardize_unyt_quantity():
    puw.configure.reset()
    puw.configure.load_library(["pint", "unyt"])
    puw.configure.set_standard_units(["nm", "ps", "kcal", "mole"])

    quantity = puw.quantity(1.0, unyt.m, form="unyt")
    quantity = puw.standardize(quantity)
    assert np.allclose(puw.get_value(quantity), 1e9)
    assert str(puw.get_unit(quantity)) == "nanometer"

    quantity = puw.quantity([1e-12, 2e-12], unyt.s, form="unyt")
    quantity = puw.standardize(quantity)
    assert np.allclose(puw.get_value(quantity), [1.0, 2.0])
    assert str(puw.get_unit(quantity)) == "picosecond"


def test_get_standard_units_uses_tentative_base_standards_for_combinations():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm*ps"])

    standard_unit = puw.get_standard_units(dimensionality={"[L]": 1, "[T]": 1}, form="string")
    assert standard_unit == "nm*ps"


@pytest.mark.parametrize("first", ["string", "pint", "openmm.unit", "unyt"])
def test_direct_compound_standard_honors_the_requested_form(first):
    with puw.context(default_form="pint", default_parser="pint", standard_units=["N", "m/s", "cm/s"]):
        source = puw.unit("km/h")
        for form in (first, "string", "pint", "openmm.unit", "unyt", first):
            expected = "m/s" if form == "string" else puw.unit("m/s", form=form)
            for result in (puw.get_standard_units(source, form=form), puw.standardize(source, to_form=form)):
                assert puw.get_form(result) == form
                assert result == expected

        assert puw.get_standard_units(source) == "m/s"
        assert puw.get_form(puw.standardize(source)) == "pint"
        speed = puw.standardize(puw.quantity(3.6, "km/h"))
        assert speed.units == puw.unit("m/s")
        assert speed.magnitude == pytest.approx(1.0)


def test_compound_cache_reuses_the_first_standard_until_the_policy_changes():
    speed = {"[L]": 1, "[T]": -1}
    with puw.context(default_form="pint", default_parser="pint", standard_units=["m/s", "km/h"]):
        assert puw.get_standard_units(dimensionality=speed, form="string") == "m/s"
        assert list(puw.kernel.standard_units_by_dimensionality_cache.values()) == ["m/s"]
        with puw.context(standard_units=["km/h", "m/s"]):
            assert puw.get_standard_units(dimensionality=speed, form="pint") == puw.unit("km/h")
            assert puw.get_standard_units(dimensionality=speed, form="string") == "km/h"
        assert puw.get_standard_units(dimensionality=speed, form="string") == "m/s"


def test_native_compound_standard_can_be_requested_in_a_different_backend():
    native = openmm_unit.meter / openmm_unit.second
    with puw.context(default_form="pint", default_parser="pint", standard_units=[native]):
        source = puw.unit("km/h")
        for _ in range(2):
            result = puw.get_standard_units(source, form="pint")
            assert puw.get_form(result) == "pint"
            assert result == puw.unit("m/s")
            assert puw.get_standard_units(source) == native
            assert isinstance(puw.get_standard_units(source, form="string"), str)


@pytest.mark.parametrize("other", ["J", "kg/s", "kg*m/s"])
def test_standardize_mass_uses_a_sufficient_basis_in_any_order(other):
    mass = puw.quantity(1000.0, "g", form="pint", parser="pint")
    for standards in permutations(["m", "kg/m**3", other]):
        with puw.context(default_form="pint", default_parser="pint", standard_units=list(standards)):
            for _ in range(2):
                result = puw.standardize(mass)
                assert result.units == puw.unit("kg")
                assert result.magnitude == pytest.approx(1.0)


def test_mass_standardization_still_requires_sufficient_dimensions():
    with puw.context(default_form="pint", default_parser="pint", standard_units=["m", "J"]):
        with pytest.raises(NoStandardsError):
            puw.standardize(puw.quantity(1000.0, "g"))


@pytest.mark.parametrize("standards", [["N", "m/s"], ["m/s", "N"]])
def test_standardize_power_from_compound_standards(standards):
    with puw.context(default_form="pint", default_parser="pint", standard_units=standards):
        power = puw.quantity(1.0, "kW")
        expected = puw.unit("N*m/s")
        for _ in range(2):
            result = puw.standardize(power)
            assert result.units == expected
            assert result.magnitude == pytest.approx(1000.0)
            assert puw.get_standard_units(dimensionality={"[M]": 1, "[L]": 2, "[T]": -3}) == expected


def test_compound_standards_must_span_the_requested_dimensions():
    with puw.context(default_form="pint", default_parser="pint", standard_units=["N", "kN"]):
        with pytest.raises(NoStandardsError):
            puw.standardize(puw.quantity(1.0, "W"))


@pytest.mark.parametrize("lengths", [("nm", "angstrom"), ("nm", "angstrom", "pm"), ("nm", "nm**2", "nm**3")])
def test_redundant_standards_preserve_derived_speed(lengths):
    scales = {"nm": 1.0, "angstrom": 10.0, "pm": 1000.0}
    for standards in permutations((*lengths, "ps")):
        with puw.context(default_form="pint", default_parser="pint", standard_units=standards):
            first = next(name for name in standards if name in scales)
            speed = puw.quantity(1.0, "nm/ps")
            for _ in range(2):
                result = puw.standardize(speed)
                assert result.units == puw.unit(f"{first}/ps")
                assert result.magnitude == pytest.approx(scales[first])


@pytest.mark.parametrize(
    ("standards", "expected"),
    [
        (["nm**3"], "nm"),
        (["nm**2"], "nm"),
        (["kg", "kg/m**3"], "m"),
        (["kg/m**3", "kg"], "m"),
    ],
)
def test_derive_length_from_powered_standards(standards, expected):
    with puw.context(default_form="pint", default_parser="pint", standard_units=standards):
        length = puw.quantity(1000, "pm") if expected == "nm" else puw.quantity(1000, "mm")
        for _ in range(2):
            result = puw.standardize(length)
            assert result.units == puw.unit(expected)
            assert result.magnitude == pytest.approx(1.0)
            assert puw.standardize(length.units) == puw.unit(expected)
            assert puw.get_standard_units(dimensionality={"[L]": 1}) == puw.unit(expected)
        with pytest.raises(NoStandardsError):
            puw.standardize(puw.quantity(1.0, "s"))


def test_fractional_standard_preserves_precision_in_text_and_cache():
    with puw.context(default_form="pint", default_parser="pint", standard_units=["liter"]):
        length = puw.quantity(1.0, "m")
        for _ in range(2):
            label = puw.get_standard_units(length, form="string")
            assert puw.get_dimensionality(puw.unit(label)) == puw.get_dimensionality(length)
            result = puw.standardize(length)
            assert result.units == puw.unit("liter") ** (1 / 3)
            assert result.magnitude == pytest.approx(10.0)
            assert result.to("m").magnitude == pytest.approx(1.0)
            text = puw.standardize(length, to_form="string")
            assert puw.quantity(text).to("m").magnitude == pytest.approx(1.0)


@pytest.mark.parametrize("form", ["openmm.unit", "unyt", "astropy.units", "openff.units"])
def test_liter_root_is_evaluated_in_the_requested_backend(form):
    if form == "openff.units":
        pytest.importorskip("openff.units")
    with puw.context(default_form="pint", default_parser="pint", standard_units=["liter"]):
        length = puw.quantity(1.0, "m")
        for target in ("pint", form, "pint"):
            unit = puw.get_standard_units(length, form=target)
            assert puw.get_form(unit) == target
            assert puw.get_dimensionality(unit) == puw.get_dimensionality(length)
            result = puw.standardize(length, to_form=target)
            assert puw.get_value(result) == pytest.approx(10.0)
            assert puw.get_value(result, to_unit="m") == pytest.approx(1.0)


@pytest.mark.parametrize("form", ["openmm.unit", "astropy.units", "openff.units", "unyt"])
def test_fractional_standard_returns_to_pint_with_its_original_dimension(form):
    pytest.importorskip(form)
    with puw.context(default_form=form, default_parser="pint", standard_units=["liter", "s"]):
        for name in ("m", "m/s"):
            source = puw.unit(name, form=form)
            result = puw.standardize(source)
            back = puw.convert(result, to_form="pint", to_type="unit")
            assert puw.get_dimensionality(back) == puw.get_dimensionality(source)
            restored = puw.convert(back, to_form=form, to_type="unit")
            assert puw.get_dimensionality(restored) == puw.get_dimensionality(source)
            for values in (1.0, np.array([0.0, 1.0, -2.0])):
                quantity = puw.quantity(values, name, form=form)
                converted = puw.convert(puw.standardize(quantity), to_form="pint", to_unit=name)
                np.testing.assert_allclose(converted.magnitude, values, rtol=1e-12)


def test_fractional_power_with_an_independent_time_standard():
    with puw.context(default_form="pint", default_parser="pint", standard_units=["nm**3", "ps"]):
        speed = puw.quantity(np.array([0, 1000, -2000]), "pm/ps")
        for form in ("pint", "openmm.unit", "unyt", "pint"):
            result = puw.standardize(speed, to_form=form)
            assert puw.get_form(result) == form
            assert puw.get_unit(result) == puw.unit("nm/ps", form=form)
            np.testing.assert_allclose(puw.get_value(result), [0, 1, -2])


def test_nearby_exponents_are_distinct_unless_the_difference_is_solver_noise():
    with puw.context(default_form="pint", default_parser="pint", standard_units=["m/s"]):
        with pytest.raises(NoStandardsError):
            puw.get_standard_units(dimensionality={"[L]": 1, "[T]": -1.000001})
    with puw.context(default_form="pint", default_parser="pint", standard_units=["m"]):
        target = puw.get_standard_units(dimensionality={"[L]": 1.000001})
        assert puw.get_dimensionality(target)["[L]"] == 1.000001
        puw.configure.add_standard_units("cm**1.000001")
        assert puw.get_standard_units(puw.unit("m")) == puw.unit("m")
        assert puw.get_standard_units(target) == puw.unit("cm**1.000001")


def test_independent_basis_keeps_explicit_area_and_volume():
    with puw.context(default_form="pint", default_parser="pint", standard_units=["cm**3", "dm**2", "m", "s"]):
        for unit in ("cm**3", "dm**2", "m", "m/s"):
            assert puw.get_standard_units(puw.unit(unit)) == puw.unit(unit)
    with puw.context(default_form="pint", default_parser="pint", standard_units=["m", "cm", "mm"]):
        with pytest.raises(NoStandardsError):
            puw.standardize(puw.quantity(1.0, "m/s"))


@pytest.fixture
def standard_solve_shapes(monkeypatch):
    original = np.linalg.lstsq
    calls = []

    def count_solves(matrix, *args, **kwargs):
        calls.append(matrix.shape)
        return original(matrix, *args, **kwargs)

    monkeypatch.setattr(np.linalg, "lstsq", count_solves)
    return calls


def test_derived_unit_needs_only_one_solve_with_an_extended_basis(standard_solve_shapes):
    with puw.context(default_form="pint", default_parser="pint", standard_units=["m", "cm", "kg/m**3"]):
        for _ in range(2):
            assert puw.get_standard_units(puw.unit("kg*m")) == puw.unit("kg*m")
        assert standard_solve_shapes == [(len(puw.kernel.order_fundamental_units), 2)]


def test_unsatisfied_fundamental_basis_is_only_solved_once(standard_solve_shapes):
    with puw.context(default_form="pint", default_parser="pint", standard_units=["m", "s"]):
        with pytest.raises(NoStandardsError):
            puw.get_standard_units(dimensionality={"[M]": 1, "[L]": 2, "[T]": -3})
        assert len(standard_solve_shapes) == 1


def test_standardize_unit_input_returns_standard_unit():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm", "ps"])

    standardized_unit = puw.standardize(puw.unit("meter", form="pint"))
    assert puw.get_unit(standardized_unit) == "nanometer"


def test_get_standard_units_without_args_uses_adimensional_standard():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["radian"])

    standard_unit = puw.get_standard_units(form="string")
    assert standard_unit == "radian"


def test_get_standard_units_combination_raises_without_fundamental_standards():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["radian"])

    with pytest.raises(NoStandardsError):
        puw.get_standard_units(dimensionality={"[L]": 1, "[T]": 1}, form="string")


def test_standard_units_lstsq_returns_none_when_unsatisfied():
    solution = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    standards = {"second": np.array([0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0])}
    assert _standard_units_lstsq(solution, standards) is None


def test_standardize_resolves_the_input_form_once(monkeypatch):
    """standardize() must not re-resolve a form it has already resolved.

    It resolves the input form and then hands it to
    ``_matching_configured_standard``; that helper previously resolved the very
    same object again.
    """
    import importlib

    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm", "ps"])

    standardization = importlib.import_module("pyunitwizard.api.standardization")
    original_get_form = standardization.get_form
    inputs = []

    def counting_get_form(item, *args, **kwargs):
        inputs.append(item)
        return original_get_form(item, *args, **kwargs)

    monkeypatch.setattr(standardization, "get_form", counting_get_form)

    quantity = puw.quantity(1.0, "meter", form="pint")
    puw.standardize(quantity)

    assert inputs == [quantity]


def test_get_dimensionality_extracts_the_unit_without_reconverting(monkeypatch):
    """get_dimensionality() must not re-enter convert() to read the unit.

    The unit is only used to build the cache key, so it is taken from the form
    dispatch already resolved. Routing it through the public ``get_unit()``
    re-entered ``convert()`` and resolved the same form twice more.
    """
    import importlib

    puw.configure.reset()
    puw.configure.load_library(["pint"])

    # Built before instrumenting: quantity() legitimately goes through convert().
    quantity = puw.quantity(1.0, "nanometer", form="pint")

    conversion = importlib.import_module("pyunitwizard.api.conversion")
    calls = []
    original_convert = conversion.convert

    def counting_convert(*args, **kwargs):
        calls.append(args[:1])
        return original_convert(*args, **kwargs)

    monkeypatch.setattr(conversion, "convert", counting_convert)

    assert puw.get_dimensionality(quantity)["[L]"] == 1

    assert calls == []


def test_canonical_standards_keeps_the_first_unit_of_each_dimensionality():
    """Deduplication by dimensionality must survive being precomputed.

    The observable consequence is covered by
    ``test_standardize_does_not_bypass_first_standard_for_same_dimensionality``;
    this pins the derived list that now carries it.
    """
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm", "angstrom"])

    from pyunitwizard import kernel

    assert [unit for unit, _ in kernel.canonical_standards] == ["nm"]


def test_matching_configured_standard_extracts_the_unit_once(monkeypatch):
    """The candidate scan must not re-extract the source unit per standard."""
    import importlib

    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm", "ps", "kelvin", "mole"])

    introspection = importlib.import_module("pyunitwizard.api.introspection")
    standardization = importlib.import_module("pyunitwizard.api.standardization")
    original_unit_of = introspection.unit_of
    calls = []

    def counting_unit_of(quantity_or_unit, form):
        calls.append(form)
        return original_unit_of(quantity_or_unit, form)

    monkeypatch.setattr(standardization, "unit_of", counting_unit_of)

    # A miss walks every candidate; the extraction must still happen once.
    standardization._matching_configured_standard(puw.quantity(1.0, "meter", form="pint"), "pint", form_in="pint")

    assert calls == ["pint"]


def test_get_standard_units_cache_hit_does_not_reconvert(monkeypatch):
    """A cache hit must not rebuild the standard unit from its string.

    The cache stores the standard as a string, so the hit path used to run a
    full conversion to turn it back into a unit -- which was the entire cost of
    a hit. It now resolves through the memoized helper.
    """
    import importlib

    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_standard_units(["nm", "ps"])

    quantity = puw.quantity(1.0, "meter", form="pint")
    first = puw.get_standard_units(quantity)  # populates the cache

    standardization = importlib.import_module("pyunitwizard.api.standardization")
    calls = []
    original_convert = standardization.convert

    def counting_convert(*args, **kwargs):
        calls.append(args[:1])
        return original_convert(*args, **kwargs)

    monkeypatch.setattr(standardization, "convert", counting_convert)

    second = puw.get_standard_units(quantity)

    assert calls == []
    assert second == first
