"""PDF Extraction and Processing Service."""

import hashlib
import os
from typing import Any, Dict, List, Optional
import fitz  # PyMuPDF


class PDFExtractionResult:
    def __init__(
        self,
        text_by_page: List[Dict[str, Any]],
        total_pages: int,
        total_text_length: int,
        metadata: Dict[str, Any],
        checksum_sha256: str,
        scanned_pages: List[int],
    ):
        self.text_by_page = text_by_page
        self.total_pages = total_pages
        self.total_text_length = total_text_length
        self.metadata = metadata
        self.checksum_sha256 = checksum_sha256
        self.scanned_pages = scanned_pages


class PDFProcessor:
    """Extracts text, preserves page numbers, and detects scanned pages from PDF documents."""

    @staticmethod
    def compute_checksum(file_path: str) -> str:
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    @classmethod
    def process_pdf(cls, file_path: str) -> PDFExtractionResult:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        checksum = cls.compute_checksum(file_path)
        doc = fitz.open(file_path)

        text_by_page: List[Dict[str, Any]] = []
        scanned_pages: List[int] = []
        total_text_len = 0

        metadata = {
            "title": doc.metadata.get("title") or os.path.basename(file_path),
            "author": doc.metadata.get("author") or "",
            "subject": doc.metadata.get("subject") or "",
            "keywords": doc.metadata.get("keywords") or "",
            "creator": doc.metadata.get("creator") or "",
            "page_count": len(doc),
        }

        for page_idx in range(len(doc)):
            page = doc[page_idx]
            page_num = page_idx + 1  # 1-indexed for citations
            page_text = page.get_text("text").strip()

            # Attempt to extract tables or structured blocks
            blocks = page.get_text("blocks")
            headings = []
            for b in blocks:
                # Text blocks with small length and capital letters can indicate headings
                block_txt = b[4].strip()
                if len(block_txt) < 80 and block_txt.isupper() and len(block_txt) > 3:
                    headings.append(block_txt)

            if not page_text or len(page_text) < 30:
                # Page has minimal text: potentially scanned image
                scanned_pages.append(page_num)

            total_text_len += len(page_text)
            text_by_page.append({
                "page_number": page_num,
                "text": page_text,
                "length": len(page_text),
                "headings": headings,
            })

        doc.close()

        return PDFExtractionResult(
            text_by_page=text_by_page,
            total_pages=len(text_by_page),
            total_text_length=total_text_len,
            metadata=metadata,
            checksum_sha256=checksum,
            scanned_pages=scanned_pages,
        )
