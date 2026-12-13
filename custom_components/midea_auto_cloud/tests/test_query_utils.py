"""Unit tests for 0x30 query selection (no HA needed)."""

from __future__ import annotations

import importlib.util
import pathlib
import unittest

_MODULE_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "query_utils.py"
_spec = importlib.util.spec_from_file_location("query_utils", _MODULE_PATH)
_query_utils = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_query_utils)
ensure_out_run_status_query = _query_utils.ensure_out_run_status_query


class QueryUtilsTest(unittest.TestCase):
    def test_adds_query_once(self):
        mapping = {"queries": [{}]}
        ensure_out_run_status_query(mapping, 0xAC)
        ensure_out_run_status_query(mapping, 0xAC)
        self.assertEqual(
            [q.get("query_type") for q in mapping["queries"]],
            [None, "out_run_status"],
        )

    def test_keeps_existing_queries(self):
        mapping = {"queries": [{"query_type": "run_status"}]}
        ensure_out_run_status_query(mapping, 0xAC)
        self.assertEqual(
            [q.get("query_type") for q in mapping["queries"]],
            ["run_status", "out_run_status"],
        )

    def test_panel_does_not_get_out_run_status(self):
        mapping = {"queries": [{}]}
        ensure_out_run_status_query(mapping, 0x44)
        self.assertEqual(mapping["queries"], [{}])

    def test_other_device_untouched(self):
        mapping = {"queries": [{}]}
        self.assertIs(ensure_out_run_status_query(mapping, 0xDB), mapping)
        self.assertEqual(mapping["queries"], [{}])


if __name__ == "__main__":
    unittest.main()
