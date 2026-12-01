import json

import pytest

import pyunitwizard as puw
import pyunitwizard._depdigest as puw_depdigest


def test_depdigest_runtime_policy_has_expected_hard_and_soft_dependencies():
    hard = {name for name, metadata in puw_depdigest.LIBRARIES.items() if metadata.get("type") == "hard"}
    soft = {name for name, metadata in puw_depdigest.LIBRARIES.items() if metadata.get("type") == "soft"}

    assert hard == {"numpy", "pint", "argdigest"}
    assert soft == {
        "ackredit",
        "unyt",
        "openmm.unit",
        "astropy.units",
        "physipy",
        "quantities",
        "openff.units",
        "cf_units",
        "h5py",
        "zarr",
        "pyarrow",
        "ucumvert",
        "asdf",
        "asdf_astropy",
    }


def test_depdigest_mapping_is_consistent_with_supported_forms():
    mapping = puw_depdigest.MAPPING
    supported = set(puw.configure.get_libraries_supported())

    assert set(mapping.keys()) == {
        "pint",
        "unyt",
        "openmm.unit",
        "astropy.units",
        "physipy",
        "quantities",
        "openff.units",
    }
    assert set(mapping.values()).issubset(set(puw_depdigest.LIBRARIES))
    assert set(mapping.keys()).issubset(supported)


def test_argdigest_install_hint_uses_uibcdf_conda():
    route = puw_depdigest.LIBRARIES["argdigest"]
    assert route["pypi"] is None
    assert route["conda"] == "argdigest"
    assert route["channel"] == "uibcdf"


@pytest.mark.parametrize("profile", ["user", "agent"])
def test_loading_a_missing_backend_emits_an_installation_diagnostic(profile, monkeypatch, capsys, tmp_path):
    from depdigest._private.smonitor import PACKAGE_ROOT
    from depdigest.core import checker
    from smonitor.core import manager as manager_module
    from smonitor.handlers.console import ConsoleHandler
    from smonitor.handlers.json import JsonHandler

    events_path = tmp_path / "events.jsonl"
    handler = ConsoleHandler() if profile == "user" else JsonHandler(str(events_path))
    manager = manager_module.Manager()
    monkeypatch.setattr(manager_module, "_manager_singleton", manager)
    manager.configure(
        config_path=PACKAGE_ROOT,
        profile=profile,
        handlers=[handler],
        level="WARNING",
        event_buffer_size=16,
        capture_logging=False,
        capture_warnings=False,
    )
    monkeypatch.setattr(puw.kernel, "loaded_libraries", [])

    find_spec = checker.find_spec
    checker.is_installed.cache_clear()
    try:
        with monkeypatch.context() as discovery:
            discovery.setattr(checker, "find_spec", lambda name: None if name == "openmm.unit" else find_spec(name))
            with pytest.raises(ModuleNotFoundError, match=r"openmm\.unit"):
                puw.configure.load_library("openmm.unit")
    finally:
        checker.is_installed.cache_clear()

    assert puw.configure.get_libraries_loaded() == []
    [event] = manager.recent_events()
    assert event["code"] == "DEP-ERR-MISS-001"
    assert event["extra"]["library"] == "openmm"
    assert event["extra"]["caller"] == "pyunitwizard.configure.load_library"
    if profile == "user":
        output = capsys.readouterr().err
        assert "openmm" in output
    else:
        output = events_path.read_text(encoding="utf-8")
        [record] = [json.loads(line) for line in output.splitlines()]
        assert record["profile"] == "agent"
        assert record["normalized"]["code"] == "DEP-ERR-MISS-001"
        assert record["normalized"]["caller"] == "pyunitwizard.configure.load_library"
        assert record["extra"]["library"] == "openmm"
    assert "pip install openmm" in output
    assert "conda install -c conda-forge openmm" in output


def test_missing_backend_is_still_guarded_without_a_decorator_on_convert(monkeypatch):
    """`convert()` declares no backend dependency, and must still be guarded.

    The five `@dep_digest` decorators it used to carry cost about 6.2 us per
    call and duplicated a check that already happens earlier: any route needing
    a backend passes through `digest_form()` -> `load_library()`. This pins that
    ordering, since it is what makes the declaration unnecessary there.
    """
    from depdigest.core import checker

    puw.configure.reset()
    puw.configure.load_library(["pint"])
    puw.configure.set_default_form("pint")
    puw.configure.set_default_parser("pint")
    quantity = puw.quantity(1.0, "nanometer", form="pint")

    find_spec = checker.find_spec
    checker.is_installed.cache_clear()
    try:
        with monkeypatch.context() as discovery:
            discovery.setattr(checker, "find_spec", lambda name: None if name == "unyt" else find_spec(name))
            with pytest.raises(ModuleNotFoundError) as excinfo:
                puw.convert(quantity, to_form="unyt")
    finally:
        checker.is_installed.cache_clear()

    assert "unyt" in str(excinfo.value)


def test_convert_carries_no_per_call_dependency_wrappers():
    """The declaration belongs to `_depdigest.py`, not to the hot dispatcher."""
    from pyunitwizard.api import conversion

    layers = 0
    function = conversion.convert
    while hasattr(function, "__wrapped__"):
        layers += 1
        function = function.__wrapped__

    # Only the @signal instrumentation remains.
    assert layers == 1
