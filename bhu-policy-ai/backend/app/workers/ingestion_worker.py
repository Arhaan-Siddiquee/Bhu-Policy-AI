"""Asynchronous Background Ingestion Worker for Universal File Uploads."""

import os
import uuid
import traceback
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import async_session_maker
from app.models.document import FileUpload, FileStatus, Document, DocumentChunk, DocumentEmbedding
from app.models.dataset import Dataset, DatasetStatus, DatasetColumn, DatasetRow
from app.services.file_processing.processor import UniversalFileProcessor, FileCategory
from app.services.file_processing.pdf_processor import PDFProcessor
from app.services.file_processing.document_processor import DocumentProcessor
from app.services.file_processing.tabular_processor import TabularProcessor
from app.services.file_processing.geo_processor import GeoProcessor
from app.services.document_intelligence.chunker import DocumentChunker
from app.services.rag.embedder import OllamaEmbedder


class IngestionWorker:
    """Executes asynchronous processing pipelines for uploaded files."""

    @classmethod
    async def process_file_job(cls, file_id: uuid.UUID) -> None:
        async with async_session_maker() as db:
            file_upload = await db.get(FileUpload, file_id)
            if not file_upload:
                return

            try:
                # 1. Validating
                file_upload.status = FileStatus.validating
                await db.commit()

                file_path = file_upload.storage_path
                if not os.path.exists(file_path):
                    raise FileNotFoundError(f"Storage file not found at: {file_path}")

                category = UniversalFileProcessor.get_file_category(file_upload.filename)
                ext = file_upload.file_type.lower()

                # 2. Extracting & Processing
                file_upload.status = FileStatus.extracting
                await db.commit()

                if category == FileCategory.DOCUMENT:
                    await cls._process_document(db, file_upload, ext)
                elif category == FileCategory.TABULAR:
                    await cls._process_tabular(db, file_upload, ext)
                elif category == FileCategory.GEOGRAPHIC:
                    await cls._process_geographic(db, file_upload, ext)
                else:
                    raise ValueError(f"Unsupported file category: {category}")

                # 3. Mark Ready
                file_upload.status = FileStatus.ready
                file_upload.error_message = None
                await db.commit()

            except Exception as e:
                await db.rollback()
                file_upload.status = FileStatus.failed
                file_upload.error_message = f"{str(e)}: {traceback.format_exc()[:400]}"
                await db.commit()

    @classmethod
    async def _process_document(cls, db: AsyncSession, file_upload: FileUpload, ext: str) -> None:
        file_path = file_upload.storage_path

        if ext == "pdf":
            extract_res = PDFProcessor.process_pdf(file_path)
        elif ext in ["docx"]:
            extract_res = DocumentProcessor.process_docx(file_path)
        else:
            extract_res = DocumentProcessor.process_text(file_path)

        file_upload.checksum_sha256 = extract_res.checksum_sha256

        # Create Document record
        doc = Document(
            file_upload_id=file_upload.id,
            title=file_upload.title or extract_res.metadata.get("title") or file_upload.original_filename,
            doc_type=ext.upper(),
            page_count=extract_res.total_pages,
            extracted_text_length=extract_res.total_text_length,
            metadata_json=extract_res.metadata,
        )
        db.add(doc)
        await db.flush()

        # Chunking
        chunker = DocumentChunker()
        chunks_data = chunker.chunk_document_pages(extract_res.text_by_page, doc_title=doc.title)

        embedder = OllamaEmbedder()
        chunk_records = []

        file_upload.status = FileStatus.indexing
        await db.commit()

        for cdata in chunks_data:
            chunk = DocumentChunk(
                document_id=doc.id,
                chunk_index=cdata["chunk_index"],
                content=cdata["content"],
                page_number=cdata["page_number"],
                section_heading=cdata["section_heading"],
                token_count=cdata["token_count"],
                metadata_json=cdata["metadata"],
            )
            db.add(chunk)
            chunk_records.append(chunk)

        await db.flush()

        # Generate Embeddings (batch)
        for chunk in chunk_records:
            emb_vector = await embedder.generate_embedding(chunk.content)
            doc_emb = DocumentEmbedding(
                chunk_id=chunk.id,
                embedding=emb_vector,
                model_name=embedder.model,
            )
            db.add(doc_emb)

        await db.flush()

    @classmethod
    async def _process_tabular(cls, db: AsyncSession, file_upload: FileUpload, ext: str) -> None:
        file_path = file_upload.storage_path
        file_upload.status = FileStatus.analysing
        await db.commit()

        tab_res = TabularProcessor.process_file(file_path, ext)
        file_upload.checksum_sha256 = tab_res.checksum_sha256

        # Create Dataset
        dataset = Dataset(
            file_upload_id=file_upload.id,
            user_id=file_upload.user_id,
            name=file_upload.title or tab_res.name,
            description=file_upload.description,
            row_count=tab_res.row_count,
            column_count=tab_res.column_count,
            file_type=ext.upper(),
            sheet_name=tab_res.sheet_names[0] if tab_res.sheet_names else "default",
            profile_json={"summary_stats": tab_res.summary_stats},
            status=DatasetStatus.ready,
            workspace_id=file_upload.workspace_id,
        )
        db.add(dataset)
        await db.flush()

        # Create Dataset Columns
        for col_meta in tab_res.columns:
            col = DatasetColumn(
                dataset_id=dataset.id,
                name=col_meta["name"],
                data_type=col_meta["data_type"],
                is_numeric=col_meta["is_numeric"],
                is_date=col_meta["is_date"],
                is_geographic=col_meta["is_geographic"],
                null_count=col_meta["null_count"],
                distinct_count=col_meta["distinct_count"],
                min_value=col_meta["min_value"],
                max_value=col_meta["max_value"],
                mean_value=col_meta["mean_value"],
                column_index=col_meta["column_index"],
            )
            db.add(col)

        # Store rows (up to 10,000 for database storage)
        primary_df = tab_res.dataframes_by_sheet.get(tab_res.sheet_names[0])
        if primary_df is not None:
            max_store_rows = min(len(primary_df), 10000)
            rows_dict = primary_df.head(max_store_rows).to_dict(orient="records")
            for idx, r_data in enumerate(rows_dict):
                row_rec = DatasetRow(
                    dataset_id=dataset.id,
                    row_index=idx,
                    data_json=r_data,
                )
                db.add(row_rec)

        await db.flush()

    @classmethod
    async def _process_geographic(cls, db: AsyncSession, file_upload: FileUpload, ext: str) -> None:
        file_path = file_upload.storage_path
        if ext == "zip":
            geo_res = GeoProcessor.process_shapefile_zip(file_path)
        else:
            geo_res = GeoProcessor.process_geojson(file_path)

        file_upload.checksum_sha256 = geo_res.checksum_sha256
        # Mark dataset ready with geographic features
        dataset = Dataset(
            file_upload_id=file_upload.id,
            user_id=file_upload.user_id,
            name=file_upload.title or file_upload.original_filename,
            description=file_upload.description,
            row_count=geo_res.feature_count,
            column_count=len(geo_res.columns),
            file_type="GEOJSON",
            profile_json={"crs": geo_res.crs, "bounds": geo_res.bounds},
            status=DatasetStatus.ready,
            workspace_id=file_upload.workspace_id,
        )
        db.add(dataset)
        await db.flush()
