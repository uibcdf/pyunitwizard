# Homogeneous QuantityRecord (qrec/0.3)

This describes the provisional `qrec/0.3` wire format produced by PyUnitWizard.
The format identifier applies to homogeneous records. Tagged records, bundles
and storage bindings have separate identifiers and contracts.

## Wire representation

A record contains `manifest`, `values`, `block_digests` and `digest`. The manifest
records the following fields.

| Field | Meaning |
| --- | --- |
| `format` | The string `qrec/0.3` |
| `field` | The application field name, or null if the writer did not bind a field |
| `unit` | The canonical unit name produced by the PyUnitWizard Pint registry |
| `si` | The affine conversion to SI, with floating-point `factor` and `offset`, and a map of SI base unit symbols to nonzero `exponents` |
| `kind` | An optional explicit quantity-kind identifier |
| `dtype` | One of `float64`, `float32`, `int64`, `int32`, `int16`, `uint8`, `uint16` |
| `shape` | The integer axis lengths. An empty list denotes a scalar. A zero axis denotes an empty array. |
| `blocks` | Integer element counts for consecutive blocks in row-major order. The sum equals the number of elements. |

For supported units, the SI magnitude is `value * factor + offset`. The
exponents describe `m`, `kg`, `s`, `A`, `K`, `mol` and `cd`. Dimensionless
units have an empty exponent map. A quantity kind must come from the scientific
schema or writer. Dimensionality alone does not distinguish kinds such as
frequency and radioactivity. PyUnitWizard checks the unit name and the SI
description together using its unit registry. It checks the canonical name
and exponent map exactly. A factor or offset may differ by at most
`1e-6 * max(abs(record_value), abs(registry_value))`.

`values` is either a JSON scalar or nested array, or an object with a `base64`
string containing the little-endian numeric bytes. Interpret the values using
the manifest dtype and shape. JSON output represents finite values. The binary
encoding carries nonfinite floats and exact integers beyond the range of a
JavaScript `Number`. The codec preserves signed zero and canonicalizes NaNs
to the quiet-NaN representation of the payload dtype. The little-endian
hexadecimal bytes are `0000c07f` for float32 and `000000000000f87f` for float64.

## Canonical bytes and seal

Canonical manifest encoding uses the following one-byte ASCII tags. Lengths
and entry counts are unsigned 32-bit little-endian integers. Strings and
map keys use UTF-8, with lengths measured in bytes.

| Value | Encoding after the tag |
| --- | --- |
| Null (`n`), false (`f`), true (`t`) | No additional bytes |
| Integer (`i`) | Signed 64-bit little-endian integer |
| Float (`d`) | Finite IEEE 754 binary64, little-endian |
| String (`s`) | Byte length, then UTF-8 bytes |
| List (`l`) | Element count, then each item encoded recursively |
| Map (`m`) | Entry count, then entries sorted by their UTF-8 key bytes. Each entry is the key length, key bytes and recursively encoded value. |

Integer JSON tokens and tokens with a fractional part or exponent produce
different canonical tags. This distinction applies throughout the manifest.
For example, `1.0` is a float and `1` is an integer. Preserve the original
producer JSON when a client cannot retain these types through reserialization.
Base64 covers the numeric payload. The manifest still uses these same rules.

For each zero-based block index, hash the canonical encoding of
`{"block": index, "dtype": dtype}` followed by that block's row-major
little-endian payload bytes. Write the result as `blake2b-128:` followed by
32 lowercase hexadecimal digits. The top digest hashes the canonical
manifest followed by each complete block digest string encoded as ASCII,
in block order. Both use unkeyed BLAKE2b with a 16-byte output parameter.
The seal verifies integrity. Provenance comes from the application and its
trusted transport.

The [published vectors](https://github.com/uibcdf/pyunitwizard/tree/0.29.5/tests/quantity_record_vectors)
provide reproducible records, digests and expected SI values. The Python API
also checks that the sealed SI descriptor describes a known, representable
unit. A reader that verifies digests alone has not checked that unit contract.

## Verification in a Python host

Retain the original record text through transport and storage. At each intake,
including reopen, a trusted host verifies the seal and names the receiver's
expected field, dimensionality and output unit. The consumer binds the
verified values to the same rows and document it displays. On failure, reject
the replacement and preserve the previously accepted document.

```python
import json

import pyunitwizard as puw
from pyunitwizard.record import QuantityRecord, RecordError


def receive_distance(text):
    record = QuantityRecord.from_dict(json.loads(text))
    quantity = record.to_quantity(
        field="distance", dimensionality={"[L]": 1}, unit="nm", form="pint"
    )
    return {"values": puw.get_value(quantity, to_unit="nm").tolist(), "unit": "nm"}


with puw.context(default_form="pint", default_parser="pint", standard_units=["pm", "fs"]):
    source = puw.quantity([3.0, 4.0], "angstrom", form="pint", parser="pint")
    record = QuantityRecord.from_quantity(source, field="distance")
    valid = record.to_dict()
    print(receive_distance(json.dumps(valid)))  # Approximately [0.3, 0.4] nm

    digest = valid["digest"]
    altered = {**valid, "digest": digest[:-1] + ("0" if digest[-1] != "0" else "1")}
    try:
        receive_distance(json.dumps(altered))
    except RecordError as error:
        print(error.code)  # PUW-ERR-REC-001
    else:
        raise AssertionError("The altered seal was accepted")
```

A saved host-verification marker describes the earlier handoff. When the
browser opens a saved file independently, a supported browser reader would
need to verify that file itself. Browser-reader scope remains under
[PyUnitWizard issue 82](https://git.uibcdf.org/MolI/pyunitwizard/issues/82).

## Ionic interaction vectors

The source vectors in `tests/quantity_record_vectors/` with the
`molsyssketcher_ionic_` prefix exercise the ionic page verified in Chromium
and Qt through the Python host. The observed page and its evaluated-empty
counterpart each carry three finite, one-dimensional `float64` columns.

| Field | Canonical unit | Observed column | SI exponents |
| --- | --- | --- | --- |
| `distance` | `nanometer` | `[0.3, 0.3]` | `{"m": 1}` |
| `positive_charge` | `elementary_charge` | `[1.0, 1.0]` | `{"A": 1, "s": 1}` |
| `negative_charge` | `elementary_charge` | `[-1.0, -1.0]` | `{"A": 1, "s": 1}` |

Each `_empty` vector retains the same field, dtype and unit with shape `[0]`.
The `distance_ps` vector has a valid record seal and a time unit. A receiver
expecting a distance must reject it. Other refusal controls request
`positive_charge` from the valid negative-charge record, or flip the last
hexadecimal digit of the top digest on the valid distance record.

The test `tests/test_molsyssketcher_quantity_contract.py` runs the field and
unit handshake under a picometer, femtosecond and coulomb session policy.
The original page evidence and supported host scope are in
[the MolSysSketcher receiving report](https://git.uibcdf.org/MolI/pyunitwizard/issues/82#issuecomment-12214).
