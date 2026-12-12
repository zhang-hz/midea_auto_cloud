"""Decode fields that the vendor Lua codecs do not expose.

The official codec output is authoritative: values it returns (including 0 and
False) must reach Home Assistant unchanged.  Some useful outdoor-unit values
are present in the raw 0x30 frame but are not part of that output.  They are
decoded here, in Python, and appended only when the codec did not provide the
same key.

Frame layout for the AC/thermostat codecs bundled with the integration
(``BYTE_PROTOCOL_LENGTH = 6``)::

    raw[15]         dataType (info[6])
    raw[16:]        0-based body bytes (bodyBytes[0] is raw[16])

Only the 0x30 (outdoor unit) frame is parsed.  The byte offsets below were
derived from the vendor frames; keep them in sync with the packet dump
(``dump_raw_frames``) when adding fields.
"""

from __future__ import annotations

# Codecs that use dataType = info[6] and BYTE_PROTOCOL_LENGTH = 6.
_0X30_DEVICE_TYPES = frozenset({"T0xAC", "T0x44"})
_DATA_TYPE_OFFSET = 15
_BODY_START = 16
# The official codecs ignore a 0x30 body shorter than 15 bytes; do the same.
_MIN_0X30_BODY_LEN = 15


def extract_extra_fields(
    device_type: str | None, data_hex: str
) -> dict[str, int | float]:
    """Return 0x30 fields missing from the official codec status.

    The result is intentionally small and collision-free: callers merge it with
    ``setdefault`` so an official value can never be replaced.
    """
    if device_type not in _0X30_DEVICE_TYPES:
        return {}
    try:
        raw = bytes.fromhex(data_hex)
    except (TypeError, ValueError):
        return {}
    if len(raw) <= _DATA_TYPE_OFFSET or raw[_DATA_TYPE_OFFSET] != 0x30:
        return {}
    body = raw[_BODY_START:]
    if len(body) < _MIN_0X30_BODY_LEN:
        return {}
    return {
        "comp_target_freq": body[0] + body[1] * 256,
        "comp_actual_freq": body[2] + body[3] * 256,
        "outdoor_fan_speed": body[4],
        "exhaust_temp": body[7],
        "current_a": round((body[8] + body[9] * 256) / 10.0, 1),
    }
