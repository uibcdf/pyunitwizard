# Roadmap to 1.0.0

This roadmap retains the historical stabilization stages and records the
current published `0.29.x` baseline before a separately approved `1.0.0` release.

## Development priorities — 2026-12-28

1. Check whether any consumer used the optional `quantities` backend to
   construct measurements with separate values and units. Compare affected
   [scaled values](solved_bugs/quantities_unit_scale.md) with their original
   inputs. Verify stored unit spellings in consumer workflows. The latest
   [source and installed checks](pending_proposals/local_ci_policy_receiving.md#derived-standards-and-adapter-validation)
   cover [power from force and speed](solved_bugs/compound_power_basis.md),
   [explicit backend selection](solved_bugs/compound_standard_form.md)
   and [mass and density in either order](solved_bugs/mass_standard_basis.md).
2. Verify the [integer length boundary](completed_proposals/integer_length_rounding.md)
   in MolSysSketcher and replay the mixed-registry case in MolSysMT. Coordinate
   member adoption and guide distribution in [MolSysSuite #160](https://git.uibcdf.org/MolI/MolSysSuite/issues/160)
   and direct consumers in [MolI #114](https://git.uibcdf.org/MolI/MolI/issues/114).
   Compare the [measured paths](pending_proposals/local_ci_policy_receiving.md#conversion-timings)
   with the same inputs when optimizing.
3. Qualify the integrated revision and its actual distribution artifacts
   against the [release checklist](release_1.0.0_checklist.md). Keep the
   provisional record formats and deferred integrations outside the stable
   API until their individual admission decisions. The [browser reader](https://git.uibcdf.org/MolI/pyunitwizard/issues/82)
   already has a verified Python host route. Independent browser verification
   remains optional.

## Latest published checkpoint — 2026-11-12 UTC

[0.29.5](release_0.29.5_notes.md) delivers the concurrent first-use correction
from #151 and the bounded source-fixture correction #153. All 29 source jobs
and 30 installed cells pass; clean public receiving, served documentation and
source archival are verified. The [publication record](completed_proposals/release_0.29.5.md)
retains exact source/file and executed evidence.
[MolSysSuite #194](https://github.com/uibcdf/molsyssuite/issues/194)
owns guide synchronization and consumer receiving.

## Earlier maintenance checkpoint — 0.29.4

[0.29.4](release_0.29.4_notes.md) delivers the object-row capability and
actionable backend diagnostic contract from #148. All 29 source jobs and
30 installed cells pass; clean public receiving, served documentation and
source archival are verified. The [publication record](completed_proposals/release_0.29.4.md)
retains exact evidence. [MolSysSuite #187](https://github.com/uibcdf/molsyssuite/issues/187)
owns guide synchronization and client receiving. Only conditional proposals
#44, #52 and #87 remain; no open defect or PR was found before publication.

## Earlier maintenance checkpoint — 0.29.3

[0.29.3](release_0.29.3_notes.md) delivers the compatibility-module creator
origin correction from #146 and PR #147. Its
[publication record](completed_proposals/release_0.29.3.md) retains the
source and installed-file evidence. MolSysSuite coordinates receiving and
guide synchronization under
[#185](https://github.com/uibcdf/molsyssuite/issues/185).

## Earlier maintenance checkpoint — 0.29.2

[0.29.2](release_0.29.2_notes.md) is public. Its
[publication record](completed_proposals/release_0.29.2.md) links the source,
Conda archive, 29 source jobs and 30 installed cells. The patch corrects Pint
cutoff conversion, updates the initialization guide and reduces work in two
existing runtime operations (#141–#144). MolSysSuite coordinates client
receiving and guide synchronization under
[#180](https://github.com/uibcdf/molsyssuite/issues/180).

## Historical checkpoint — 2026-10-23

[`0.28.1`](release_0.28.1_notes.md) is public. Its
[publication record](completed_proposals/release_0.28.1.md) retains the exact
source/file, all mandatory source gates, 30 installed cells and independent
public verification. #111 is delivered. The resource/tooling review #116–#118 is
complete. The [#119 archive](solved_bugs/documentation_baseline_refresh.md)
retains current documentation alignment and actual website verification.
See [MolSysSuite #126](https://github.com/uibcdf/molsyssuite/issues/126)
for independent delivery of the corrected canonical guide to clients.

The [#106 evaluation](completed_proposals/quantity_record_hub.md) is complete:
retain direct/live Pint translation, with #120/#122 translator fixes in source.
They are not part of the existing 0.28.1 public artifact. The
[#121 provenance correction](solved_bugs/conversion_baseline_runtime_provenance.md)
is complete. [#123](solved_bugs/unyt_remaining_registry_allocations.md) removes
the remaining unyt registry allocations.
[#124](solved_bugs/pint_unyt_atomic_mass_names.md) corrects Pint atomic-mass
names/prefixes entering unyt, including reversible unit-only translations.
The October 22 review found no further open defect. On October 23 the maintainer
selected #104, #102, #105 and #103, with molecular arrays and heterogeneous
observations from existing consumers. Source implementation and measurements
are delivered with the optional source/installed matrix and archived owning
records: [Zarr](completed_proposals/quantity_record_zarr.md),
[tagged](completed_proposals/quantity_record_tagged.md),
[append](completed_proposals/quantity_record_append.md), and
[Arrow](completed_proposals/quantity_record_arrow.md). Keep final checkpoint
receipts in the owning issues; release preparation and exact public-file
qualification remain separate work.
The public availability announcement belongs in a new MolSysSuite issue only
after the next package and GitHub Release are published and verified. Consumer notice for
the translator corrections is MolSysSuite #127; no new release has been prepared
or published by this work.

The open conditional proposals are #44/#52
(deferred integrations), and #87
(conditional later re-evaluation of a live form). Start from a measured consumer
and each issue's acceptance criteria; see [the pending index](pending_proposals/README.md).

Keep the published record, measurement, optional attribution and storage surfaces
provisional until separately admitted. The current supported baseline is
Linux/macOS arm64 with Python 3.11–3.14; OpenFF has its narrower Python
3.12–3.14/Pint <0.26 profile. No `1.0.0` tag is approved by this checkpoint.

## Release stages

1. `0.17.x` - Hardening and correctness
2. `0.18.x` - API freeze and contract tests
3. `0.19.x` - Historical integration checkpoint (pre-RC)
4. `0.20.x` - Ecosystem interoperability expansion (NumPy/Matplotlib/Pandas path)
5. `0.21.x` - Release candidate consolidation window
6. `0.22.x` - Ecosystem performance integration
7. `0.23.x` - Lazy-loading and API hardening
8. `0.24.x`–`0.29.x` - Further hardening, qualified interchange and optional providers
9. `1.0.0` - Stable release, subject to scope decisions and final approval

## 0.17.x - Hardening and correctness

### Objectives

- Fix known correctness defects in parser/configuration and form adapters.
- Increase confidence in public API behavior with focused regression tests.
- Keep docs synchronized with runtime behavior.

### Exit criteria

- No known high-severity defects in core APIs (`parse`, `convert`, `context`, compatibility checks).
- Full pytest suite green on Linux and macOS with Python `3.11`, `3.12`, `3.13`.
- Public docs and devguide reflect current behavior.

## 0.18.x - API freeze and contract tests

### Objectives

- Freeze public API surface and semantics for the stable line.
- Add explicit contract tests for exported symbols and key invariants.
- Remove ambiguity in parser capability and configuration behavior.
- Keep `release_gates` checks reproducible on Linux and macOS for Python
  `3.11`, `3.12`, `3.13`.

### Exit criteria

- Public exports and error contracts documented and tested.
- No planned breaking API change before `1.0.0`.
- Deprecation policy documented for any remaining legacy aliases.
- Manual `.github/workflows/release_gates.yaml` green on candidate commits.

## 0.19.x - Historical integration checkpoint

### Objectives

- Validate real integration scenarios with `argdigest`, `depdigest`, and `smonitor`.
- Run cross-repo smoke tests in clean environments.
- Run local-sibling smoke tests when `../argdigest`, `../depdigest`, and `../smonitor` are available.
- Collect and triage integrator feedback (blocking vs non-blocking).
- Complete deprecation contract for `pyunitwizard.main` (warning semantics and migration path).
- This line is closed as a historical checkpoint baseline.

### Current checkpoint (2026-03-04)

- Tag `0.19.3` created from `main` as RC checkpoint.
- Current head after RC checkpoint: run `git describe --tags --always`.
- Full suite baseline at current checkpoint: `376 passed` on local Python `3.13`
  (`pytest -q tests --ignore=tests/test_import.py`).
- Integration smoke coverage includes:
  - sibling repo import precedence and contract checks,
  - DepDigest contract/dependency assertions,
  - ArgDigest + PyUnitWizard pipeline checks (success and failure paths),
  - SMonitor catalog/probe diagnostic assertions.
  - shared collective E2E policy: scenario runs in each library repo CI
    (`pyunitwizard`, `argdigest`, `depdigest`, `smonitor`), while
    `molsyssuite` is evidence/coordination-only.
  - backend expansion and hardening for `physipy` and `quantities`.
  - transparent `matplotlib` bridge (`pyunitwizard.utils.matplotlib.setup_matplotlib`)
    to keep standard matplotlib workflows while accepting mixed backend quantities.
  - transparent `numpy` bridge (`pyunitwizard.utils.numpy.setup_numpy`) for
    quantity-aware dispatch in common operations (`mean`, `sum`, `std`, `var`,
    `dot`, `linalg.norm`, `trapezoid`) without changing `numpy` imports.
  - expanded `pandas` interoperability helpers in `pyunitwizard.utils.pandas`
    (`dataframe_from_quantities`, `add_quantity_column`, `get_quantity_column`,
    `get_units_map`, `set_units_map`, `sync_units_map`, `concat`, `merge`)
    with contract coverage.
  - advanced `matplotlib` layout tests (shared axes, twin axes, multi-backend
    compatible overlays).
  - cross-backend frontend matrix tests covering NumPy/Pandas/Matplotlib
    behavior for available backend forms and mixed-form pairs.

### Exit criteria (historical closure)

- Integration smoke checks green across the target ecosystem.
- Local sibling smoke test is passing in development workspaces and skip-safe in CI.
- No blocker incidents open in diagnostics flows.
- `pyunitwizard.main` deprecation policy is documented for pre-`1.0.0` and validated by tests.
- Release checklist for `1.0.0` fully actionable.
- Carry-over scope for `0.20.x`/`0.21.x` documented.

### Deprecation policy for `pyunitwizard.main`

- `0.18.x`: keep compatibility alias and emit `DeprecationWarning` on attribute access.
- `0.19.x`: keep alias without behavior changes, enforce warning/attribute contract by tests.
- `1.0.0`: keep alias only if no downstream blocker remains; otherwise drop in next minor after stable with migration notes.

## 0.20.x interoperability expansion policy

`0.20.x` is now reserved for integration expansion toward "transparent use" with:
- NumPy workflows,
- Matplotlib plotting,
- Pandas tabular pipelines.

Rules:
- keep API behavior additive and backward-compatible with `0.19.x`,
- preserve `pint` as hard dependency and optional backends as soft dependencies,
- avoid forcing users to replace `numpy/matplotlib/pandas` imports with
  `puw.*` imports for common workflows,
- provide explicit `puw.*` helpers as an optional strict mode for integrators.

## 0.21.x RC consolidation policy (completed historical track)

`0.21.x` is the final stabilization window before `1.0.0`:
- validate interoperability additions under CI matrix continuity,
- close remaining collective blockers and traceability contracts,
- freeze behavior and docs for release-owner go/no-go.
- retain `devguide/release_0.21.x_rc_checklist.md` as the historical tracker.

Current checkpoint:
- RC-close checklist completed and tag `0.21.0` created as stabilization-window
  baseline.
- Tag `0.21.1` created as maintenance hardening patch in the RC line:
  - fixed recursion in `forms/api_quantities.py` when converting unit-like inputs,
  - aligned CI coverage environment with optional `physipy` and `quantities` backends.

## 0.22.x and 0.23.x post-RC hardening (historical track)

- `0.22.x` added ecosystem fast tracks and extraction-oriented performance work.
- `0.23.x` introduced PEP 562 API loading, on-demand backend adapters,
  conversion-factor caching, and additional validation/extraction helpers.
- Subsequent work remains pre-`1.0.0` and must preserve the frozen core contracts
  while closing measured correctness, documentation, and performance gaps.

## 1.0.0 - Stable release

### Objectives

- Publish stable API/contracts suitable for production use in scientific libraries.
- Confirm documentation, tests, and release automation are consistent and reproducible.
- Publish and support packages for Linux and macOS; defer Windows until a
  concrete downstream requirement exists.

### Exit criteria

- Full test matrix and release pipeline green.
- `release_1.0.0_checklist.md` completed.
- No open blocker/high-severity bugs in PyUnitWizard core paths.
