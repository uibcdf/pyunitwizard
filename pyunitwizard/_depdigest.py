# DepDigest configuration for PyUnitWizard

LIBRARIES = {
    "asdf": {"type": "soft", "pypi": "asdf", "conda": "asdf"},
    "asdf_astropy": {"type": "soft", "pypi": "asdf-astropy", "conda": "asdf-astropy"},
    "ucumvert": {"type": "soft", "pypi": "ucumvert", "conda": None},
    "zarr": {"type": "soft", "pypi": "zarr", "conda": "zarr"},
    "pyarrow": {"type": "soft", "pypi": "pyarrow", "conda": "pyarrow"},
    "cf_units": {"type": "soft", "pypi": "cf-units", "conda": "cf-units"},
    "h5py": {"type": "soft", "pypi": "h5py", "conda": "h5py"},
    "argdigest": {"type": "hard", "pypi": None, "conda": "argdigest", "channel": "uibcdf"},
    "ackredit": {"type": "soft", "pypi": None, "conda": None},
    "numpy": {"type": "hard", "pypi": "numpy"},
    "pint": {"type": "hard", "pypi": "Pint"},
    "unyt": {"type": "soft", "pypi": "unyt"},
    "openmm.unit": {"type": "soft", "pypi": "openmm", "conda": "openmm"},
    "astropy.units": {"type": "soft", "pypi": "astropy"},
    "physipy": {"type": "soft", "pypi": "physipy"},
    "quantities": {"type": "soft", "pypi": "quantities"},
    "openff.units": {"type": "soft", "pypi": None, "conda": "openff-units"},
}

# Mapping of form names to their required library
MAPPING = {
    "unyt": "unyt",
    "pint": "pint",
    "openmm.unit": "openmm.unit",
    "astropy.units": "astropy.units",
    "physipy": "physipy",
    "quantities": "quantities",
    "openff.units": "openff.units",
}

SHOW_ALL_CAPABILITIES = True
