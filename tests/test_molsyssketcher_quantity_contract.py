import json
from pathlib import Path

import numpy as np
import pytest

import pyunitwizard as puw
from pyunitwizard.record import QuantityRecord, RecordError

VECTORS = Path(__file__).with_name("quantity_record_vectors")


def _ionic_record(name):
    vector = VECTORS / f"molsyssketcher_ionic_{name}.json"
    return json.loads(vector.read_text(encoding="utf-8"))["record"]


@pytest.mark.parametrize("empty", [False, True], ids=["observed", "empty"])
@pytest.mark.parametrize(
    "field, unit, dimensions, expected",
    [
        ("distance", "nanometer", {"[L]": 1}, [0.3, 0.3]),
        ("positive_charge", "elementary_charge", {"[A]": 1, "[T]": 1}, [1.0, 1.0]),
        ("negative_charge", "elementary_charge", {"[A]": 1, "[T]": 1}, [-1.0, -1.0]),
    ],
    ids=["distance", "positive-charge", "negative-charge"],
)
def test_host_reads_ionic_columns_under_another_unit_policy(field, unit, dimensions, expected, empty):
    stored = _ionic_record(f"{field}_empty" if empty else field)
    with puw.context(default_form="pint", default_parser="pint", standard_units=["pm", "fs", "coulomb"]):
        record = QuantityRecord.from_dict(stored)
        quantity = record.to_quantity(field=field, unit=unit, dimensionality=dimensions, form="pint")
        values = puw.get_value(quantity, to_unit=unit)

        assert record.unit == unit
        assert values.dtype == np.dtype("float64")
        assert values.shape == ((0,) if empty else (2,))
        np.testing.assert_array_equal(values, [] if empty else expected)
        assert record.to_dict() == stored


def test_host_rejects_altered_ionic_seal():
    stored = _ionic_record("distance")
    digest = stored["digest"]
    stored["digest"] = digest[:-1] + ("0" if digest[-1] != "0" else "1")
    with pytest.raises(RecordError, match="changed outside the codec"):
        QuantityRecord.from_dict(stored)


def test_host_rejects_sealed_charge_under_the_wrong_field():
    record = QuantityRecord.from_dict(_ionic_record("negative_charge"))
    with pytest.raises(RecordError, match="belongs to"):
        record.to_quantity(field="positive_charge", unit="elementary_charge", form="pint")


def test_host_rejects_sealed_distance_with_time_dimensions():
    record = QuantityRecord.from_dict(_ionic_record("distance_ps"))
    assert record.field == "distance"
    with pytest.raises(RecordError, match="cannot be read as"):
        record.to_quantity(field="distance", unit="nanometer", dimensionality={"[L]": 1}, form="pint")
