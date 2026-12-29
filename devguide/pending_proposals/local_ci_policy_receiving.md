---
summary: Record local PyUnitWizard validation during the Forgejo CI transition.
issue: https://git.uibcdf.org/MolI/pyunitwizard/issues/5
status: partial
opened: 2026-11-24
closed:
verification: measured
area: [ci, policy]
guard:
normative:
blocked_by: []
supersedes: []
---

# PyUnitWizard validation during the Forgejo CI transition

## Local checkpoint on 2026-11-24

The maintainer authorized Linux validation in the development workspace while
hosted execution is unavailable. The policy caller pins `policy-v1.6.0` in
[`c838c60`](https://git.uibcdf.org/MolI/pyunitwizard/commit/c838c608b118e0874c973ec54b544d024572c647).
The route preflight exposed a stale workflow digest. The reviewed workflow still
provides repository conformance and Ruff on Python 3.14. The digest correction in
[`99d25f3`](https://git.uibcdf.org/MolI/pyunitwizard/commit/99d25f33ef242664dfcd4b6547983c660efd06f3)
passed the preflight for all 23 routes with the declared MolSysSuite tool revision
`20628bd5dba6d759669b0d444fe657eb1edad33f`. The frozen policy checker at
`698fbdfd4b0a53b6b7cc49815e1102cd9c117749` and Ruff 0.16.5 also passed locally.

`python -m pytest tests/` ran against the checkout on Linux x86_64 with CPython
3.14.10, pytest 9.2.0 and Pytest Receptor 1.2.2. JUnit, coverage XML and the
resource outcome were retained for each successful pass.

| Source | Local profile | Passed | Skipped cases | Collection skips | Line coverage |
| --- | --- | ---: | ---: | ---: | ---: |
| `f6200a3d0a59e0cf15ab0b10cb1df460136a567b` | Development environment with staged backends and build wheels | 1,199 | 5 | 7 | 83.16% |
| `99d25f33ef242664dfcd4b6547983c660efd06f3` | Storage and dialect providers with Pint 0.26.2 | 1,390 | 2 | 1 | 91.73% |
| `99d25f33ef242664dfcd4b6547983c660efd06f3` | OpenFF 0.4.0 with Pint 0.25.3 | 1,220 | 4 | 6 | 84.73% |

All three passes returned exit code 0 with zero failures and collection errors.
The expanded profile added CF Units 3.3.1, HDF5 via h5py 3.16.0, Zarr 3.1.6,
PyArrow 25.0.0, ASDF 6.0.0 with asdf-astropy 0.11.0, and ucumvert 0.3.2.
The optional OpenFF cases and the storage and dialect cases were exercised in
their respective profiles. All three passed with one intentional strict JSON
NaN skip, covered by `test_json_refuses_non_finite_values`. Provider staging
and the offline build wheelhouse used temporary paths. The base was the shared
`MolI_dev@3.14` checkout environment with NumPy 2.5.5, unyt 3.2.0 and OpenMM 8.6.1.
Astropy 8.0.3, Physipy 0.2.8 and Quantities 0.17.0 were staged for the runs.

The first attempt lacked the three staged backends and an offline build
prerequisite. Subsequent diagnostics reproduced a Zarr timeout in the agent's
sandbox with a minimal cross-thread `asyncio` wakeup. The wakeup and Zarr probe
passed outside that sandbox. A 3 GiB virtual address limit then caused a thread
creation failure and incomplete report generation in the expanded run. The
completed run used a 6 GiB address limit and peaked at approximately 543 MiB
sampled group RSS. Runs were single-CPU, low priority and monitored with a
2 GiB group RSS stop threshold, a 13 GiB available-memory floor, and a five-minute
wall deadline for each full run. The run receipts confirmed process cleanup.

## Interim operating route

MolI adopted [manual Linux validation and Conda publication](https://git.uibcdf.org/MolI/MolI/src/commit/fbf3c8c18bf43eb369917044a6e3a2be0cc34c14/devguide/policies/interim_linux_validation_and_conda.md)
on 2026-11-25. The [Forgejo runner pilot](https://git.uibcdf.org/MolI/MolI-git/issues/9)
is paused. The interim component scope is the applicable Linux x86_64/Python
3.14 check suite, executed during an operator-approved
[Ixtlilton turn](https://git.uibcdf.org/MolI/MolI-Infraestructura/issues/1)
under whole-process resource limits. The existing hosted and other platform
checks remain requirements for their respective qualification scopes.

## Manual validation on 2026-11-28 CST

The approved Ixtlilton turn tested
[`0be3c75`](https://git.uibcdf.org/MolI/pyunitwizard/commit/0be3c75ab2721847b0dce1b3ac13e0b2313b047e)
in an isolated checkout on Linux x86_64 with CPython 3.14.10. It used
`MolI_dev@3.14`, temporary provider overlays, pytest 9.2.0 and Pytest
Receptor 1.2.2. Each full source run used `python -B -m pytest --receptor=llm
tests/`, with the profile's JUnit and coverage output paths. All three
source runs exited zero.

| Source profile | Passed | Case skips | Collection skips | Line coverage |
| --- | ---: | ---: | ---: | ---: |
| Baseline with Pint 0.26.2 | 1,214 | 5 | 7 | 83.22% |
| Storage and dialects with Pint 0.26.2 | 1,405 | 2 | 1 | 91.78% |
| OpenFF 0.4.0 with Pint 0.25.3 | 1,235 | 4 | 6 | 84.79% |

The storage and OpenFF lanes executed their respective provider-dependent
cases. The intentional strict JSON/NaN skip is covered by
`test_json_refuses_non_finite_values`. The pinned dependency preflight passed
all 23 routes. The frozen `policy-v1.6.0` checker, Ruff, report indexes and a
strict Sphinx HTML build passed.

The exact development wheel `pyunitwizard-0.29.5+22.g0be3c75-py3-none-any.whl`
has SHA-256
`6d5cab0cf3b40650b673cd5a31c54e67ee6dd9b2a30f397471171dec3f1bedd3`. The
first receiving probe ran from the parent of the sibling checkouts and failed
while resolving SMonitor. The repeat ran from a clean directory and used the
same wheel in a fresh virtual environment inheriting the development
dependencies. It verified the installed import, matching version,
`py.typed` and vocabulary resources. `pip check` passed, and the installed
selection passed 179 tests with the intentional strict JSON skip.

The site units ran serially with affinity to one CPU and the agreed
`systemd` limits. The highest memory peak was 574.2 MiB with zero unit swap
and 14 tasks. The work area reached 557 MiB before cleanup. All three units
were collected and the turn was released at 22:47:25 CST, ahead of the
23:15:40 stop time. The [validation receipt](../evidence/manual_validation_0be3c75_20261128.json)
contains the exact commands, provider versions, selected skips, resource
observations and JUnit/coverage hashes.

## Manual validation on 2026-12-28 CST

On Ixtlilton, the [unit fixes](https://git.uibcdf.org/MolI/pyunitwizard/commit/0b098d7e733650dc582c2127c9fc684117823317)
ran on Linux x86_64 with Python 3.14.10, NumPy 2.5.5 and Pytest Receptor 1.2.2.
Both full source runs used `python -B -m pytest --receptor=llm --cov=pyunitwizard tests/`
with JUnit and coverage XML. The [receipt](../evidence/manual_validation_0b098d7_20261228.json)
records provider versions, installed selections, checksums and unit resources.

| Profile | Passed | Case skips | Collection skips | Lines | Branches |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development source with OpenFF 0.4.0 and Pint 0.25.3 | 1,297 | 4 | 6 | 84.84% | 77.38% |
| Same source with storage and dialect providers added | 1,488 | 1 | 0 | 93.36% | 87.27% |
| Installed wheel with the expanded development profile | 912 | 1 | 0 | — | — |
| Isolated wheel with Pint 0.26.2, registry and length tests | 79 | 0 | 0 | — | — |

All four runs exited zero. The expanded run exercised the six optional
modules skipped at collection and the three cases that needed Zarr or Arrow.
Only the strict JSON round trip with NaN was skipped. The explicit refusal
test passed. The legacy `pyunitwizard.main` import emitted its expected warning.
Strict Sphinx HTML passed after staging the missing documentation extensions.
Ruff 0.16.5, the report indexes, all 23 dependency routes and the pinned
`policy-v1.6.0` workflow check passed locally. Guide distribution remains
with [MolSysSuite #160](https://git.uibcdf.org/MolI/MolSysSuite/issues/160).

Both installed runs loaded `pyunitwizard-0.29.6+8.g0b098d7-py3-none-any.whl`
from a private installation. The isolated environment used published sibling
packages and passed `pip check`. The shared development profile still lacks
three OpenFF Toolkit dependencies, tracked in [MolI #103](https://git.uibcdf.org/MolI/MolI/issues/103).
The checkout and wheel identities are independent of the older editable
metadata tracked in [MolI #56](https://git.uibcdf.org/MolI/MolI/issues/56).
The largest unit used 443.6 MiB with zero swap. The operator turn ended at
19:44 CST. The separate hosted, platform and Conda gates below remain open.

### Conversion timings

Use the same [driver](../../benchmarks/conversion_baseline.py) at `0b098d7`
with `run_baseline(iterations=500, repeats=5)` for both trees. After an initial
launcher failed the import-path check, four fresh processes verified their
imports and ran on one CPU in base, candidate, candidate, base order. The
table reports the mean of each pair of medians in microseconds per call
with telemetry enabled. Policy setup used 50 calls per sample. The receipt
retains both telemetry modes and all 14 cases.

| Operation | Base `e26492d` | Candidate `0b098d7` | Change in time |
| --- | ---: | ---: | ---: |
| Set four standard units | 582.412 | 437.229 | −24.9% |
| Convert 256 int64 values from pm to nm | 63.537 | 55.673 | −12.4% |
| Convert the same float64 values | 44.764 | 45.603 | +1.9% |
| Read quantity dimensionality | 9.421 | 8.685 | −7.8% |
| Validate a canonical length | 21.065 | 20.437 | −3.0% |
| Standardize a canonical quantity | 8.467 | 8.674 | +2.4% |

These short observations cover warm calls on a shared host. Small changes
need more repetitions to distinguish them from timing variation. Numerical
correctness at the 250 pm boundary is checked separately by the
[integer array tests](../../tests/pint/test_length_rounding.py).

### Compound-unit follow-up

[Source `6e15ba0`](https://git.uibcdf.org/MolI/pyunitwizard/commit/6e15ba0dbf727c35a4bbfd0db7cef3b53237aa13)
includes the [power](../solved_bugs/compound_power_basis.md) and
[backend selection](../solved_bugs/compound_standard_form.md) corrections.
On Linux with Python 3.14.10 and Pint 0.25.3, 216 focused tests passed.
Of 141 additional checks, 140 passed and the installed-consumer test stopped
while fetching build requirements. It passed on an offline retry with the
build wheels available locally and again in the full suite. Strict HTML and
both new examples passed, as did Ruff, the report indexes, all 23 dependency
routes and the pinned policy check.

The [validation receipt](../evidence/manual_validation_6e15ba0_20261228.json)
records the expanded development profile with OpenFF and storage providers.
Only devguide edits were in progress during the source run. A clean local
clone at `6e15ba0` supplied the private wheel and the tests run against it.

| Linux profile | Passed | Skipped | Pytest time | Peak memory |
| --- | ---: | ---: | ---: | ---: |
| Full source suite | 1,498 | 1 | 98.96 s | 435.8 MiB |
| Installed wheel, selected modules | 922 | 1 | 47.84 s | 303.9 MiB |

Both runs exited zero and exercised both regression guards. Each skipped
only the strict JSON round trip for NaN and passed the explicit rejection
test. The legacy import emitted one expected deprecation warning per run.
Source coverage reached 93.44% of lines and 87.45% of branches. The turn
ended at 20:28 CST with zero swap. [#5](https://git.uibcdf.org/MolI/pyunitwizard/issues/5)
tracks the outstanding hosted, platform and package checks.

A provider-side probe replayed the six unit requests from the
[MolSysMT writer](https://git.uibcdf.org/MolI/molsysmt/src/commit/950998d1e4703c7ba29ae48ba357726a6b30ad0e/molsysmt/native/h5msm_file_handler.py#L235-L277)
under its declared policy. All six in-memory HDF5 attribute strings were
unchanged, including `e` and `kJ/mol`. The consumer owns end-to-end receiving.

Both source trees used the `6e15ba0` [driver](../../benchmarks/conversion_baseline.py)
with 500 iterations and five repeats. The order was base, candidate,
candidate, base in fresh processes on one CPU. Both trees returned
`kilocalorie` for the energy label, 1 kcal for 4184 J and nm/ps for speed.
Times below are means of the two warm medians in microseconds per call.

| Operation | Telemetry | `7f46e4c` | `6e15ba0` | Change |
| --- | --- | ---: | ---: | ---: |
| Get the energy standard as text | On | 64.563 | 13.447 | −79.2% |
| Standardize energy | On | 146.825 | 87.610 | −40.3% |
| Standardize derived speed | On | 84.076 | 82.727 | −1.6% |
| Get the energy standard as text | Off | 52.990 | 8.199 | −84.5% |
| Standardize energy | Off | 122.309 | 62.306 | −49.1% |
| Standardize derived speed | Off | 58.763 | 60.904 | +3.6% |

The direct energy match avoided a repeated scan in both modes. The speed
measurements moved in opposite directions. These short runs do not establish
a speed improvement for derived units.

### Derived standards and adapter validation

On 28 December 2026, [source `8d8d5e9`](https://git.uibcdf.org/MolI/pyunitwizard/commit/8d8d5e9fb11cb93ffe1ed536bcf781777c972047)
passed the following checks on Linux x86_64 with Python 3.14.10. The
[receipt](../evidence/manual_validation_8d8d5e9_20261228.json) records the
wheel digest, installed selections, dependencies, run hashes and measurements.

| Profile | Passed | Skipped | Pytest time | Peak memory |
| --- | ---: | ---: | ---: | ---: |
| Full suite, Pint 0.25.3, OpenFF and storage | 1,548 | 1 | 106.99 s | 438.2 MiB |
| Same providers, 44 installed modules | 1,003 | 1 | 52.70 s | 303.7 MiB |
| Isolated Pint 0.26.2, eight installed modules | 216 | 2 | 13.05 s | 189.2 MiB |

All three runs exited zero. Source coverage was 93.57% of lines and 87.60%
of branches. The first two runs skipped the strict JSON round trip with NaN
and passed the explicit rejection test. Each emitted the expected legacy
import warning. The isolated run passed `pip check` and skipped only the two
OpenFF cases that ran in the other profiles.

The first private wheel at `c05ead9` passed with Pint 0.25.3. Two isolated
tests exposed a scalar parsing difference in Pint 0.26.2. It interpreted
`10 (liter) ** p` as a power of the entire measurement. Explicit multiplication
now keeps the magnitude outside the power. Both installed runs used the rebuilt
wheel `pyunitwizard-0.29.6+22.g8d8d5e9-py3-none-any.whl`. Strict Sphinx HTML,
the rendered configuration page and six examples passed. The site turn ran
from 23:12 to 23:23 CST. No packages were published.

The installed round-trip probe used each of the seven backends as the
default with a Pint parser. For each of four policies it standardized a
scalar and an array of 10,001 elements twice, then converted back to the
original unit in Pint. All 112 comparisons passed. The probe logged a Pint
warning about the electric potential definition. All six MolSysMT HDF5
attribute labels from the earlier provider probe were unchanged. Consumer
adoption and the remaining platform and package checks stay separate.

The new regression guards cover [redundant standards](../solved_bugs/redundant_length_standards.md),
[fractional powers](../solved_bugs/fractional_standard_powers.md),
[Physipy units](../solved_bugs/physipy_unit_scales.md),
[backend round trips](../solved_bugs/fractional_backend_roundtrip.md),
[measurements of one](../solved_bugs/quantities_measurement_one.md) and
[unit scales in quantities](../solved_bugs/quantities_unit_scale.md).

#### Timing comparison with `0b63c42`

Each column below is the median of four fresh process medians on one CPU.
The [driver](../../benchmarks/conversion_baseline.py) used five repeats
with telemetry enabled. The elapsed-time runs used 500 calls per sample,
50 for policy setup and 300 for the two additional lookups. The separate
thread CPU measurements used 1,500 calls, reduced to 150 for setup and
uncached lookups. Each set alternated which revision ran first.

| Operation | Elapsed µs before | Elapsed µs after | CPU µs before | CPU µs after |
| --- | ---: | ---: | ---: | ---: |
| Set four standards | 460.818 | 217.126 | 441.959 | 215.148 |
| Look up kg·m without a cached choice | 500.082 | 296.249 | 494.288 | 286.462 |
| Repeat the cached kg·m lookup | 5.137 | 5.473 | 5.133 | 5.304 |
| Standardize derived speed | 89.503 | 89.155 | 88.990 | 89.381 |
| Convert nm to angstrom | 37.531 | 43.086 | 37.471 | 37.723 |
| Validate a canonical length | 19.271 | 21.348 | 20.713 | 20.495 |

The extra lookup used `get_standard_units(dimensionality={"[M]": 1, "[L]": 1}, form="pint")`
with standards `["m", "kg/m**3"]`. Only the dimensionality-to-standard
cache was cleared before each uncached call. The new basis needs one
solve. Both clocks show lower setup and uncached costs. The cached
lookup took 0.17 µs more CPU per call. The larger elapsed-time increases
for conversion and validation did not recur in the CPU measurements.

## Proposed local Conda rehearsal

Proposed identity for maintainer review: PyUnitWizard `0.29.6`, source
`0be3c75ab2721847b0dce1b3ac13e0b2313b047e`, `linux-64`, build `py314_0`.
Prepare the trial recipe beside the existing `build.sh` in an isolated
checkout. Adapt the recipe's build and Python requirements as follows.

| Item | Proposed rehearsal setting |
| --- | --- |
| Build | Platform-specific `py314_0` with selector `skip: true  # [not linux64 or py != 314]` |
| Host and run Python | `python 3.14.*` in both sections |
| Other dependencies and package checks | Use the existing recipe declarations, version freeze, import smoke and license payload checks |
| Artifact delivery | Build with `--no-anaconda-upload` and install the exact digest from an isolated indexed local channel |

The draft passed a Jinja/YAML comparison against the existing recipe for its
Python constraints, build identity and other requirements. A Conda renderer
still needs to apply the platform selector and the clean installation needs
to verify the resulting subdirectory, run dependency, file digest, version
and import provenance. The trial recipe text reviewed locally has SHA-256
`cf7f7fc035039f3b75b5cdfd56bb68c0c4b64f90ba5f8d7748bbffceb5d3a477`.

The admitted local-only artifact would be exercised in clean Python 3.14
environments for the existing baseline, storage/dialects, OpenFF and
prepared-attribution profiles. Include both the current unit-descriptor
regression and the MolSysSketcher ionic receiver cases in the installed
checks. Retain the resolved closure and exact artifact receipt for each
completed profile. The trial identity and recipe require explicit maintainer
review before the build. Public release and upload are governed by the
[operator runbook](https://git.uibcdf.org/MolI/MolI-git/src/commit/0242e9ae57ccde4b685a4c17879a1d776fc5080a/runbooks/manual-conda-publication.md)
and [MolI #70](https://git.uibcdf.org/MolI/MolI/issues/70).

## Pending validation

- Hosted execution of the policy caller and the applicable component checks on
  the integrated Forgejo revision, including routine recovery and the weekly
  matrix. PyUnitWizard maintainers own the checks and recovery. The isolated
  runner and workflow compatibility pilot are tracked in [MolI-git #9](https://git.uibcdf.org/MolI/MolI-git/issues/9).
- Full source coverage across Linux Python 3.11–3.13 and macOS arm64, including
  the supported OpenFF cells, in their qualified environments. The table covers
  one Linux interpreter and the profile-specific providers listed above.
- Candidate-specific installed Conda profiles, including prepared attribution,
  and public build, release and publication gates. These require the respective
  candidate and dependency closure. The local rehearsal starts after component
  review of the proposed identity and recipe. Broader installed coverage has
  its own platform and interpreter gates. [MolI #70](https://git.uibcdf.org/MolI/MolI/issues/70)

## Policy proposal for review

For authorized direct-push work during the transition, use the component's
local Linux/Python 3.14 test entry point for the applicable scope. Record the
exact tested commit, command, dependency profile, executed and skipped tests,
test exit status and resource outcome. Identify each outstanding gate, its
owner and its recovery condition in the receiving issue. Review the interim
procedure at the next infrastructure pilot checkpoint and before relying on it
for integration or release decisions. [MolI #69](https://git.uibcdf.org/MolI/MolI/issues/69)
owns the interim policy discussion.

Carry the same component-owned commands into the qualified Forgejo lane. The
pilot should bind the reported status to the tested revision and demonstrate
success, failure and cancellation. MolI owns the platform decision, MolSysSuite
owns member adoption, and PyUnitWizard owns its receiving checks. Close this
record after receiving the applicable hosted policy and component checks or an
explicitly approved disposition for every deferred gate.
