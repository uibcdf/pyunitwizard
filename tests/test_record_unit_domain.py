import json
from pathlib import Path

import numpy as np
import pytest

import pyunitwizard as puw
from pyunitwizard.record import QuantityRecord, QuantityRecordBundle, RecordError


@pytest.mark.parametrize("unit", ["decibel", "dBm"])
def test_record_writers_refuse_nonlinear_unit_descriptors(unit):
    quantity = puw.quantity(20.0, unit, form="pint", parser="pint")
    writers = (
        lambda: QuantityRecord.from_quantity(quantity, field="level"),
        lambda: QuantityRecord.from_tagged([quantity], field="level"),
        lambda: QuantityRecordBundle.from_quantities({"level": quantity}),
    )
    for write in writers:
        with pytest.raises(RecordError, match="nonlinear"):
            write()


def test_record_readers_refuse_legacy_nonlinear_unit_descriptors():
    path = Path(__file__).parent / "data" / "quantity_record_legacy_logarithmic.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    for layout in ("homogeneous", "tagged"):
        with pytest.raises(RecordError, match="nonlinear"):
            QuantityRecord.from_dict(records[layout])
    with pytest.raises(RecordError, match="nonlinear"):
        QuantityRecordBundle.from_dict(records["bundle"])

    metadata = {key: value for key, value in records["homogeneous"].items() if key != "values"}
    with pytest.raises(RecordError, match="nonlinear"):
        QuantityRecord.validate_metadata(metadata)
    with pytest.raises(RecordError, match="nonlinear"):
        QuantityRecord.from_array(np.asarray(20.0), metadata=metadata)


def test_convert_nonlinear_quantity_explicitly_before_sealing():
    quantity = puw.quantity(20.0, "decibel", form="pint", parser="pint")
    payload = QuantityRecord.from_quantity(quantity, field="level", unit="dimensionless").to_dict()
    record = QuantityRecord.from_dict(payload)
    assert record.values.item() == pytest.approx(100.0)
    assert record.si == {"factor": 1.0, "offset": 0.0, "exponents": {}}
    back = record.to_quantity(field="level", unit="decibel", form="pint")
    assert back.magnitude == pytest.approx(20.0)
