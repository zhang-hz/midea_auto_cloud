"""Unit tests for the Python-side 0x30 extra-field decoder (no HA needed)."""

from __future__ import annotations

import importlib.util
import pathlib
import unittest

_MODULE_PATH = (
    pathlib.Path(__file__).resolve().parents[1] / "core" / "extra_fields.py"
)
_spec = importlib.util.spec_from_file_location("extra_fields", _MODULE_PATH)
extra_fields = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(extra_fields)
extract_extra_fields = extra_fields.extract_extra_fields


def _frame(data_type: int, body: bytes) -> str:
    raw = bytearray(16 + len(body))
    raw[15] = data_type
    raw[16:] = body
    return bytes(raw).hex()


class ExtraFieldsTest(unittest.TestCase):
    def test_0x30_fields(self):
        body = bytes(range(0x10, 0x10 + 16))
        fields = extract_extra_fields("T0xAC", _frame(0x30, body))
        self.assertEqual(fields["comp_target_freq"], 0x10 + 0x11 * 256)
        self.assertEqual(fields["comp_actual_freq"], 0x12 + 0x13 * 256)
        self.assertEqual(fields["outdoor_fan_speed"], 0x14)
        self.assertEqual(fields["exhaust_temp"], 0x17)
        self.assertEqual(fields["current_a"], round((0x18 + 0x19 * 256) / 10, 1))

    def test_other_data_type_is_ignored(self):
        body = bytes(range(0x10, 0x10 + 16))
        self.assertEqual(extract_extra_fields("T0xAC", _frame(0x10, body)), {})

    def test_short_body_is_ignored(self):
        self.assertEqual(extract_extra_fields("T0xAC", _frame(0x30, b"\x01" * 14)), {})

    def test_unsupported_device_type_is_ignored(self):
        body = bytes(range(0x10, 0x10 + 16))
        self.assertEqual(extract_extra_fields("T0xDB", _frame(0x30, body)), {})

    def test_invalid_hex_is_ignored(self):
        self.assertEqual(extract_extra_fields("T0xAC", "not-hex"), {})


if __name__ == "__main__":
    unittest.main()
