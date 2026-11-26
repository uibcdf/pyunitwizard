import importlib
from contextlib import nullcontext

import pytest
import smonitor

import pyunitwizard as puw
from pyunitwizard._private.exceptions import ArgumentError
from pyunitwizard.forms import dict_make_quantity


def _configure_pint():
    puw.configure.reset()
    puw.configure.load_library(["pint"])


def test_convert_raises_argument_error_for_invalid_to_type():
    _configure_pint()

    with pytest.raises(ArgumentError):
        puw.convert("1 meter", to_type="invalid")


def test_convert_string_unit_to_string_unit_keeps_unit_path():
    _configure_pint()

    output = puw.convert("meter", to_form="string", to_type="unit", parser="pint")
    assert output == "meter"


def test_convert_string_unit_to_pint_unit_keeps_unit_path():
    _configure_pint()

    output = puw.convert("meter", to_form="pint", to_type="unit", parser="pint")
    assert str(output) == "meter"


def test_convert_quantity_to_string_value_returns_stringified_value():
    _configure_pint()

    quantity = puw.quantity(3, "meter", form="pint")
    output = puw.convert(quantity, to_form="string", to_type="value")
    assert output == "3"


def test_convert_string_quantity_to_string_value_uses_string_path():
    _configure_pint()

    output = puw.convert("3 meter", to_form="string", to_type="value", parser="pint")
    assert output == "3"


def test_convert_string_quantity_without_explicit_target_still_parses():
    _configure_pint()

    output = puw.convert("1 meter")
    assert puw.get_form(output) == "pint"
    assert puw.get_value(output) == pytest.approx(1.0)


def test_convert_string_quantity_with_parser_without_explicit_target_still_parses():
    _configure_pint()

    output = puw.convert("1 meter", parser="pint")
    assert puw.get_form(output) == "pint"
    assert puw.get_value(output) == pytest.approx(1.0)


def test_convert_pint_unit_to_string_unit_keeps_unit_path():
    _configure_pint()

    unit = puw.unit("meter", form="pint")
    output = puw.convert(unit, to_form="string", to_type="unit")
    assert output == "meter"


def test_convert_to_unit_string_without_numeric_prefix_works_with_astropy_default_parser():
    pytest.importorskip("astropy.units")

    puw.configure.reset()
    puw.configure.load_library(["astropy.units", "pint"])

    quantity = puw.quantity([1.0, 2.0], "meter", form="pint", parser="pint")
    converted = puw.convert(quantity, to_form="pint", to_unit="centimeter")

    assert puw.get_unit(converted, to_form="string") == "centimeter"
    assert puw.get_value(converted).tolist() == [100.0, 200.0]


def test_get_value_to_unit_string_without_numeric_prefix_works_with_astropy_default_parser():
    pytest.importorskip("astropy.units")

    puw.configure.reset()
    puw.configure.load_library(["astropy.units", "pint"])

    quantity = puw.quantity([100.0, 200.0], "centimeter", form="pint", parser="pint")
    values_in_meter = puw.get_value(quantity, to_unit="meter")

    assert values_in_meter.tolist() == [1.0, 2.0]


@pytest.mark.parametrize("form", ["pint", "astropy.units", "openmm.unit", "unyt"])
@pytest.mark.parametrize("unit", ["angstrom", "nanometer"])
def test_quantity_with_bare_unit_works_with_astropy_default_parser(form, unit):
    pytest.importorskip("astropy.units")
    puw.configure.reset()
    try:
        puw.configure.load_library(["astropy.units", "pint"])

        quantity = puw.quantity(3.5, unit, form=form)

        assert puw.get_form(quantity) == form
        assert puw.get_value(quantity, to_unit=unit) == pytest.approx(3.5)
        assert puw.configure.get_default_parser() == "astropy.units"
    finally:
        puw.configure.reset()


@pytest.mark.parametrize("form", ["pint", "astropy.units", "string"])
@pytest.mark.parametrize("unit", ["angstrom", "nanometer", "2 angstrom"])
def test_convert_string_to_unit_works_with_explicit_astropy_parser(form, unit):
    pytest.importorskip("astropy.units")
    puw.configure.reset()
    try:
        puw.configure.load_library(["astropy.units", "pint"])

        output = puw.convert(unit, to_form=form, to_type="unit", parser="astropy.units")

        if form == "string":
            assert output == ("nm" if unit == "nanometer" else "Angstrom")
        else:
            expected = puw.unit("nanometer" if unit == "nanometer" else "angstrom", form=form, parser="pint")
            assert puw.are_equal(output, expected)
    finally:
        puw.configure.reset()


def test_string_target_unit_reuses_the_resolved_target_form(monkeypatch):
    _configure_pint()
    quantity = puw.quantity(1.0, "nanometer", form="pint")
    conversion_module = importlib.import_module("pyunitwizard.api.conversion")
    original_get_form = conversion_module.get_form
    calls = []

    def counting_get_form(item, *args, **kwargs):
        calls.append(item)
        return original_get_form(item, *args, **kwargs)

    monkeypatch.setattr(conversion_module, "get_form", counting_get_form)

    assert puw.get_value(quantity, to_unit="angstrom") == pytest.approx(10.0)
    assert calls == [quantity]


def test_pint_string_unit_builds_only_the_requested_quantities(monkeypatch):
    with puw.context(default_form="pint", default_parser="pint"):
        first_unit = puw.unit("angstrom**2")
        second_unit = puw.unit("angstrom**2")
        assert first_unit == second_unit
        assert first_unit is not second_unit

        original = dict_make_quantity["pint"]
        constructed = []

        def observe_construction(value, unit):
            constructed.append(value)
            return original(value, unit)

        monkeypatch.setitem(dict_make_quantity, "pint", observe_construction)
        first = puw.quantity(2.25, "angstrom**2")
        second = puw.quantity(2.25, "angstrom**2")

        assert first is not second
        assert first.units == second.units == first_unit
        assert first.magnitude.hex() == second.magnitude.hex() == (2.25).hex()
        assert constructed == [2.25, 2.25]


def test_convert_redundant_passthrough_records_aggregated_counter():
    manager = smonitor.get_manager()
    manager.configure(profile="user", handlers=[], event_buffer_size=20)
    manager._redundant_conversions_by_callsite.clear()
    manager._redundant_conversions_recent.clear()

    _configure_pint()

    quantity = puw.quantity(1.0, "nanometer", form="pint")
    output = puw.convert(quantity, to_form="pint")

    assert output is quantity
    report = manager.report()
    assert report["redundant_conversions_total"] >= 1
    assert report["top_redundant_conversions"]


@pytest.mark.parametrize(
    ("enabled", "restrictions"),
    [(False, {}), (True, {"extra": False}), (True, {"inherited_context": False})],
)
def test_convert_skips_redundant_telemetry_preparation_when_restricted(monkeypatch, enabled, restrictions):
    from pyunitwizard.api import conversion

    scope = nullcontext()
    if restrictions:
        if not hasattr(smonitor, "diagnostic_scope"):
            pytest.skip("This SMonitor version does not support scoped capture")
        scope = smonitor.diagnostic_scope(smonitor.CapturePolicy(**restrictions))

    _configure_pint()
    quantity = puw.quantity(1.25, "nanometer", form="pint")
    manager = smonitor.get_manager()
    previous_enabled = manager.enabled
    callsite_reads = []

    def read_callsite():
        callsite_reads.append(True)
        return "test.private:convert:1"

    monkeypatch.setattr(conversion, "_external_callsite", read_callsite)
    before = manager.report()["redundant_conversions_total"]
    manager.configure(enabled=enabled, handlers=[])
    try:
        with scope:
            assert puw.convert(quantity, to_unit="nanometer") is quantity
    finally:
        manager.configure(enabled=previous_enabled, handlers=[])

    assert callsite_reads == []
    assert manager.report()["redundant_conversions_total"] == before


def test_convert_quantity_already_in_target_unit_returns_same_object():
    _configure_pint()
    quantity = puw.quantity([1.0, 2.0], "nanometer", form="pint")

    output = puw.convert(quantity, to_unit="nm")

    assert output is quantity


def test_convert_exact_unit_fast_path_still_validates_parser():
    _configure_pint()
    quantity = puw.quantity(1.0, "nanometer", form="pint")

    with pytest.raises(ValueError):
        puw.convert(quantity, to_unit="nm", parser="not-a-parser")
