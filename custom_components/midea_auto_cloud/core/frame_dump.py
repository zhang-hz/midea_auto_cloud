"""Helpers for the raw frame dump (``dump_raw_frames`` option)."""

from __future__ import annotations

from datetime import datetime

# Codecs where dataType = info[6] -> raw byte 15.
_AC_DEVICE_TYPES = frozenset({0xAC, 0x44})
_DATA_TYPE_OFFSET = 15


def make_frame_record(
    raw_hex: str,
    source: str,
    device_type: int,
    now: datetime | None = None,
) -> dict:
    """Build one JSONL record for a raw frame.

    ``source`` is ``tx``, ``rx`` or ``lan_rx``.  ``data_type`` is best-effort:
    only AC/thermostat codecs expose dataType at byte 15 of the frame.
    """
    timestamp = now or datetime.now()
    data_type = None
    if device_type in _AC_DEVICE_TYPES and len(raw_hex) >= 32:
        try:
            data_type = int(raw_hex[30:32], 16)
        except ValueError:
            data_type = None
    return {
        "ts": timestamp.isoformat(timespec="milliseconds"),
        "source": source,
        "data_type": data_type,
        "len": len(raw_hex) // 2,
        "hex": raw_hex,
    }


def append_frame(dump_dir: str, record: dict) -> str:
    """Append one record to the daily JSONL file and return its path."""
    import json
    import os

    os.makedirs(dump_dir, exist_ok=True)
    day = str(record.get("ts", ""))[:10].replace("-", "")
    path = os.path.join(dump_dir, f"frames_{day}.jsonl")
    with open(path, "a", encoding="utf-8") as fp:
        fp.write(json.dumps(record, ensure_ascii=False) + "\n")
    return path
