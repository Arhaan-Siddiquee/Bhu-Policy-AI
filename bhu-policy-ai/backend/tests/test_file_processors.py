"""Unit tests for BhuPolicy AI File Processors."""

import os
import tempfile
import pandas as pd
import pytest

from app.services.file_processing.processor import UniversalFileProcessor, FileCategory
from app.services.file_processing.document_processor import DocumentProcessor
from app.services.file_processing.tabular_processor import TabularProcessor
from app.services.file_processing.geo_processor import GeoProcessor


def test_file_category_routing():
    assert UniversalFileProcessor.get_file_category("report.pdf") == FileCategory.DOCUMENT
    assert UniversalFileProcessor.get_file_category("data.csv") == FileCategory.TABULAR
    assert UniversalFileProcessor.get_file_category("stats.xlsx") == FileCategory.TABULAR
    assert UniversalFileProcessor.get_file_category("boundary.geojson") == FileCategory.GEOGRAPHIC
    assert UniversalFileProcessor.get_file_category("archive.zip") == FileCategory.GEOGRAPHIC


def test_text_document_processor():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("Line 1: Land Modernization Policy.\nLine 2: Record of Rights computerization.")
        f_path = f.name

    try:
        res = DocumentProcessor.process_text(f_path)
        assert res.total_pages >= 1
        assert res.total_text_length > 0
        assert len(res.checksum_sha256) == 64
        assert "Land Modernization" in res.text_by_page[0]["text"]
    finally:
        if os.path.exists(f_path):
            os.remove(f_path)


def test_tabular_processor_profiling():
    df = pd.DataFrame({
        "State": ["Maharashtra", "Karnataka", "Madhya Pradesh"],
        "Reporting Year": ["2023-24", "2023-24", "2023-24"],
        "Total Records": [1000, 2000, 1500],
        "Digitized Records": [950, 1900, 1400],
    })

    cols_meta, summary = TabularProcessor.profile_dataframe(df, "test_dataset")
    assert len(cols_meta) == 4

    state_col = next(c for c in cols_meta if c["name"] == "State")
    assert state_col["is_geographic"] is True
    assert state_col["is_numeric"] is False

    tot_col = next(c for c in cols_meta if c["name"] == "Total Records")
    assert tot_col["is_numeric"] is True
    assert tot_col["min_value"] == "1000.0"
    assert tot_col["max_value"] == "2000.0"
    assert "Total Records" in summary
    assert summary["Total Records"]["mean"] == 1500.0

