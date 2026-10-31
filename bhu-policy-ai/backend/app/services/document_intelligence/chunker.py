"""Document chunking service preserving page references and section headers."""

from typing import Any, Dict, List, Optional
import tiktoken


class DocumentChunker:
    """Chunks document pages into overlapping token windows while preserving page traceability."""

    def __init__(self, chunk_size: int = 600, chunk_overlap: int = 100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except Exception:
            self.tokenizer = None

    def count_tokens(self, text: str) -> int:
        if self.tokenizer:
            try:
                return len(self.tokenizer.encode(text))
            except Exception:
                pass
        # Fallback approximation: 1 token ~ 0.75 words
        return int(len(text.split()) * 1.33)

    def chunk_document_pages(
        self, text_by_page: List[Dict[str, Any]], doc_title: str = ""
    ) -> List[Dict[str, Any]]:
        """Splits page-extracted text into chunks while preserving page numbers and section headings."""
        all_chunks: List[Dict[str, Any]] = []
        chunk_idx = 0

        for page_data in text_by_page:
            page_num = page_data.get("page_number", 1)
            text = page_data.get("text", "").strip()
            headings = page_data.get("headings", [])
            heading = headings[0] if headings else ""

            if not text:
                continue

            words = text.split()
            if not words:
                continue

            # Words per chunk calculation: ~450 words per 600 tokens
            words_per_chunk = int(self.chunk_size * 0.75)
            words_overlap = int(self.chunk_overlap * 0.75)
            step = max(1, words_per_chunk - words_overlap)

            for i in range(0, len(words), step):
                chunk_words = words[i : i + words_per_chunk]
                chunk_text = " ".join(chunk_words)

                # Avoid tiny trailing chunks
                if len(chunk_words) < 20 and all_chunks:
                    continue

                token_cnt = self.count_tokens(chunk_text)

                all_chunks.append({
                    "chunk_index": chunk_idx,
                    "content": chunk_text,
                    "page_number": page_num,
                    "section_heading": heading,
                    "token_count": token_cnt,
                    "metadata": {
                        "document_title": doc_title,
                        "page_number": page_num,
                        "word_count": len(chunk_words),
                    },
                })
                chunk_idx += 1

        return all_chunks
