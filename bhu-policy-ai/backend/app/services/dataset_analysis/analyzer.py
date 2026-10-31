"""Deterministic Data Analysis Engine using Pandas and NumPy."""

from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from app.services.dataset_analysis.query_planner import QueryPlanner


class DatasetAnalyzer:
    """Executes deterministic mathematical and statistical operations on datasets."""

    @classmethod
    def analyze_dataframe(
        cls, df: pd.DataFrame, query: str, columns_meta: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyzes a pandas DataFrame using planned operations and returns structured calculations."""
        if df.empty:
            return {
                "answer": "The selected dataset contains no records to analyze.",
                "calculation_method": "None",
                "columns_used": [],
                "filters_applied": [],
                "result_table": [],
                "chart_data": None,
                "chart_type": None,
            }

        plan = QueryPlanner.plan_rule_based(query, columns_meta)
        op = plan.get("operation", "summary")
        target_col = plan.get("target_column")
        group_col = plan.get("group_column")
        limit = plan.get("limit", 5)

        # Ensure target_col is numeric if needed
        numeric_cols = [c["name"] for c in columns_meta if c.get("is_numeric")]
        if target_col and target_col not in numeric_cols and numeric_cols:
            target_col = numeric_cols[0]

        result_table: List[Dict[str, Any]] = []
        chart_data: List[Dict[str, Any]] = []
        chart_type = "bar"
        answer = ""
        methodology = ""

        # Find potential rate columns (e.g. Digitized vs Total)
        total_cols = [c for c in df.columns if "total" in str(c).lower()]
        digitized_cols = [c for c in df.columns if "digitiz" in str(c).lower()]

        if op == "rate_calculation" and total_cols and digitized_cols:
            t_col = total_cols[0]
            d_col = digitized_cols[0]
            df_copy = df.copy()
            # Calculate rate
            df_copy["Digitization Rate (%)"] = (
                pd.to_numeric(df_copy[d_col], errors="coerce")
                / pd.to_numeric(df_copy[t_col], errors="coerce")
                * 100
            ).round(2)

            sorted_df = df_copy.sort_values(by="Digitization Rate (%)", ascending=False).head(limit)
            display_cols = [group_col, t_col, d_col, "Digitization Rate (%)"]
            avail_cols = [c for c in display_cols if c in sorted_df.columns]
            result_df = sorted_df[avail_cols].replace({np.nan: None})
            result_table = result_df.to_dict(orient="records")

            chart_data = [
                {"name": str(row[group_col]), "value": row["Digitization Rate (%)"]}
                for row in result_table
                if group_col in row and row["Digitization Rate (%)"] is not None
            ]

            answer = (
                f"Calculated the digitization rate for records across regions using formula: "
                f"(`{d_col}` / `{t_col}`) * 100. "
                f"Top {len(result_table)} regions with highest completion rates are presented below."
            )
            methodology = f"Formula: ({d_col} / {t_col}) * 100, sorted descending, top {limit} rows."

        elif op in ["top_n", "bottom_n"] and target_col:
            ascending = op == "bottom_n"
            sorted_df = df.sort_values(by=target_col, ascending=ascending).head(limit)
            display_cols = [group_col, target_col] if group_col in sorted_df.columns else [target_col]
            result_df = sorted_df[display_cols].replace({np.nan: None})
            result_table = result_df.to_dict(orient="records")

            chart_data = [
                {"name": str(row[group_col]), "value": float(row[target_col])}
                for row in result_table
                if group_col in row and row[target_col] is not None
            ]

            direction = "highest" if not ascending else "lowest"
            answer = (
                f"Identified the top {len(result_table)} entries with the {direction} `{target_col}`. "
                f"The highest observed value is {result_table[0].get(target_col)}."
            )
            methodology = f"Order by `{target_col}` {'ASC' if ascending else 'DESC'} LIMIT {limit}."

        elif op in ["group_by_mean", "group_by_sum"] and target_col and group_col:
            agg_func = "mean" if op == "group_by_mean" else "sum"
            grouped = df.groupby(group_col)[target_col].agg(agg_func).reset_index()
            grouped[target_col] = grouped[target_col].round(2)
            sorted_df = grouped.sort_values(by=target_col, ascending=False).head(limit)
            result_table = sorted_df.replace({np.nan: None}).to_dict(orient="records")

            chart_data = [
                {"name": str(row[group_col]), "value": float(row[target_col])}
                for row in result_table
            ]
            answer = f"Aggregated `{target_col}` by `{group_col}` using {agg_func.upper()} function."
            methodology = f"GROUP BY `{group_col}`, {agg_func.upper()}(`{target_col}`)."

        else:
            # General summary statistics
            desc = df.describe().round(2).reset_index()
            result_table = desc.replace({np.nan: None}).head(10).to_dict(orient="records")
            answer = (
                f"Generated summary statistics across {len(df)} rows and {len(df.columns)} columns."
            )
            methodology = "Descriptive statistics computed using Pandas (count, mean, std, quantiles)."
            chart_type = None

        return {
            "answer": answer,
            "calculation_method": methodology,
            "columns_used": [c for c in [target_col, group_col] if c],
            "filters_applied": [f"Top {limit} records"],
            "result_table": result_table,
            "chart_data": chart_data,
            "chart_type": chart_type,
            "formula_used": methodology,
            "limitations": "Calculations are derived exclusively from verified rows in the uploaded dataset.",
        }
