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

    def test_extended_queries_disabled(self):
        base = [{}]
        result = query_utils.queries_with_extended(base, False)
        self.assertEqual(result, base)
        self.assertIsNot(result, base)

    def test_extended_queries_added_once(self):
        base = [{}, {"query_type": "31_query"}]
        result = query_utils.queries_with_extended(base, True)
        types = [q.get("query_type") for q in result]
        self.assertEqual(types.count("31_query"), 1)
        for query in query_utils.EXTENDED_QUERIES:
            self.assertIn(query["query_type"], types)
        self.assertEqual(types[:2], [None, "31_query"])


if __name__ == "__main__":
    unittest.main()
