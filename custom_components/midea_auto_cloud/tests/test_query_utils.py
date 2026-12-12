"""Unit tests for the 0x30 query augmentation (no HA needed)."""

from __future__ import annotations

import importlib.util
import pathlib
import unittest

_MODULE_PATH = (
    pathlib.Path(__file__).resolve().parents[1] / "core" / "query_utils.py"
)
_spec = importlib.util.spec_from_file_location("query_utils", _MODULE_PATH)
query_utils = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(query_utils)
ensure_out_run_status_query = query_utils.ensure_out_run_status_query


class QueryUtilsTest(unittest.TestCase):
    def test_adds_query_once(self):
        mapping = {"queries": [{}]}
        ensure_out_run_status_query(mapping, 0xAC)
        ensure_out_run_status_query(mapping, 0xAC)
        self.assertEqual(
            mapping["queries"],
            [{}, {"query_type": "out_run_status"}],
        )

    def test_keeps_existing_queries(self):
        mapping = {
            "queries": [
                {"query_type": "run_status"},
                {"query_type": "out_run_status"},
            ]
        }
        ensure_out_run_status_query(mapping, 0x44)
        self.assertEqual(len(mapping["queries"]), 2)

    def test_creates_queries_when_missing(self):
        mapping = {}
        ensure_out_run_status_query(mapping, 0xAC)
        self.assertEqual(
            mapping["queries"],
            [{}, {"query_type": "out_run_status"}],
        )

    def test_other_device_type_untouched(self):
        mapping = {"queries": [{}]}
        ensure_out_run_status_query(mapping, 0xDB)
        self.assertEqual(mapping["queries"], [{}])

    def test_non_list_queries_untouched(self):
        mapping = {"queries": ("run_status",)}
        ensure_out_run_status_query(mapping, 0xAC)
        self.assertEqual(mapping["queries"], ("run_status",))


if __name__ == "__main__":
    unittest.main()
