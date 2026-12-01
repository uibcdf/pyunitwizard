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
        Standard unit names used as normalization references.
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

    from pyunitwizard.api import convert, get_dimensionality

    kernel.standards = {}
    kernel.dimensional_fundamental_standards = {}
    kernel.dimensional_combinations_standards = {}
    kernel.adimensional_standards = {}
    kernel.standard_units_by_dimensionality_cache = {}
    kernel.canonical_standards = []
    kernel.policy_provenance = provenance

    n_dimensions = len(kernel.order_fundamental_units)

    # First standard declared for each dimensionality. `standardize()` walks
    # this on its canonical fast path, so it is derived here, once per
    # configuration, rather than rebuilt on every call.
    seen_dimensionalities = set()

    for standard_unit in standard_units:
        dim = get_dimensionality(convert(standard_unit, to_type="unit"))
        dim_array = np.array([dim[ii] for ii in kernel.order_fundamental_units], dtype=float)
        n_dims_array = n_dimensions - np.isclose(dim_array, 0.0).sum()

        if n_dims_array == 1:
            kernel.dimensional_fundamental_standards[standard_unit] = dim_array

        elif n_dims_array == 0:
            kernel.adimensional_standards[standard_unit] = dim_array

        else:
            kernel.dimensional_combinations_standards[standard_unit] = dim_array

        kernel.standards[standard_unit] = dim

        dimensionality_key = tuple(dim.get(dimension, 0) for dimension in kernel.order_fundamental_units)
        if dimensionality_key not in seen_dimensionalities:
            seen_dimensionalities.add(dimensionality_key)
            kernel.canonical_standards.append((standard_unit, dim))

    # Tentative base standards

    kernel.tentative_base_standards = kernel.dimensional_fundamental_standards.copy()

    already = np.zeros(shape=n_dimensions)
    for unit, array in kernel.tentative_base_standards.items():
        already += array

    for ii in range(n_dimensions):
        if np.isclose(already[ii], 0):
            candidate = None
            candidate_array = None
            candidate_n_dims = np.inf
            candidate_n_ii = np.inf
            for standard_unit, array in kernel.dimensional_combinations_standards.items():
                if array[ii] > 0:
                    if array[ii] < candidate_n_ii:
                        candidate = standard_unit
                        candidate_array = array
                        candidate_n_dis = n_dimensions - np.isclose(array, 0.0).sum()  # noqa: F841
                        candidate_n_ii = array[ii]
                    elif np.isclose(array[ii], candidate_n_ii):
                        if (n_dimensions - np.isclose(array, 0.0).sum()) < candidate_n_dims:
                            candidate = standard_unit
                            candidate_array = array
                            candidate_n_dis = n_dimensions - np.isclose(array, 0.0).sum()  # noqa: F841
                            candidate_n_ii = array[ii]

            if candidate is not None:
                kernel.tentative_base_standards[candidate] = candidate_array
                for jj in range(ii, n_dimensions):
                    if candidate_array[jj] > 0:
                        already[jj] = 1

    if len(kernel.dimensional_fundamental_standards) > 0:
        kernel.dimensional_fundamental_standards_units = [
            convert(u, to_type="unit") for u in kernel.dimensional_fundamental_standards.keys()
        ]
        kernel.dimensional_fundamental_standards_matrix = np.array(
            list(kernel.dimensional_fundamental_standards.values())
        )
    else:
        kernel.dimensional_fundamental_standards_units = None
        kernel.dimensional_fundamental_standards_matrix = None

    if len(kernel.tentative_base_standards) > 0:
        kernel.tentative_base_standards_units = [
            convert(u, to_type="unit") for u in kernel.tentative_base_standards.keys()
        ]
        kernel.tentative_base_standards_matrix = np.array(list(kernel.tentative_base_standards.values()))
    else:
        kernel.tentative_base_standards_units = None
        kernel.tentative_base_standards_matrix = None


def add_standard_units(
    standard_units: Union[str, List[str], tuple[str, ...]], provenance: Optional[str] = None
) -> None:
    """Add or replace standard units without discarding the full existing set.

    Each incoming unit is matched against the current standards by
    dimensionality.  Any existing standard that shares its dimensionality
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

    from pyunitwizard.api import convert, get_dimensionality

    # Compute dimensionality arrays for each incoming unit
    new_dim_arrays = []
    for unit in standard_units:
        dim = get_dimensionality(convert(unit, to_type="unit"))
        dim_array = np.array([dim[ii] for ii in kernel.order_fundamental_units], dtype=float)
        new_dim_arrays.append(dim_array)

    # Keep existing standards whose dimensionality is not covered by any new unit
    surviving = []
    for existing_unit, existing_dim in kernel.standards.items():
        existing_array = np.array([existing_dim[ii] for ii in kernel.order_fundamental_units], dtype=float)
        superseded = any(np.allclose(existing_array, new_array) for new_array in new_dim_arrays)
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
