"""Regenerate the published QuantityRecord test vectors (tests/quantity_record_vectors/).

The vectors freeze the format: tests assert that the library reproduces them byte for
byte, and third parties use them to check their own readers. The expected SI values are
written by hand here, independently of the implementation. Existing vectors stay fixed
for a format version. New vectors can extend the coverage of that version.
"""

import json
from pathlib import Path

import numpy as np

import pyunitwizard as puw
from pyunitwizard.record import QuantityRecord

FOLDER = Path(__file__).resolve().parents[1] / "tests" / "quantity_record_vectors"

CASES = {
    "scalar_concentration_with_kind": (
        puw.quantity(3.0, "nM", form="pint"),
        "bioactivity.ic50",
        "http://qudt.org/vocab/quantitykind/AmountOfSubstanceConcentration",
        [3.0e-6],  # 3 nmol/L = 3e-9 mol / 1e-3 m^3
    ),
    "coordinates_float32_2d": (
        puw.quantity(np.array([[0.5, 1.0, 1.5], [2.0, 2.5, 3.0]], dtype=np.float32), "nm", form="pint"),
        "structures.coordinates",
        None,
        [0.5e-9, 1.0e-9, 1.5e-9, 2.0e-9, 2.5e-9, 3.0e-9],
    ),
    "counts_int32_dalton": (
        puw.quantity(np.array([180, 18], dtype=np.int32), "dalton", form="pint"),
        "properties.molecular_weight",
        None,
        [180 * 1.66053906892e-27, 18 * 1.66053906892e-27],
    ),
    "affine_celsius": (
        puw.quantity(np.array([20.0, 37.0]), "degC", form="pint"),
        "assay.temperature",
        None,
        [293.15, 310.15],
    ),
    "compound_unit": (
        puw.quantity(np.array([1.0e-3]), "N*s/m**2", form="pint"),
        "fluid.viscosity",
        None,
        [1.0e-3],
    ),
}

# MolSysSketcher #51 / PyUnitWizard #82. The measured inputs are two observations
# with the same distance and charges, and a page with no observations.
ELEMENTARY_CHARGE_COULOMB = 1.602176634e-19
for field, unit, value, si_value in (
    ("distance", "nm", 0.3, 3e-10),
    ("positive_charge", "e", 1.0, ELEMENTARY_CHARGE_COULOMB),
    ("negative_charge", "e", -1.0, -ELEMENTARY_CHARGE_COULOMB),
):
    CASES[f"molsyssketcher_ionic_{field}"] = (
        puw.quantity(np.full(2, value, dtype=np.float64), unit, form="pint", parser="pint"),
        field,
        None,
        [si_value, si_value],
    )
    CASES[f"molsyssketcher_ionic_{field}_empty"] = (
        puw.quantity(np.array([], dtype=np.float64), unit, form="pint", parser="pint"),
        field,
        None,
        [],
    )

# A valid time record with the expected field exercises the receiver's unit check.
CASES["molsyssketcher_ionic_distance_ps"] = (
    puw.quantity(np.array([0.1, 0.2], dtype=np.float64), "ps", form="pint", parser="pint"),
    "distance",
    None,
    [1e-13, 2e-13],
)


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, (quantity, field, kind, si_values) in CASES.items():
        record = QuantityRecord.from_quantity(quantity, field=field, kind=kind)
        case = {"record": record.to_dict(), "si_values": si_values}
        (FOLDER / f"{name}.json").write_text(json.dumps(case, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print("wrote", name)


if __name__ == "__main__":
    main()
