# BhuPolicy AI — Architectural Specification

## 1. System Vision & Purpose
**BhuPolicy AI** is an evidence-driven research, document intelligence, data analytics, and geographic information platform designed specifically for land governance. The system couples unstructured document intelligence (hybrid RAG with strict page provenance) with structured data intelligence (deterministic Pandas and NumPy calculation engine) into a unified research assistant.

---

## 2. Component Architecture

```mermaid
flowchart TD
    subgraph Client [Frontend - Next.js / TypeScript]
        UI[Government Enterprise Dashboard]
        UploadUI[Universal Drag-and-Drop Uploader]
        ChatUI[Evidence-Backed Research Assistant]
        DataUI[Tabular Profiling & Data Analytics]
        GISUI[Interactive Leaflet Choropleth Map]
        SimUI[Policy Scenario Simulator]
    end

    subgraph Server [Backend - FastAPI / Python 3.12]
        Router[FastAPI API Gateway]
        Auth[JWT & RBAC Security Layer]
        
        subgraph Pipelines [Intelligence Engines]
            DocPipeline[Document Pipeline - PyMuPDF / Text Chunking]
            TabPipeline[Tabular Pipeline - Pandas Schema Profiler]
            GeoPipeline[GIS Pipeline - GeoPandas / PostGIS]
            DataEngine[Deterministic Data Engine - Formula Computations]
            HybridRAG[Hybrid RAG Engine]
        end
        
        subgraph Workers [Async Background Workers]
            Worker[Ingestion Job Processor]
        end
    end

    subgraph StorageLayer [Infrastructure Storage & AI Runtime]
        PG[(PostgreSQL 16 + PostGIS + pgvector)]
        Disk[(Local Secure Storage)]
        Ollama[Ollama Runtime - Qwen3 4B & nomic-embed-text]
        Reranker[CrossEncoder - ms-marco-MiniLM-L-6-v2]
    end

    UI --> Router
    Router --> Pipelines
    Pipelines --> PG
    Pipelines --> Disk
    HybridRAG --> Ollama
    HybridRAG --> Reranker
    Worker --> PG
```

---

## 3. Core Subsystems

### A. Universal Manual Upload & Ingestion Engine
- Supports PDF, DOCX, TXT, CSV, XLSX, XLS, JSON, GeoJSON, and Shapefile archives (ZIP).
- Ingestion states: `uploaded` → `validating` → `processing` → `extracting` → `indexing` → `analysing` → `ready` / `failed`.
- Automatic SHA256 checksum generation for duplicate detection.
- Complete page numbering and section header preservation.

### B. Source-Aware Hybrid RAG Engine
- **Dense Retrieval**: `nomic-embed-text` (768 dimensions) with cosine distance (`<=>`) via `pgvector`.
- **Lexical Retrieval**: PostgreSQL full-text search with term ranking across chunks.
- **Reciprocal Rank Fusion**: $RRF(d) = \sum \frac{1}{k + rank(d)}$ ($k=60$).
- **Neural Reranking**: Sentence Transformers CrossEncoder running on CPU to preserve 6GB GPU VRAM for the primary model.
- **Strict Evidence Grounding**: Prompt-injection isolated prompt template treating retrieved excerpts as data rather than instructions.

### C. Deterministic Tabular Analytics Engine
- Translates natural language inquiries into structured operation plans (`QueryPlanner`).
- Executes computations deterministically via Pandas/NumPy (e.g., digitization rate formulas, top-N rankings, group aggregations, YoY growth).
- Generates exact formula transparency and Recharts-compatible visualizations.

### D. GeoInsights GIS Module
- India state and district spatial boundary layers.
- Choropleth classification using equal intervals or quantiles.
- Null-preserving representation (unavailable data rendered distinctly from zero).

