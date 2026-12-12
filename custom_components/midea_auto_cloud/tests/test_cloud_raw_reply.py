"""Verify the cloud transparent-send reply really yields raw frame bytes.

The cloud returns an AES-encrypted ``reply``; ``_transparent_send_result``
decrypts it to a comma-separated decimal string and ``_send_message`` converts
that back to bytes with ``dec_string_to_bytes(...).hex()``.  This test covers
that exact conversion chain (skipped when pycryptodome is unavailable).
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys
import types
import unittest

try:
    import Crypto  # noqa: F401
except ImportError:  # pragma: no cover - runtime dependency of the integration
    Crypto = None

_CORE = pathlib.Path(__file__).resolve().parents[1] / "core"
_PACKAGE = "_midea_raw_reply_test"


def _load(name: str):
    if _PACKAGE not in sys.modules:
        package = types.ModuleType(_PACKAGE)
        package.__path__ = [str(_CORE)]
        sys.modules[_PACKAGE] = package
    module_name = f"{_PACKAGE}.{name}"
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(
        module_name, _CORE / f"{name}.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


@unittest.skipIf(Crypto is None, "pycryptodome is not installed")
class CloudRawReplyTest(unittest.TestCase):
    def test_transparent_reply_roundtrip(self):
        util = _load("util")
        security = _load("security")
        codec = security.CloudSecurity(None, None, None)
        codec.set_aes_keys(b"0123456789abcdef", None)

        # Include bytes > 127 to exercise the signed-decimal conversion.
        raw = bytes([0x00, 0x01, 0x7F, 0x80, 0xAA, 0x30, 0xFF, 0x10] * 4)
        encrypted = codec.aes_encrypt(util.bytes_to_dec_string(bytearray(raw)))

        # Same steps as MideaCloud._transparent_send_result() + _send_message().
        reply_data = codec.aes_decrypt(bytes.fromhex(encrypted.hex()))
        self.assertIsInstance(reply_data, str)
        recovered = util.dec_string_to_bytes(reply_data)
        self.assertEqual(recovered.hex(), raw.hex())


if __name__ == "__main__":
    unittest.main()
