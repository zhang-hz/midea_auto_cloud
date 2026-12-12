"""Decode fields that the vendor Lua codecs do not expose.

The official codec output is authoritative: values it returns (including 0 and
False) must reach Home Assistant unchanged.  Some outdoor-unit values are
present in the raw 0x30 frame but are not part of that output.  They are
decoded here, in Python, and appended only when the codec did not provide the
same key.

Frame layout for the AC/thermostat codecs bundled with the integration
(``BYTE_PROTOCOL_LENGTH = 6``)::

    raw[15]         dataType (info[6])
    raw[16:]        0-based body bytes (bodyBytes[0] is raw[16])

Only fields confirmed against the live outdoor unit are exported.  Other
values shown by the wired controller (T3/TP/IPM/T5, supercool, suction,
vapor-injection temperatures) are not yet mapped to this frame.
"""

from __future__ import annotations

# Codecs that use dataType = info[6] and BYTE_PROTOCOL_LENGTH = 6.
_0X30_DEVICE_TYPES = frozenset({"T0xAC", "T0x44"})
_DATA_TYPE_OFFSET = 15
_BODY_START = 16
_MIN_0X30_BODY_LEN = 15

_TARGET_FREQ_INDEX = 10
_ACTUAL_FREQ_INDEX = 11
_FAN_SPEED_INDEX = 28
_FAN_SET_INDEX = 54
_EEV_INDEX = 52


def extract_extra_fields(
    device_type: str | None, data_hex: str
) -> dict[str, int]:
    """Return 0x30 fields missing from the official codec status.

    Confirmed mapping (2026-12-13 live unit):

    - body[10] / body[11]: target / actual compressor frequency (Hz)
    - body[28] * 8: outdoor fan actual speed (r/min, 8 r/min per count)
    - body[54] * 8: outdoor fan set speed (r/min)
    - body[52] * 2: outdoor main EEV opening (steps, 2 steps per count)

    Only fields fully present in the frame are returned.  Callers merge with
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

    extras: dict[str, int] = {}
    if len(body) > _ACTUAL_FREQ_INDEX:
        extras["comp_target_freq"] = body[_TARGET_FREQ_INDEX]
        extras["comp_actual_freq"] = body[_ACTUAL_FREQ_INDEX]
    if len(body) > _FAN_SPEED_INDEX:
        extras["outdoor_fan_speed"] = body[_FAN_SPEED_INDEX] * 8
    if len(body) > _FAN_SET_INDEX:
        extras["outdoor_fan_speed_set"] = body[_FAN_SET_INDEX] * 8
    if len(body) > _EEV_INDEX:
        extras["eev_opening"] = body[_EEV_INDEX] * 2
    return extras
