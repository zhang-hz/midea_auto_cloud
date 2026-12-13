"""Unit tests for the Python-side 0x30 extra-field decoder (no HA needed)."""

from __future__ import annotations

import importlib.util
import pathlib
import unittest

_MODULE_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "extra_fields.py"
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
    def _body(self, **values) -> bytes:
        body = bytearray(91)
        for index, value in values.items():
            body[int(index)] = value
        return bytes(body)

    def test_0x30_fields(self):
        body = self._body(**{"10": 38, "11": 38, "28": 135, "52": 135, "54": 87})
        fields = extract_extra_fields("T0xAC", _frame(0x30, body))
        self.assertEqual(fields["comp_target_freq"], 38)
        self.assertEqual(fields["comp_actual_freq"], 38)
        self.assertEqual(fields["outdoor_fan_speed"], 1080)
        self.assertEqual(fields["outdoor_fan_speed_set"], 696)
        self.assertEqual(fields["eev_opening"], 270)

    def test_other_data_type_is_ignored(self):
        body = self._body(**{"10": 36, "11": 35})
        self.assertEqual(extract_extra_fields("T0xAC", _frame(0x10, body)), {})

    def test_short_body_is_ignored(self):
        self.assertEqual(extract_extra_fields("T0xAC", _frame(0x30, b"\x01" * 14)), {})

    def test_unsupported_device_type_is_ignored(self):
        body = self._body(**{"10": 36, "11": 35})
        self.assertEqual(extract_extra_fields("T0xDB", _frame(0x30, body)), {})

    def test_panel_device_type_is_ignored(self):
        body = self._body(**{"10": 36, "11": 35})
        self.assertEqual(extract_extra_fields("T0x44", _frame(0x30, body)), {})

    def test_invalid_hex_is_ignored(self):
        self.assertEqual(extract_extra_fields("T0xAC", "not-hex"), {})


if __name__ == "__main__":
    unittest.main()
