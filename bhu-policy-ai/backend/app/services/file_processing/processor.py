"""Unified File Ingestion & Routing Processor."""

import os
import uuid
from typing import Any, Dict, Optional
from app.services.file_processing.pdf_processor import PDFProcessor
from app.services.file_processing.document_processor import DocumentProcessor
from app.services.file_processing.tabular_processor import TabularProcessor
from app.services.file_processing.geo_processor import GeoProcessor


class FileCategory:
    DOCUMENT = "document"
    TABULAR = "tabular"
    GEOGRAPHIC = "geographic"
    IMAGE = "image"
    UNKNOWN = "unknown"


class UniversalFileProcessor:
    """Detects file category and executes the appropriate extraction pipeline."""

    SUPPORTED_EXTENSIONS = {
        "pdf": FileCategory.DOCUMENT,
        "docx": FileCategory.DOCUMENT,
        "txt": FileCategory.DOCUMENT,
        "md": FileCategory.DOCUMENT,
        "markdown": FileCategory.DOCUMENT,
        "csv": FileCategory.TABULAR,
        "xlsx": FileCategory.TABULAR,
        "xls": FileCategory.TABULAR,
        "json": FileCategory.TABULAR,
        "jsonl": FileCategory.TABULAR,
        "parquet": FileCategory.TABULAR,
        "geojson": FileCategory.GEOGRAPHIC,
        "zip": FileCategory.GEOGRAPHIC,  # shapefile zip
    }

    @classmethod
    def get_file_category(cls, filename: str) -> str:
        ext = filename.split(".")[-1].lower() if "." in filename else ""
        return cls.SUPPORTED_EXTENSIONS.get(ext, FileCategory.UNKNOWN)

    @classmethod
    def validate_file(cls, filename: str, file_size: int, max_mb: int = 100) -> None:
        ext = filename.split(".")[-1].lower() if "." in filename else ""
        if ext not in cls.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file format '.{ext}'. Supported formats: PDF, DOCX, TXT, MD, CSV, XLSX, XLS, JSON, GeoJSON, Shapefile (ZIP)."
            )
        if file_size > max_mb * 1024 * 1024:
            raise ValueError(f"File size exceeds maximum allowed limit of {max_mb} MB.")
