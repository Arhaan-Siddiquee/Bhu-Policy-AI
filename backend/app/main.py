import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import ai, analytics, core, ingest, library, policy, research


@asynccontextmanager
async def lifespan(app):
    ai.embed(["startup"])
    if not ai.OLLAMA:
        ai.model()
    if os.getenv("BHU_CUTOVER") in {"freeze", "copy"}:
        from .transfer import run

        run(os.environ["BHU_CUTOVER"])
    with core.connect() as db:
        if os.getenv("BHU_SCHEMA_MANAGED") == "true":
            db.execute("SELECT id FROM accounts LIMIT 1")
            if not db.execute("SELECT 1 FROM regions LIMIT 1").fetchone():
                raise RuntimeError("Missing reference data in managed database")
        else:
            db.execute("SELECT pg_advisory_xact_lock(5519304)")
            db.execute((core.ROOT / "app/schema.sql").read_text())
            ingest.seed(db)
    yield
    if not ai.OLLAMA:
        ai.model().close()
        ai.model.cache_clear()


app = FastAPI(
    title="BhuPolicy AI", version="2.0", lifespan=lifespan, docs_url="/api/docs"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def limits(request: Request, call_next):
    if (
        os.getenv("BHU_CUTOVER") in {"freeze", "copy"}
        and request.url.path.startswith("/api/")
        and request.url.path not in {"/api/live", "/api/health"}
    ):
        return JSONResponse(
            {"detail": "Database maintenance. Please retry shortly."},
            503,
            headers={"Retry-After": "45"},
        )
    if int(request.headers.get("content-length", "0")) > 42 * 1024**2:
        return JSONResponse({"detail": "Request too large"}, 413)
    res = await call_next(request)
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["X-Frame-Options"] = "DENY"
    if request.url.path.startswith("/api/"):
        res.headers["Cache-Control"] = "no-store"
    return res


for m in (core, library, research, analytics, policy):
    app.include_router(m.router, prefix="/api")


@app.get("/api/live")
def live():
    return {"status": "running"}


@app.get("/api/health")
def health():
    with core.connect() as db:
        row = db.execute("""SELECT postgis_version() postgis,(SELECT extversion FROM pg_extension WHERE extname='vector') pgvector,
        (SELECT count(*) FROM regions) states,(SELECT count(*) FROM observations) observations""").fetchone()
    ready = True
    if ai.OLLAMA:
        import httpx

        try:
            ready = any(
                m["name"] == ai.MODEL
                for m in httpx.get(ai.OLLAMA + "/api/tags", timeout=3).json()["models"]
            )
        except Exception:
            ready = False
    return dict(
        status="healthy" if ready else "degraded",
        database="connected",
        storage="neon"
        if ".neon.tech" in os.environ["DATABASE_URL"].split("@")[-1]
        else "postgres",
        maintenance=os.getenv("BHU_CUTOVER") in {"freeze", "copy"},
        language_model=ai.MODEL,
        model_ready=ready,
        embeddings="all-MiniLM-L6-v2 · 384",
        **row,
    )


@app.get("/api/admin")
def admin(user=Depends(core.current), db=Depends(core.database)):
    if user["role"] != "admin":
        raise HTTPException(403, "Administrator access required.")
    return db.execute("""SELECT (SELECT count(*) FROM accounts) accounts,(SELECT count(*) FROM files) files,
      (SELECT count(*) FROM passages) passages,(SELECT count(*) FROM turns) questions""").fetchone()


static = core.ROOT / "public"
if static.exists():
    app.mount("/", StaticFiles(directory=static, html=True), name="web")
