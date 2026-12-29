"""Tests for pyunitwizard.ensure_quantity."""

import numpy as np
import pytest

import pyunitwizard as puw
from pyunitwizard._private.exceptions import ArgumentError


@pytest.fixture(autouse=True)
def _configured():
    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_default_form("pint")
    puw.configure.set_standard_units(["nm", "ps", "kcal", "mole", "K"])


def test_ensure_quantity_parses_string_and_standardizes():
    result = puw.ensure_quantity("3.5 angstroms", dimensionality={"[L]": 1})
    assert puw.is_quantity(result)
    assert puw.get_value(result, to_unit="angstroms") == pytest.approx(3.5)
    # Standardized to the configured length unit (nm).
    assert puw.get_unit(result, to_form="string") == "nanometer"


def test_ensure_quantity_accepts_existing_quantity():
    q = puw.quantity(0.35, "nm")
    result = puw.ensure_quantity(q, dimensionality={"[L]": 1})
    assert puw.get_value(result, to_unit="angstroms") == pytest.approx(3.5)


def test_ensure_quantity_returns_same_already_canonical_quantity():
    quantity = puw.quantity(np.array([0.35, 0.70]), "nm")

    result = puw.ensure_quantity(quantity, dimensionality={"[L]": 1})

    assert result is quantity


def test_ensure_quantity_canonical_fast_path_does_not_run_general_check(monkeypatch):
    quantity = puw.quantity(np.array([0.35, 0.70]), "nm")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("general validation is forbidden on the canonical fast path")

    monkeypatch.setattr("pyunitwizard.api.validation.check", fail_if_called)

    result = puw.ensure_quantity(quantity, dimensionality={"[L]": 1})

    assert result is quantity


def test_ensure_quantity_does_not_infer_incompatible_dimensionality_from_unit():
    quantity = puw.quantity(1.0, "nm")

    with pytest.raises(ArgumentError):
        puw.ensure_quantity(quantity, dimensionality={"[T]": 1})


def test_dimension_queries_preserve_the_callers_mapping():
    required = {"[L]": 1}
    for unit in ("nm", "angstrom", "ps"):
        quantity = puw.quantity(1, unit)
        for obj in (quantity, quantity.units):
            assert puw.check(obj, dimensionality=required) is (unit != "ps")
            assert required == {"[L]": 1}
        if unit == "ps":
            with pytest.raises(ArgumentError):
                puw.ensure_quantity(quantity, dimensionality=required)
        else:
            assert puw.ensure_quantity(quantity, dimensionality=required).units == puw.unit("nm")
        assert required == {"[L]": 1}


def test_standard_unit_queries_preserve_sparse_dimensions_on_miss_and_hit():
    required = {"[L]": 1}
    for _ in range(2):
        assert puw.get_standard_units(dimensionality=required) == puw.unit("nm")
        assert required == {"[L]": 1}


def test_ensure_quantity_reuses_validated_dimensionality_for_standardization(
    monkeypatch,
):
    quantity = puw.quantity(np.array([3.5, 7.0]), "angstrom")

    def fail_if_called(_quantity):
        raise AssertionError("standardization must reuse validated dimensionality")

    monkeypatch.setattr("pyunitwizard.api.standardization._dimensions_and_angle", fail_if_called)

    result = puw.ensure_quantity(quantity, dimensionality={"[L]": 1})

    assert puw.has_unit(result, "nm") is True
    assert np.asarray(puw.get_value(result)).tolist() == pytest.approx([0.35, 0.70])


def test_ensure_quantity_to_unit_without_standardization():
    result = puw.ensure_quantity("0.35 nm", dimensionality={"[L]": 1}, to_unit="angstroms", standardized=False)
    assert puw.get_value(result) == pytest.approx(3.5)


def test_ensure_quantity_batch_positions():
    result = puw.ensure_quantity(
        puw.quantity(np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]]), "angstrom"), dimensionality={"[L]": 1}
    )
    assert np.asarray(puw.get_value(result, to_unit="angstroms")).shape == (2, 3)


@pytest.mark.parametrize("bare", [3.5, [1, 2, 3], (1.0, 2.0, 3.0), np.array([1.0, 2.0]), None])
def test_ensure_quantity_rejects_bare_numbers(bare):
    with pytest.raises(ArgumentError):
        puw.ensure_quantity(bare, dimensionality={"[L]": 1})


def test_ensure_quantity_rejects_wrong_dimensionality():
    with pytest.raises(ArgumentError):
        puw.ensure_quantity("3.5 seconds", dimensionality={"[L]": 1})


def test_ensure_quantity_without_dimensionality_accepts_any_quantity():
    # No dimensionality constraint: any quantity is fine, bare still rejected.
    assert puw.is_quantity(puw.ensure_quantity("3.5 seconds"))
    with pytest.raises(ArgumentError):
        puw.ensure_quantity(3.5)
