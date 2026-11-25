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
  candidate and dependency closure. PyUnitWizard maintainers recover this
  evidence once the approved GitHub-independent publication procedure and
  MolSysSuite member instructions are available. [MolI #70](https://git.uibcdf.org/MolI/MolI/issues/70)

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
