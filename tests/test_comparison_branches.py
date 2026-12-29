import pyunitwizard as puw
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


def test_compatible_dimensionalities_defaults_missing_dimensions_without_mutation():
    dim1 = {"[L]": 1}
    dim2 = {"[L]": 1, "[M]": 0, "[T]": 0, "[K]": 0, "[mol]": 0, "[A]": 0, "[Cd]": 0}

    assert _compatible_dimensionalities(dim1, dim2)
    assert _compatible_dimensionalities(dim2, dim1)
    assert dim1 == {"[L]": 1}
    assert not _compatible_dimensionalities(dim1, {"[L]": 1, "[unexpected]": 0})
