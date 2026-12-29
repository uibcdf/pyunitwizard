# `pyunitwizard.forms` and `pyunitwizard.api` are imported inside the functions
# that need them, not here. Configuring is often the first thing a consumer
# does, and pulling the whole API package in to reach two functions cost about
# 65 ms before any unit work had been requested.
import os
from importlib.util import find_spec
from typing import Dict, List, Optional, Union

from pyunitwizard import kernel
from pyunitwizard._private.forms import digest_form
from pyunitwizard._private.lists_and_tuples import is_list_or_tuple
from pyunitwizard.constants import _constants

libraries = ["pint", "openmm.unit", "unyt", "astropy.units", "physipy", "quantities", "openff.units"]
parsers = ["pint", "openmm.unit", "unyt", "astropy.units", "physipy", "quantities", "openff.units"]
_aux_dict_modules = {
    "pint": "pint",
    "openmm.unit": "openmm",
    "unyt": "unyt",
    "astropy.units": "astropy",
    "physipy": "physipy",
    "quantities": "quantities",
    "openff.units": "openff.units",
}


def resolve_config_module(
    config: Optional[str] = None,
    root_package: Optional[str] = None,
    env_var: str = "PYUNITWIZARD_CONFIG",
) -> Optional[str]:
    """Resolve configuration module using ``runtime > env > file`` precedence.

    Parameters
    ----------
    config : str, optional
        Explicit runtime configuration module path.
    root_package : str, optional
        Root package name used to probe ``<root_package>._pyunitwizard``.
    env_var : str, default="PYUNITWIZARD_CONFIG"
        Environment variable name used for config-module discovery.

    Returns
    -------
    str or None
        Resolved module path, or ``None`` when no candidate is found.
    """
    if config:
        return config

    from_env = os.getenv(env_var)
    if from_env:
        return from_env

    if root_package:
        module_path = f"{root_package}._pyunitwizard"
        try:
            if find_spec(module_path) is not None:
                return module_path
        except ModuleNotFoundError:
            return None

    return None


def reset() -> None:
    """Reset runtime configuration state to defaults.

    Returns
    -------
    None
        This function mutates global runtime configuration in place.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.configure.reset()
    """
    kernel.loaded_libraries = []
    kernel.loaded_parsers = []
    kernel.default_form = None
    kernel.default_parser = None
    kernel.standards = {}
    kernel.standard_angle_powers = {}
    kernel.dimensional_fundamental_standards = {}
    kernel.dimensional_combinations_standards = {}
    kernel.adimensional_standards = {}
    kernel.tentative_base_standards = {}
    kernel.dimensional_fundamental_standards_matrix = None
    kernel.dimensional_fundamental_standards_units = None
    kernel.tentative_base_standards_matrix = None
    kernel.tentative_base_standards_units = None
    kernel.standard_units_by_dimensionality_cache = {}
    kernel.conversion_factor_cache = {}
    kernel.canonical_standards = []
    kernel.policy_provenance = None
    from pyunitwizard.api.introspection import _DIMENSIONALITY_CACHE, _TYPE_TO_FORM_CACHE

    _DIMENSIONALITY_CACHE.clear()
    _TYPE_TO_FORM_CACHE.clear()


def get_libraries_loaded() -> List[str]:
    """Return currently loaded backend libraries.

    Returns
    -------
    list of str
        Loaded library identifiers.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.configure.get_libraries_loaded()
    """
    return kernel.loaded_libraries


def get_libraries_supported() -> List[str]:
    """Return backend libraries supported by this installation.

    Returns
    -------
    list of str
        Supported library identifiers.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.configure.get_libraries_supported()
    """
    return libraries


def get_parsers_loaded() -> List[str]:
    """Return currently loaded parsers.

    Returns
    -------
    list of str
        Loaded parser identifiers.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.configure.get_parsers_loaded()
    """
    return kernel.loaded_parsers


def get_parsers_supported() -> List[str]:
    """Return parser backends supported by this installation.

    Returns
    -------
    list of str
        Supported parser identifiers.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.configure.get_parsers_supported()
    """
    return parsers


def load_library(library_names: Union[str, List[str], tuple[str, ...]]) -> None:
    """Load one or more backend libraries into runtime configuration.

    Parameters
    ----------
    library_names : str or list/tuple of str
        Library names to load in order. The supplied sequence is not modified.

    Returns
    -------
    None
        Loaded libraries are registered in global runtime state.

    Raises
    ------
    TypeError
        If `library_names` is not a string or a list/tuple of strings.
    ModuleNotFoundError
        If a requested backend is unavailable.
    """
    if not is_list_or_tuple(library_names):
        if isinstance(library_names, str):
            library_names = [library_names]
        else:
            raise TypeError("Expected string or list of strings for library_names")

    from argdigest.pipelines.coercers import to_list

    library_names = [digest_form(name) for name in to_list(library_names)]

    from pyunitwizard import forms

    for library in library_names:
        if library == "openff.units":
            from pyunitwizard.forms.api_openff_units import require_openff

            require_openff()
        if library not in kernel.loaded_libraries:
            from depdigest import check_dependency, is_installed

            from pyunitwizard._depdigest import LIBRARIES

            if library in LIBRARIES:
                check_dependency(
                    library,
                    pypi_name=LIBRARIES[library]["pypi"],
                    caller="pyunitwizard.configure.load_library",
                    exception_class=ModuleNotFoundError,
                )
            elif not is_installed(library):
                # Preserve legacy errors for non-backend forms such as "record".
                raise ModuleNotFoundError(
                    f"The library '{library}' is required as a backend for PyUnitWizard but it is not installed. "
                    f"Please install it using your package manager (pip or conda)."
                )
            forms.load_library(library)

    if kernel.default_form is None:
        kernel.default_form = library_names[0]

    if kernel.default_parser is None:
        for library_name in library_names:
            if library_name in kernel.loaded_parsers:
                kernel.default_parser = library_name
                break


def get_default_form() -> str:
    """Return the configured default form for quantities and units.

    Returns
    -------
    str
        Default runtime form.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.configure.get_default_form()
    """
    return kernel.default_form


def set_default_form(form: str) -> None:
    """Set the default form for quantities and units.

    Parameters
    ----------
    form : str
        New default form identifier.

    Returns
    -------
    None
        Runtime default form is updated in place.
    """
    # Recording a preference must not import a backend; the first operation
    # that actually needs it loads it through `digest_form()` anyway.
    kernel.default_form = digest_form(form, load=False)


def get_default_parser() -> str:
    """Return the configured default parser.

    Returns
    -------
    str
        Default parser identifier.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.configure.get_default_parser()
    """
    return kernel.default_parser


def set_default_parser(parser: str) -> None:
    """Set the default parser for string quantities.

    Parameters
    ----------
    parser : str
        New default parser identifier.

    Returns
    -------
    None
        Runtime default parser is updated in place.
    """
    kernel.default_parser = digest_form(parser, load=False)


def get_standard_units() -> Dict[str, Dict[str, int]]:
    """Return configured standard units mapped to dimensionality definitions.

    Returns
    -------
    dict
        Dictionary keyed by standard unit string with dimensionality mappings.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.configure.get_standard_units()
    """
    return kernel.standards


def set_standard_units(
    standard_units: Union[str, List[str], tuple[str, ...]], provenance: Optional[str] = None
) -> None:
    """Configure project standard units used by standardization helpers.

    Parameters
    ----------
    standard_units : str or list/tuple of str
        Standard unit names used as normalization references. The first
        declaration wins for equal dimensions and angular powers. Derived units prefer a
        first-power standard for each axis, such as length over area.
    provenance : str, optional
        Who is setting this policy, recorded so that :func:`report` can answer
        "why are my results in these units?". Libraries should pass their own
        name; a user setting units interactively can leave it unset.

    Returns
    -------
    None
        Runtime standard-unit maps are rebuilt in place.

    Raises
    ------
    ValueError
        If `standard_units` is neither a string nor list/tuple.
    """

    if type(standard_units) not in (str, list, tuple):
        raise ValueError

    from argdigest.pipelines.coercers import to_list

    standard_units = to_list(standard_units)

    import numpy as np

    from pyunitwizard.api import convert
    from pyunitwizard.api.introspection import _dimensions_and_angle

    # Prepare every unit and derived table before publishing the new policy.
    standards = {}
    resolved = {}
    angle_powers = {}
    for name in standard_units:
        unit = convert(name, to_type="unit")
        dim, angle = _dimensions_and_angle(unit)
        resolved[name] = unit
        standards[name] = dim.copy()
        if angle:
            angle_powers[name] = angle

    fundamental = {}
    representatives = {}
    combinations = {}
    adimensional = {}
    basis_candidates = {}
    basis_combinations = {}
    canonical = []
    seen = set()

    for name, dim in standards.items():
        key = tuple(dim[axis] for axis in kernel.order_fundamental_units)
        vector = np.array(key, dtype=float)
        axes = [i for i, exponent in enumerate(key) if abs(exponent) > kernel.DIMENSION_TOLERANCE]
        if not axes:
            adimensional[name] = vector
        elif len(axes) == 1:
            fundamental[name] = vector
        else:
            combinations[name] = vector

        # Keep the public SI tables unchanged. An angular policy needs an
        # extra equation so the solver cannot silently add or drop radians.
        if angle_powers:
            angle = angle_powers.get(name, 0)
            if angle:
                axes.append(len(key))
            key += (angle,)
            vector = np.array(key, dtype=float)
        if len(axes) == 1:
            basis_candidates[name] = vector
            # Retain every direct match, but derive with one row per axis.
            # Prefer length over area or volume, then keep declaration order.
            axis = axes[0]
            previous = representatives.get(axis)
            if previous is None or (key[axis] == 1 and basis_candidates[previous][axis] != 1):
                representatives[axis] = name
        elif axes:
            basis_combinations[name] = vector

        if key not in seen:
            seen.add(key)
            canonical.append((name, dim))

    independent = {name: basis_candidates[name] for name in representatives.values()}
    basis = _extend_standard_basis(independent, basis_combinations)

    def prepare_matrix(entries):
        if not entries:
            return None, None
        return np.array(list(entries.values())), [resolved[name] for name in entries]

    fundamental_matrix, fundamental_units = prepare_matrix(independent)
    basis_matrix, basis_units = prepare_matrix(basis)

    kernel.standards = standards
    kernel.standard_angle_powers = angle_powers
    kernel.dimensional_fundamental_standards = fundamental
    kernel.dimensional_combinations_standards = combinations
    kernel.adimensional_standards = adimensional
    kernel.tentative_base_standards = basis
    kernel.dimensional_fundamental_standards_matrix = fundamental_matrix
    kernel.dimensional_fundamental_standards_units = fundamental_units
    kernel.tentative_base_standards_matrix = basis_matrix
    kernel.tentative_base_standards_units = basis_units
    kernel.standard_units_by_dimensionality_cache = {}
    kernel.canonical_standards = canonical
    kernel.policy_provenance = provenance


def _extend_standard_basis(fundamental, combinations):
    """Retain enough independent combinations to span every available dimension."""
    import numpy as np

    basis = fundamental.copy()
    if not combinations:
        return basis

    # A single candidate for a missing dimension can introduce another
    # unsatisfied dimension. Keep adding independent rows until the span is
    # complete. Prefer simpler units, then declaration order for ties.
    rank = len(basis)  # One representative per distinct axis.
    for name in sorted(combinations, key=lambda key: np.count_nonzero(combinations[key])):
        if rank == len(combinations[name]):
            break
        vector = combinations[name]
        if np.linalg.matrix_rank([*basis.values(), vector]) > rank:
            basis[name] = vector
            rank += 1
    return basis


def add_standard_units(
    standard_units: Union[str, List[str], tuple[str, ...]], provenance: Optional[str] = None
) -> None:
    """Add or replace standard units without discarding the full existing set.

    Each incoming unit is matched against the current standards by
    dimensionality and angular power. Any existing standard that shares both
    with an incoming unit is replaced; all other existing standards are
    preserved.  Calling this function is equivalent to calling
    ``set_standard_units`` with a merged list, but avoids the need to
    enumerate the whole set when only one or a few standards need changing.

    Parameters
    ----------
    standard_units : str or list/tuple of str
        Standard unit name(s) to add or, if a unit with the same
        dimensionality is already registered, to replace.

    Returns
    -------
    None
        Runtime standard-unit maps are rebuilt in place.

    Raises
    ------
    ValueError
        If `standard_units` is neither a string nor a list/tuple.
    """
    if type(standard_units) not in (str, list, tuple):
        raise ValueError

    from argdigest.pipelines.coercers import to_list

    standard_units = to_list(standard_units)

    import numpy as np

    from pyunitwizard.api import convert
    from pyunitwizard.api.introspection import _dimensions_and_angle

    def vector(dim, angle):
        return np.array([*(dim[axis] for axis in kernel.order_fundamental_units), angle], dtype=float)

    new_dim_arrays = [vector(*_dimensions_and_angle(convert(name, to_type="unit"))) for name in standard_units]

    # Keep existing standards whose dimensionality is not covered by any new unit
    surviving = []
    for existing_unit, existing_dim in kernel.standards.items():
        existing_array = vector(existing_dim, kernel.standard_angle_powers.get(existing_unit, 0))
        superseded = any(
            np.allclose(existing_array, new_array, rtol=0, atol=kernel.DIMENSION_TOLERANCE)
            for new_array in new_dim_arrays
        )
        if not superseded:
            surviving.append(existing_unit)

    set_standard_units(surviving + list(standard_units), provenance=provenance)


def add_constant(constant_name, value, unit) -> None:
    """Register a runtime constant.

    Parameters
    ----------
    constant_name : str
        Constant identifier.
    value : float or int
        Numeric constant value.
    unit : str
        Unit associated with the constant value.

    Returns
    -------
    None
        Constant mapping is updated in global constants registry.
    """

    _constants[constant_name] = [value, unit]
    pass


def has_active_policy() -> bool:
    """Return whether a unit policy is already active in this session.

    A library that configures PyUnitWizard on import should consult this first
    and stay out of the way when the answer is ``True``: another library, or
    the user, already decided. Without that check the last import wins, and
    with lazy imports "last" can mean a notebook cell run half an hour later.

    Returns
    -------
    bool
        ``True`` when standard units are configured.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> if not puw.configure.has_active_policy():
    ...     puw.configure.set_standard_units(["nm", "ps"], provenance="mylib")
    """

    return bool(kernel.standards)


def report() -> Dict[str, object]:
    """Return the active unit policy and where it came from.

    Answers "which units am I getting, and who decided that?" without reading
    any library's import-time code.

    Returns
    -------
    dict
        Mapping with the active form, parser, standard units, provenance,
        loaded backends and parsers, and registered fast-track names.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.configure.report()["provenance"]
    """

    from pyunitwizard.api.specialized import fast_track

    return {
        "default_form": kernel.default_form,
        "default_parser": kernel.default_parser,
        "standard_units": list(kernel.standards),
        "provenance": kernel.policy_provenance,
        "loaded_libraries": list(kernel.loaded_libraries),
        "loaded_parsers": list(kernel.loaded_parsers),
        "fast_tracks": sorted(name[len("to_") :] for name in vars(fast_track) if name.startswith("to_")),
    }


def set_pint_registry_cache(cache: Union[bool, str, None]) -> None:
    """Let pint cache its parsed unit definitions on disk.

    Parsing pint's definitions costs about 180 ms in every process that uses
    units; from a warm cache it costs about 17 ms. It is off by default because
    writing to a user's filesystem is not something importing a units library
    should do uninvited.

    Call this **before** anything loads the pint backend. Naming a form does not
    load it, so the usual place is a package's configuration module, above the
    call that sets the standard units.

    Parameters
    ----------
    cache : bool or str or None
        ``True`` for pint's own per-user cache location, a path to choose one,
        ``False`` to disable, and ``None`` to defer to the
        ``PYUNITWIZARD_PINT_CACHE`` environment variable.

    Returns
    -------
    None
        The setting is recorded for when the backend is built.

    Warns
    -----
    RuntimeWarning
        If the pint backend has already been loaded, in which case the registry
        exists and this call cannot affect it.

    Examples
    --------
    >>> import pyunitwizard as puw
    >>> puw.configure.set_pint_registry_cache(True)
    >>> puw.configure.set_default_form('pint')
    """

    import sys
    import warnings

    from pyunitwizard._private import backend_settings

    # Only when the call would actually change something. A second library in a
    # suite declaring the same setting is not making a mistake; it is just
    # being second.
    if "pyunitwizard.forms.api_pint" in sys.modules and backend_settings.pint_registry_cache != cache:
        warnings.warn(
            "The pint backend is already loaded, so its registry has been built "
            "and set_pint_registry_cache() has no effect on it. Call it before "
            "the first operation that needs pint.",
            RuntimeWarning,
            stacklevel=2,
        )

    backend_settings.pint_registry_cache = cache


def get_pint_registry_cache() -> Optional[str]:
    """Return the folder pint will cache its parsed definitions in.

    Returns
    -------
    str or None
        The resolved folder, pint's ``":auto:"`` sentinel, or ``None`` when
        caching is disabled.
    """

    from pyunitwizard._private.backend_settings import resolve_pint_cache_folder

    return resolve_pint_cache_folder()
