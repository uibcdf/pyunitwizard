import pytest

import pyunitwizard as puw
from pyunitwizard.api import comparison, introspection
from pyunitwizard.api.comparison import _compatible_dimensionalities


def _configure_pint():
    puw.configure.reset()
    puw.configure.load_library(["pint"])


def test_similarity_alias_matches_are_close():
    _configure_pint()

    q1 = puw.quantity(1.0, "meter", form="pint")
    q2 = puw.quantity(100.0, "centimeter", form="pint")
    assert puw.similarity(q1, q2)


def test_compatibility_alias_matches_are_compatible():
    _configure_pint()

    assert puw.compatibility("1 meter", "100 centimeter")


def test_are_close_returns_false_for_incompatible_quantities():
    _configure_pint()

    q1 = puw.quantity(1.0, "meter", form="pint")
    q2 = puw.quantity(1.0, "second", form="pint")
    assert not puw.are_close(q1, q2)


def test_are_equal_same_form_guard_returns_false_for_mismatch():
    puw.configure.reset()
    puw.configure.load_library(["pint", "unyt"])

    q_pint = puw.quantity(1.0, "meter", form="pint")
    q_unyt = puw.quantity(1.0, "meter", form="unyt")
    assert not puw.are_equal(q_pint, q_unyt, same_form=True)


def test_are_equal_unit_vs_quantity_falls_back_to_false():
    _configure_pint()

    unit = puw.unit("meter", form="pint")
    quantity = puw.quantity(1.0, "meter", form="pint")
    assert not puw.are_equal(unit, quantity)


def test_are_compatible_dimensionless_cross_form_try_branch():
    _configure_pint()
    assert puw.are_compatible("0.0 radians", puw.quantity(1.0, "radian", form="pint"))


@pytest.mark.parametrize(("target_unit", "compatible"), [("centimeter", True), ("second", False)])
def test_are_compatible_looks_up_each_dimensionality_once(monkeypatch, target_unit, compatible):
    _configure_pint()
    left = puw.quantity(1.0, "meter", form="pint")
    right = puw.quantity(100.0, target_unit, form="pint")
    original = introspection.get_dimensionality
    looked_up = []

    def observe(value):
        looked_up.append(value)
        return original(value)

    monkeypatch.setattr(introspection, "get_dimensionality", observe)
    monkeypatch.setattr(comparison, "get_dimensionality", observe)

    assert puw.are_compatible(left, right) is compatible
    assert len(looked_up) == 2
    assert looked_up[0] is left and looked_up[1] is right


def test_compatible_dimensionalities_fills_missing_keys_in_dim1():
    dim1 = {"[L]": 1}
    dim2 = {"[L]": 1, "[M]": 0, "[T]": 0, "[K]": 0, "[mol]": 0, "[A]": 0, "[Cd]": 0}

    assert _compatible_dimensionalities(dim1, dim2)
    assert dim1["[M]"] == 0
