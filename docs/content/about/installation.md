# Installation

Published PyUnitWizard packages are available from the `uibcdf` Conda
channel. The [0.29.5 release](https://github.com/uibcdf/pyunitwizard/releases/tag/0.29.5)
supports Python 3.11–3.14 on Linux and macOS
Apple Silicon (arm64). Intel macOS is outside the supported matrix; see
[the suite support decision](https://github.com/uibcdf/molsyssuite/issues/59)
for reconsideration based on concrete user demand.

```{warning}
All clients that use PyUnitWizard require **0.29.8 or later**. This covers
MolI and MolSysSuite, including transitive dependencies and enabled optional
integrations. This release contains the
[angular and text-input fixes](../user/configuration.md).
The highest verified version on the public `uibcdf` Conda channel on
29 December 2026 was 0.29.5. A Git tag does not update that channel.

Check older measurements against their original values and units. With
the optional `quantities` backend, 2 nm could become 2 m before 0.29.7.
Through 0.29.7, a text magnitude paired with a native unit could change
the physical dimension. Upgrading cannot repair previously saved values.
```

## Install a source tag

Create a separate Conda environment with the required public dependencies.

```bash
conda create -n pyunitwizard-source -c uibcdf -c conda-forge python=3.14 \
  'smonitor>=0.16.0' 'depdigest>=0.11.0' 'argdigest>=0.14.0' 'numpy>=1.23.5' 'pint>=0.25' pip
conda activate pyunitwizard-source
```

The ArgDigest entry in `depdigest.get_info("pyunitwizard")` points to
`conda install -c uibcdf argdigest`.

With Forgejo access, install the verified [0.29.8 source tag](https://git.uibcdf.org/MolI/pyunitwizard/src/tag/0.29.8)
in that environment.

```bash
fj -H git.uibcdf.org repo clone --ssh=true MolI/pyunitwizard pyunitwizard-0.29.8
git -C pyunitwizard-0.29.8 checkout --detach 0.29.8
python -m pip install --no-deps ./pyunitwizard-0.29.8
```

The public mirror provides an installation route once it has received
the [0.29.8 tag](https://github.com/uibcdf/pyunitwizard/tree/0.29.8).

```bash
python -m pip install --no-deps 'git+https://github.com/uibcdf/pyunitwizard.git@0.29.8'
```

Verify the installation from outside any PyUnitWizard checkout, using
the interpreter that the client runs.

```bash
python -m pip check
python -c 'import pyunitwizard as puw; print(puw.__version__, puw.__file__); assert puw.__version__ == "0.29.8"'
```

## Install a Conda build

When a matching build is available for your platform, request the fixed
version explicitly in a fresh environment.

```bash
conda install -c uibcdf -c conda-forge 'pyunitwizard>=0.29.8'
```

## Install a development checkout

For development, activate the dependency environment above before installing an
editable checkout. This follows the current branch rather than the released tag:

```bash
git clone https://github.com/uibcdf/pyunitwizard.git
cd pyunitwizard
python -m pip install --no-deps -e .
```

Check `python -m pip check` and the imported module's location after installation.
Optional backends are not required for basic Pint use; consult the
[compatibility matrix](../developer/compatibility-matrix.md) for qualified
OpenFF, CF/HDF5 and attribution profiles. Installing from source does not
requalify the published Conda file.
