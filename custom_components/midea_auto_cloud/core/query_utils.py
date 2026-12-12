"""Helpers for choosing the status queries sent to a device."""

from __future__ import annotations

# Codecs that support the "out_run_status" query type (0x30 frame).
_OUT_RUN_STATUS_DEVICE_TYPES = (0xAC, 0x44)
_OUT_RUN_STATUS_QUERY = {"query_type": "out_run_status"}


def ensure_out_run_status_query(mapping: dict, device_type: int) -> dict:
    """Add the 0x30 query once, keeping any mapping-provided queries intact.

    The 0x30 frame carries the compressor/outdoor data decoded by
    ``extra_fields``; without this query the frame is never requested.
    Returns ``mapping`` for convenient chaining.
    """
    if device_type not in _OUT_RUN_STATUS_DEVICE_TYPES:
        return mapping
    queries = mapping.setdefault("queries", [{}])
    if not isinstance(queries, list):
        return mapping
    if not any(
        isinstance(query, dict) and query.get("query_type") == "out_run_status"
        for query in queries
    ):
        queries.append(dict(_OUT_RUN_STATUS_QUERY))
    return mapping
