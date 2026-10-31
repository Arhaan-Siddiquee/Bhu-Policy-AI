# BhuPolicy AI
> **An Evidence-Driven Research and Policy Intelligence Platform for Land Governance**  
> *Independent Computer Science Engineering Major Project*

---

## 1. Project Overview
**BhuPolicy AI** is a land governance research and decision-support platform designed to operate completely independently of third-party paid AI APIs. Built for researchers, policymakers, and land revenue analysts, it bridges unstructured document intelligence (policy whitepapers, cadastral guidelines, acts) and structured data intelligence (land digitization statistics, district land utilization tables) into a unified, evidence-grounded research assistant.

### Key Capabilities
1. **Universal Manual File Upload**: Drag-and-drop manual upload of PDF, DOCX, TXT, CSV, XLSX, XLS, JSON, GeoJSON, and Shapefile ZIP archives.
2. **Grounded Document Intelligence**: Hybrid RAG pipeline combining dense vector retrieval (`pgvector` + `nomic-embed-text`) with PostgreSQL full-text search, merged via Reciprocal Rank Fusion ($k=60$) and reranked using a CPU-based Cross-Encoder.
3. **Deterministic Data Intelligence**: Pure mathematical computations using Pandas and NumPy for calculations (digitization rates, top-N rankings, aggregations, YoY trends) — eliminating AI hallucination of numerical statistics.
4. **GeoInsights Interactive GIS**: Multi-tier choropleth mapping across Indian state and district boundaries with equal-interval and quantile classification.
5. **Policy Scenario Simulator**: Multi-year hypothetical projection models with transparent formulas and explicit policy disclaimers.

---

## 2. Technology Stack

| Layer | Technology | Version / Spec |
|---|---|---|
| **Frontend** | Next.js, React, TypeScript | Next.js 15, React 19, TypeScript 5 |
| **Styling** | Tailwind CSS | Government Enterprise Aesthetics |
| **Backend** | Python FastAPI | FastAPI 0.115, Python 3.12 |
| **Database** | PostgreSQL + PostGIS + pgvector | PostgreSQL 16, pgvector 0.3.6 |
| **Local LLM** | Qwen3 4B via Ollama | Local inference on NVIDIA RTX 4050 6GB VRAM |
| **Embeddings** | nomic-embed-text | 768-dimensional dense vectors |
| **Neural Reranking** | Sentence Transformers CrossEncoder | `ms-marco-MiniLM-L-6-v2` running on CPU |
| **Data Processing** | Pandas, NumPy | Exact deterministic calculations |
| **PDF Extraction** | PyMuPDF (fitz) | Page-traceable text extraction |
| **GIS Engine** | GeoPandas, Shapely, Leaflet | WGS84 spatial polygon rendering |
| **Charts** | Recharts | Responsive analytical visualizations |

---

## 3. Hardware & Environment Specifications
Optimized for local execution on Windows 11:
- **Device**: ASUS Vivobook
- **GPU**: NVIDIA GeForce RTX 4050 Laptop GPU (6 GB VRAM)
- **RAM**: 16 GB System Memory
- **OS**: Windows 11 64-bit

---

## 4. Quick Start Guide (Windows PowerShell)

### Step 1: Clone and Enter Workspace
```powershell
cd "c:\Users\siddi\Downloads\major project\Major-project\bhu-policy-ai"
```

### Step 2: Environment Setup
```powershell
Copy-Item .env.example .env
```

### Step 3: Start PostgreSQL with PostGIS & pgvector
```powershell
docker compose up -d db
```

### Step 4: Pull Local AI Models in Ollama
Ensure [Ollama](https://ollama.com/) is running on Windows, then:
```powershell
ollama pull qwen3:4b
ollama pull nomic-embed-text
```

### Step 5: Backend Setup & Database Seeding
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python ..\scripts\seed_database.py
uvicorn app.main:app --reload --port 8000
```

### Step 6: Frontend Startup
In a separate PowerShell terminal:
```powershell
cd frontend
npm install --legacy-peer-deps
npm run dev
```
Open **http://localhost:3000** in your browser.

---

## 5. Default Demonstration Credentials
- **Email**: `admin@bhupolicy.gov.in`
- **Password**: `admin123`
*(Or register a new researcher account directly from the login page)*

---

## 6. End-to-End Verification Scenarios

### Scenario A — Research Document Intelligence
1. Navigate to **Knowledge Hub**.
2. Upload `scripts/demo_data/dilrmp_policy_report.pdf`.
3. Ingestion pipeline will validate, extract pages, chunk tokens, and generate dense vectors.
4. Open **AI Research Assistant**, select the file, and ask:
   > *"Summarize the major land-record modernization initiatives described in this report."*
5. Inspect the synthesized response with exact page citations.

### Scenario B — Structured Tabular Data Calculations
1. In **Knowledge Hub**, upload `scripts/demo_data/state_land_statistics.csv`.
2. Navigate to **Data Imports** to review schema types and statistical summaries.
3. In the query box, ask:
   > *"Which five states have the highest digitization rates?"*
4. Inspect the computed table, methodology formula, and Recharts bar graph.

### Scenario C — GeoInsights GIS Mapping
1. Navigate to **GeoInsights GIS**.
2. Select indicator: `Cadastral Map Digitization Rate (%)`.
3. Switch between **Equal Intervals** and **Quantiles**.
4. Click any state marker (e.g. Maharashtra, Karnataka) to inspect observation details and historical records.

### Scenario D — Policy Scenario Simulation
1. Navigate to **Policy Simulator**.
2. Select baseline target (e.g., baseline value `68.5%`, `+5%` annual increment for 5 years).
3. Click **Run Policy Simulation** to inspect multi-year projections and comparison graphs.

