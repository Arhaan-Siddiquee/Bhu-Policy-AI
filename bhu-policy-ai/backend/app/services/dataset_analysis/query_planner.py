"""Deterministic Safe Query Planner for Tabular Data Analysis."""

import json
import re
from typing import Any, Dict, List, Optional
import httpx
from app.core.config import get_settings

settings = get_settings()

ALLOWED_OPERATIONS = [
    "top_n",
    "bottom_n",
    "summary",
    "filter",
    "group_by_mean",
    "group_by_sum",
    "rate_calculation",
    "correlation",
    "yoy_change",
    "comparison",
]


class QueryPlanner:
    """Translates natural language questions into safe, structured analytical operations."""

    @classmethod
    def plan_rule_based(cls, query: str, columns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Heuristic rule-based planner that works deterministically even without an LLM."""
        query_lower = query.lower()
        col_names = [c["name"] for c in columns]
        numeric_cols = [c["name"] for c in columns if c.get("is_numeric")]
        geo_cols = [c["name"] for c in columns if c.get("is_geographic")]

        target_col = None
        for col in col_names:
            if col.lower() in query_lower:
                target_col = col
                break

        if not target_col and numeric_cols:
            target_col = numeric_cols[0]

        geo_col = geo_cols[0] if geo_cols else (col_names[0] if col_names else "State")

        # Top 5 / Highest / Top N
        top_match = re.search(r"(?:top|highest|greatest|best|maximum|most)\s*(\d+)?", query_lower)
        if top_match:
            n = int(top_match.group(1)) if top_match.group(1) else 5
            return {
                "operation": "top_n",
                "target_column": target_col,
                "group_column": geo_col,
                "limit": n,
                "ascending": False,
            }

        # Lowest / Bottom N
        bottom_match = re.search(r"(?:bottom|lowest|least|minimum|worst)\s*(\d+)?", query_lower)
        if bottom_match:
            n = int(bottom_match.group(1)) if bottom_match.group(1) else 5
            return {
                "operation": "bottom_n",
                "target_column": target_col,
                "group_column": geo_col,
                "limit": n,
                "ascending": True,
            }

        # Rates or Percentages (e.g. digitization rate)
        if "rate" in query_lower or "percentage" in query_lower or "%" in query_lower:
            return {
                "operation": "rate_calculation",
                "target_column": target_col,
                "group_column": geo_col,
                "limit": 10,
            }

        # Average / Mean
        if "average" in query_lower or "mean" in query_lower:
            return {
                "operation": "group_by_mean",
                "target_column": target_col,
                "group_column": geo_col,
            }

        # Total / Sum
        if "total" in query_lower or "sum" in query_lower:
            return {
                "operation": "group_by_sum",
                "target_column": target_col,
                "group_column": geo_col,
            }

        # Default: summary
        return {
            "operation": "summary",
            "target_column": target_col,
            "group_column": geo_col,
            "limit": 10,
        }
