#!/usr/bin/env python3
"""Verify extra-field decoding against official Midea Lua codecs.

Usage:
    python scripts/verify_extra_fields.py --lua-dir /path/to/lua

The directory must contain the official ``T_0000_*.lua`` files plus their
cjson/bit dependencies.  The script loads each codec through MideaCodec,
compares the official status before/after extra-field extraction, and checks
that only the intended 0x30 fields are added.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import re
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
CORE = ROOT / "custom_components" / "midea_auto_cloud" / "core"


def load_lua_runtime():
    package_name = "_midea_verify_core"
    package = types.ModuleType(package_name)
    package.__path__ = [str(CORE)]
    sys.modules[package_name] = package
    spec = importlib.util.spec_from_file_location(
        f"{package_name}.lua_runtime", CORE / "lua_runtime.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def frame(data_type: int, body_len: int) -> str:
    """Build a frame with dataType at byte 15 and 0-based body at byte 16."""
    total = body_len + 20
    raw = bytearray(total)
    raw[0] = 0xAA
    raw[1] = total
    raw[11] = body_len + 7
    raw[15] = data_type
    for index in range(body_len):
        raw[16 + index] = (0x10 + index) & 0xFF
    return bytes(raw).hex()


def device_type_for(path: pathlib.Path) -> str | None:
    match = re.match(r"T_0000_([0-9A-F]{2})_", path.name)
    return f"T0x{match.group(1)}" if match else None


def payload(hex_data: str) -> str:
    return json.dumps(
        {
            "deviceinfo": {
                "deviceType": "T0xAC",
                "deviceSubType": "8",
                "deviceSN": "0000114470000",
            },
            "msg": {"data": hex_data},
        }
    )


# Frame body is filled with 0x10, 0x11, 0x12, ... (see frame()).
EXPECTED_0X30 = {
    "comp_target_freq": 0x1A,          # body[10]
    "comp_actual_freq": 0x1B,          # body[11]
    "outdoor_fan_speed": 0x2C * 8,      # body[28] * 8
    "outdoor_fan_speed_set": 0x46 * 8,  # body[54] * 8
    "eev_opening": 0x44 * 2,            # body[52] * 2
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lua-dir", required=True, type=pathlib.Path)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    try:
        import lupa  # noqa: F401
    except ImportError:
        print("lupa is required (pip install lupa)", file=sys.stderr)
        return 2

    lua_runtime = load_lua_runtime()
    files = sorted(args.lua_dir.glob("T_*.lua"))
    if not files:
        print(f"no T_*.lua files in {args.lua_dir}", file=sys.stderr)
        return 2

    failures = 0
    tested = 0
    skipped = []
    for path in files:
        device_type = device_type_for(path)
        try:
            codec = lua_runtime.MideaCodec(str(path), device_type=device_type)
        except Exception as exc:  # noqa: BLE001
            print(f"LOAD FAIL {path.name}: {exc}")
            failures += 1
            continue

        file_tested = False
        for data_type, body_len in ((0x30, 100), (0x10, 130), (0x20, 200)):
            hex_data = frame(data_type, body_len)
            try:
                official_json = codec.data_to_json(payload(hex_data))
                official = json.loads(official_json)["status"]
            except Exception as exc:  # noqa: BLE001
                if device_type in ("T0xAC", "T0x44"):
                    print(f"OFFICIAL FAIL {path.name} 0x{data_type:02X}: {exc}")
                    failures += 1
                continue

            decoded = codec.decode_status(hex_data) or {}
            changed = {
                key: (official[key], decoded.get(key))
                for key in official
                if decoded.get(key) != official[key]
            }
            extras = {key: decoded[key] for key in decoded if key not in official}

            if changed:
                print(f"CHANGED {path.name} 0x{data_type:02X}: {changed}")
                failures += 1

            if device_type in ("T0xAC", "T0x44") and data_type == 0x30:
                if extras != EXPECTED_0X30:
                    print(f"EXTRAS FAIL {path.name}: {extras}")
                    failures += 1
            elif extras:
                print(f"UNEXPECTED EXTRAS {path.name} 0x{data_type:02X}: {extras}")
                failures += 1

            file_tested = True
            if args.verbose:
                print(
                    f"OK {path.name} 0x{data_type:02X}: "
                    f"official={len(official)} extras={sorted(extras)}"
                )
        if file_tested:
            tested += 1
        else:
            skipped.append(path.name)

    if failures:
        print(f"\n{failures} check(s) failed")
        return 1
    print(
        f"\nPASS: {tested} codec(s) tested, official values unchanged, "
        f"extras correct"
    )
    if skipped:
        print(f"SKIPPED (synthetic frame not valid for these codecs): {skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
