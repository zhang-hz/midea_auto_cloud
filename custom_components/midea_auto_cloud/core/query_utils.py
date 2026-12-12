"""Helpers for choosing the status queries sent to a device."""

from __future__ import annotations

# Codecs that support the "out_run_status" query type (0x30 frame).
_OUT_RUN_STATUS_DEVICE_TYPES = (0xAC, 0x44)
_OUT_RUN_STATUS_QUERY = {"query_type": "out_run_status"}

# Additional diagnostic queries understood by the T0xAC/T0x44 codecs.  They
# expose the engineering values the wired controller shows (T3/TP/IPM/T5,
# EEV openings, etc.).  Unsupported codecs fall back to the default query, so
# keep this behind the ``extended_queries`` option.
EXTENDED_QUERIES: tuple[dict, ...] = (
    {"query_type": "run_status_2"},
    {"query_type": "15_query"},
    {"query_type": "15_query_2"},
    {"query_type": "31_query"},
    {"query_type": "4c_query"},
    {"query_type": "51_query"},
    {"query_type": "c002_query"},
    {"query_type": "c003_query"},
    {"query_type": "c006_query"},
    {"query_type": "water_model_run_status"},
)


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


def queries_with_extended(base_queries: list, enabled: bool) -> list:
    """Return a copy of ``base_queries`` plus diagnostic queries when enabled."""
    queries = [dict(query) if isinstance(query, dict) else query for query in base_queries]
    if not enabled:
        return queries
    existing = {
        query.get("query_type")
        for query in queries
        if isinstance(query, dict) and query.get("query_type")
    }
    for query in EXTENDED_QUERIES:
        if query["query_type"] not in existing:
            queries.append(dict(query))
            existing.add(query["query_type"])
    return queries
