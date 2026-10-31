"""Tabular Data Processor for CSV, XLSX, XLS, and JSON datasets."""

import hashlib
import os
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd


class TabularProfileResult:
    def __init__(
        self,
        name: str,
        row_count: int,
        column_count: int,
        columns: List[Dict[str, Any]],
        sample_rows: List[Dict[str, Any]],
        summary_stats: Dict[str, Any],
        sheet_names: List[str],
        dataframes_by_sheet: Dict[str, pd.DataFrame],
        checksum_sha256: str,
    ):
        self.name = name
        self.row_count = row_count
        self.column_count = column_count
        self.columns = columns
        self.sample_rows = sample_rows
        self.summary_stats = summary_stats
        self.sheet_names = sheet_names
        self.dataframes_by_sheet = dataframes_by_sheet
        self.checksum_sha256 = checksum_sha256


class TabularProcessor:
    """Processes tabular files, profiling schemas, numeric statistics, and missing data."""

    @staticmethod
    def compute_checksum(file_path: str) -> str:
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    @classmethod
    def profile_dataframe(cls, df: pd.DataFrame, dataset_name: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        columns_meta = []
        summary_stats = {}

        # Replace NaN with None for clean JSON serialization
        df_clean = df.replace({np.nan: None})

        for idx, col in enumerate(df.columns):
            series = df[col]
            dtype_str = str(series.dtype)

            is_numeric = pd.api.types.is_numeric_dtype(series)
            is_date = pd.api.types.is_datetime64_any_dtype(series) or "date" in str(col).lower() or "year" in str(col).lower()
            
            geo_keywords = ["state", "district", "region", "country", "tehsil", "taluk", "village", "pincode", "lat", "lon"]
            is_geographic = any(k in str(col).lower() for k in geo_keywords)

            null_count = int(series.isnull().sum())
            distinct_count = int(series.nunique(dropna=True))

            min_val = None
            max_val = None
            mean_val = None

            if is_numeric and series.dropna().count() > 0:
                min_val = str(round(float(series.min()), 4))
                max_val = str(round(float(series.max()), 4))
                mean_val = round(float(series.mean()), 4)

            columns_meta.append({
                "name": str(col),
                "data_type": dtype_str,
                "is_numeric": bool(is_numeric),
                "is_date": bool(is_date),
                "is_geographic": bool(is_geographic),
                "null_count": null_count,
                "distinct_count": distinct_count,
                "min_value": min_val,
                "max_value": max_val,
                "mean_value": mean_val,
                "column_index": idx,
            })

            if is_numeric and series.dropna().count() > 0:
                summary_stats[str(col)] = {
                    "count": int(series.count()),
                    "mean": mean_val,
                    "std": round(float(series.std()), 4) if series.count() > 1 else 0.0,
                    "min": float(series.min()),
                    "25%": round(float(series.quantile(0.25)), 4),
                    "50%": round(float(series.median()), 4),
                    "75%": round(float(series.quantile(0.75)), 4),
                    "max": float(series.max()),
                }

        return columns_meta, summary_stats

    @classmethod
    def process_file(cls, file_path: str, file_type: str) -> TabularProfileResult:
        checksum = cls.compute_checksum(file_path)
        base_name = os.path.basename(file_path)
        dataframes: Dict[str, pd.DataFrame] = {}
        sheet_names: List[str] = []

        if file_type.lower() in ["csv", "txt"]:
            # Try comma then semicolon
            try:
                df = pd.read_csv(file_path)
            except Exception:
                df = pd.read_csv(file_path, sep=";")
            dataframes["default"] = df
            sheet_names = ["default"]

        elif file_type.lower() in ["xlsx", "xls"]:
            excel_file = pd.ExcelFile(file_path)
            sheet_names = excel_file.sheet_names
            for sheet in sheet_names:
                dataframes[sheet] = pd.read_excel(excel_file, sheet_name=sheet)

        elif file_type.lower() in ["json", "jsonl"]:
            if file_type.lower() == "jsonl":
                df = pd.read_json(file_path, lines=True)
            else:
                df = pd.read_json(file_path)
            dataframes["default"] = df
            sheet_names = ["default"]

        elif file_type.lower() == "parquet":
            df = pd.read_parquet(file_path)
            dataframes["default"] = df
            sheet_names = ["default"]
        else:
            raise ValueError(f"Unsupported tabular file type: {file_type}")

        # Primary sheet
        primary_sheet = sheet_names[0]
        primary_df = dataframes[primary_sheet]

        columns_meta, summary_stats = cls.profile_dataframe(primary_df, base_name)

        # 10 sample rows
        sample_df = primary_df.head(10).replace({np.nan: None})
        sample_rows = sample_df.to_dict(orient="records")

        return TabularProfileResult(
            name=base_name,
            row_count=len(primary_df),
            column_count=len(primary_df.columns),
            columns=columns_meta,
            sample_rows=sample_rows,
            summary_stats=summary_stats,
            sheet_names=sheet_names,
            dataframes_by_sheet=dataframes,
            checksum_sha256=checksum,
        )
