"""Unit tests for the raw frame dump record builder (no HA needed)."""

from __future__ import annotations

import importlib.util
import pathlib
import unittest
import json
import tempfile
from datetime import datetime

_MODULE_PATH = (
    pathlib.Path(__file__).resolve().parents[1] / "core" / "frame_dump.py"
)
_spec = importlib.util.spec_from_file_location("frame_dump", _MODULE_PATH)
frame_dump = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(frame_dump)
make_frame_record = frame_dump.make_frame_record
append_frame = frame_dump.append_frame

_NOW = datetime(2026, 12, 12, 23, 30, 0, 123000)


class FrameDumpTest(unittest.TestCase):
    def test_ac_frame_type(self):
        raw = bytearray(40)
        raw[15] = 0x30
        record = make_frame_record(raw.hex(), "rx", 0xAC, now=_NOW)
        self.assertEqual(record["source"], "rx")
        self.assertEqual(record["data_type"], 0x30)
        self.assertEqual(record["len"], 40)
        self.assertEqual(record["hex"], raw.hex())
        self.assertEqual(record["ts"], "2026-12-12T23:30:00.123")

    def test_non_ac_frame_has_no_data_type(self):
        raw = bytearray(40)
        raw[15] = 0x30
        record = make_frame_record(raw.hex(), "lan_rx", 0xDB, now=_NOW)
        self.assertIsNone(record["data_type"])

    def test_append_frame(self):
        raw = bytearray(40)
        raw[15] = 0x30
        record = make_frame_record(raw.hex(), "tx", 0xAC, now=_NOW)
        with tempfile.TemporaryDirectory() as tmp:
            path = append_frame(tmp, record)
            append_frame(tmp, record)
            lines = pathlib.Path(path).read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[0])["hex"], raw.hex())

    def test_short_frame_has_no_data_type(self):
        record = make_frame_record("0011", "tx", 0xAC, now=_NOW)
        self.assertIsNone(record["data_type"])
        self.assertEqual(record["len"], 2)


if __name__ == "__main__":
    unittest.main()
