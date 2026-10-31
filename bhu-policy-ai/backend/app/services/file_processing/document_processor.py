"""DOCX, TXT, and Markdown Processing Service."""

import hashlib
import os
from typing import Any, Dict, List
import docx


class DocumentExtractionResult:
    def __init__(
        self,
        text_by_page: List[Dict[str, Any]],
        total_pages: int,
        total_text_length: int,
        metadata: Dict[str, Any],
        checksum_sha256: str,
    ):
        self.text_by_page = text_by_page
        self.total_pages = total_pages
        self.total_text_length = total_text_length
        self.metadata = metadata
        self.checksum_sha256 = checksum_sha256


class DocumentProcessor:
    """Extracts text and structure from DOCX, TXT, and Markdown documents."""

    @staticmethod
    def compute_checksum(file_path: str) -> str:
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    @classmethod
    def process_docx(cls, file_path: str) -> DocumentExtractionResult:
        checksum = cls.compute_checksum(file_path)
        doc = docx.Document(file_path)

        paragraphs = []
        headings = []
        current_heading = "Introduction"

        for p in doc.paragraphs:
            text = p.text.strip()
            if not text:
                continue
            if p.style.name.startswith("Heading"):
                current_heading = text
                headings.append(text)
            paragraphs.append({"heading": current_heading, "text": text})

        # Estimate virtual pages (~500 words per page)
        full_text = "\n\n".join(p["text"] for p in paragraphs)
        words = full_text.split()
        words_per_page = 400
        total_pages = max(1, (len(words) + words_per_page - 1) // words_per_page)

        text_by_page = []
        for i in range(total_pages):
            start_w = i * words_per_page
            end_w = min(len(words), (i + 1) * words_per_page)
            page_text = " ".join(words[start_w:end_w])
            text_by_page.append({
                "page_number": i + 1,
                "text": page_text,
                "length": len(page_text),
                "headings": headings[:3] if i == 0 else [],
            })

        return DocumentExtractionResult(
            text_by_page=text_by_page,
            total_pages=total_pages,
            total_text_length=len(full_text),
            metadata={"title": os.path.basename(file_path), "headings": headings},
            checksum_sha256=checksum,
        )

    @classmethod
    def process_text(cls, file_path: str) -> DocumentExtractionResult:
        checksum = cls.compute_checksum(file_path)
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            full_text = f.read()

        words = full_text.split()
        words_per_page = 400
        total_pages = max(1, (len(words) + words_per_page - 1) // words_per_page)

        text_by_page = []
        for i in range(total_pages):
            start_w = i * words_per_page
            end_w = min(len(words), (i + 1) * words_per_page)
            page_text = " ".join(words[start_w:end_w])
            text_by_page.append({
                "page_number": i + 1,
                "text": page_text,
                "length": len(page_text),
                "headings": [],
            })

        return DocumentExtractionResult(
            text_by_page=text_by_page,
            total_pages=total_pages,
            total_text_length=len(full_text),
            metadata={"title": os.path.basename(file_path)},
            checksum_sha256=checksum,
        )
