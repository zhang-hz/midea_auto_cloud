"""Integration tests for MideaCodec + Python extra fields.

Uses a minimal vendor-style Lua fixture so the contract can be tested without
Home Assistant or the official Lua download.  Skipped when ``lupa`` is not
installed.
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys
import types
import unittest

try:
    import lupa  # noqa: F401
except ImportError:  # pragma: no cover - runtime dependency of the integration
    lupa = None

_CORE = pathlib.Path(__file__).resolve().parents[1] / "core"
_FIXTURE = pathlib.Path(__file__).resolve().parent / "fixtures" / "minimal_codec.lua"
_PACKAGE = "_midea_core_test"


def _load_lua_runtime():
    if _PACKAGE not in sys.modules:
        package = types.ModuleType(_PACKAGE)
        package.__path__ = [str(_CORE)]
        sys.modules[_PACKAGE] = package
    spec = importlib.util.spec_from_file_location(
        f"{_PACKAGE}.lua_runtime", _CORE / "lua_runtime.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _frame(data_type: int, body: bytes) -> str:
    raw = bytearray(16 + len(body))
    raw[15] = data_type
    raw[16:] = body
    return bytes(raw).hex()


@unittest.skipIf(lupa is None, "lupa is not installed")
class CodecExtraFieldsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lua_runtime = _load_lua_runtime()
        cls.codec = cls.lua_runtime.MideaCodec(
            str(_FIXTURE), device_type="T0xAC"
        )

    def test_official_values_are_kept(self):
        decoded = self.codec.decode_status(_frame(0x30, bytes(range(16))))
        # Official values, including 0 / True / a name colliding with an extra.
        self.assertEqual(decoded["power"], "on")
        self.assertEqual(decoded["official_zero"], 0)
        self.assertIs(decoded["official_true"], True)
        self.assertEqual(decoded["comp_target_freq"], 0)

    def test_extra_fields_are_added(self):
        body = bytes(range(0x10, 0x20))
        decoded = self.codec.decode_status(_frame(0x30, body))
        self.assertEqual(decoded["comp_target_freq"], 0)  # official wins
        self.assertEqual(decoded["comp_actual_freq"], 0x12 + 0x13 * 256)
        self.assertEqual(decoded["outdoor_fan_speed"], 0x14)
        self.assertEqual(decoded["exhaust_temp"], 0x17)
        self.assertEqual(decoded["current_a"], 642.4)

    def test_no_extras_for_other_data_types(self):
        decoded = self.codec.decode_status(_frame(0x10, bytes(range(16))))
        self.assertNotIn("comp_actual_freq", decoded)
        self.assertNotIn("current_a", decoded)

    def test_no_extras_for_short_0x30_frame(self):
        decoded = self.codec.decode_status(_frame(0x30, b"\x01" * 14))
        self.assertNotIn("comp_actual_freq", decoded)

    def test_no_extras_for_non_ac_device(self):
        codec = self.lua_runtime.MideaCodec(
            str(_FIXTURE), device_type="T0xDB"
        )
        decoded = codec.decode_status(_frame(0x30, bytes(range(16))))
        self.assertNotIn("comp_actual_freq", decoded)


if __name__ == "__main__":
    unittest.main()
