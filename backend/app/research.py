import time
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from psycopg.types.json import Jsonb
from pydantic import Field

from . import ai, analytics
from .core import current, database, required, throttle

router = APIRouter(prefix="/research")


class Ask(analytics.Question):
    file_ids: list[UUID] = Field(default_factory=list, max_length=50)
    dataset_ids: list[UUID] = Field(default_factory=list, max_length=15)
    workspace_id: UUID | None = None
    conversation_id: UUID | None = None
    analysis_scope: Literal[
        "selected_files",
        "single_file",
        "compare_documents",
        "combined",
        "workspace",
        "dataset",
        "compare_datasets",
    ] = "selected_files"


@router.post("/ask")
def ask(p: Ask, db=Depends(database), user=Depends(current)):
    start = time.monotonic()
    uid = user["id"]
    throttle(("research", uid), 15)
    ids = set(p.file_ids)
    for did in p.dataset_ids:
        ids.add(
            required(
                db.execute(
                    "SELECT d.file_id" + analytics.JOIN + " AND d.id=%s", (uid, did)
                ).fetchone()
            )["file_id"]
        )
    if p.analysis_scope == "workspace":
        if p.workspace_id:
            required(
                db.execute(
                    "SELECT id FROM workspaces WHERE id=%s AND owner_id=%s",
                    (p.workspace_id, uid),
                ).fetchone()
            )
            rows = db.execute(
                "SELECT id FROM files WHERE owner_id=%s AND workspace_id=%s",
                (uid, p.workspace_id),
            )
        else:
            rows = db.execute(
                "SELECT id FROM files WHERE owner_id=%s OR owner_id IS NULL", (uid,)
            )
        ids = {r["id"] for r in rows}
    if not ids:
        raise HTTPException(
            422,
            "This workspace is empty."
            if p.analysis_scope == "workspace"
            else "Select evidence first.",
        )
    ids = list(ids)
    visible = db.execute(
        "SELECT id FROM files WHERE (owner_id=%s OR owner_id IS NULL) AND id=ANY(%s) FOR SHARE",
        (uid, ids),
    ).fetchall()
    if len(visible) != len(ids):
        raise HTTPException(404, "A selected source is unavailable.")
    cid = p.conversation_id
    if cid:
        required(
            db.execute(
                "UPDATE conversations SET updated_at=now() WHERE id=%s AND owner_id=%s RETURNING id",
                (cid, uid),
            ).fetchone()
        )
    else:
        cid = db.execute(
            "INSERT INTO conversations(owner_id,title) VALUES(%s,%s) RETURNING id",
            (uid, p.question[:70]),
        ).fetchone()["id"]
    data_only = p.analysis_scope in ("dataset", "compare_datasets")
    cites = [] if data_only else ai.retrieve(db, uid, ids, p.question)
    retrieved = len(cites)
    tables, charts, calc, answers = [], [], [], []
    dsids = db.execute(
        "SELECT d.id" + analytics.JOIN + " AND d.file_id=ANY(%s) ORDER BY d.name",
        (uid, ids),
    ).fetchall()
    if data_only and not dsids:
        raise HTTPException(422, "Select a table for data analysis.")
    for row in dsids:
        if p.dataset_ids and row["id"] not in p.dataset_ids:
            continue
        ds = analytics.fetch(db, uid, row["id"])
        try:
            out = analytics.analyse(ds, p.question)
        except HTTPException as e:
            if data_only or (
                p.analysis_scope == "selected_files"
                and not cites
                and len(dsids) == len(ids)
            ):
                answers.append(ds["name"] + " — " + e.detail)
            continue
        cites.append(
            dict(
                id=str(uuid4()),
                document_title=ds["name"],
                citation_text=out["calculation_method"],
                citation_type="dataset",
                page_number=None,
                source_url=ds["source_url"],
                relevance_score=1,
            )
        )
        answers.append(f"{ds['name']} [{len(cites)}]\n{out['answer']}")
        tables.append(dict(title=ds["name"], data=out["result_table"]))
        charts.append(dict(title=ds["name"], type="bar", data=out["chart_data"]))
        calc.append(dict(method=out["calculation_method"], columns=out["columns_used"]))
    mid = time.monotonic()
    answer, engine = ai.generate(p.question, cites[:retrieved])
    if answer:
        answers.insert(0, answer)
    elif calc:
        engine = "Deterministic calculation"
    result = dict(
        conversation_id=str(cid),
        answer="\n\n".join(answers)
        or "The selected sources do not adequately support an answer. Try a more specific question or upload relevant evidence.",
        citations=cites,
        tables=tables,
        charts=charts,
        calculations=calc,
        metadata=dict(
            retrieval_time_ms=round((mid - start) * 1000),
            generation_time_ms=round((time.monotonic() - mid) * 1000),
            total_chunks_retrieved=retrieved,
            analysis_type=p.analysis_scope,
            workspace_id=str(p.workspace_id)
            if p.workspace_id and p.analysis_scope == "workspace"
            else None,
            generator_status=engine,
        ),
    )
    db.execute(
        "INSERT INTO turns(conversation_id,question,result,file_ids) VALUES(%s,%s,%s,%s)",
        (cid, p.question, Jsonb(result), ids),
    )
    return result


@router.get("/conversations")
def history(db=Depends(database), user=Depends(current)):
    return db.execute(
        "SELECT id,title,created_at FROM conversations WHERE owner_id=%s ORDER BY updated_at DESC LIMIT 30",
        (user["id"],),
    ).fetchall()


@router.get("/conversations/{cid}")
def conversation(cid: UUID, db=Depends(database), user=Depends(current)):
    row = required(
        db.execute(
            "SELECT id,title,created_at FROM conversations WHERE id=%s AND owner_id=%s",
            (cid, user["id"]),
        ).fetchone()
    )
    row["turns"] = db.execute(
        "SELECT id,question,file_ids,result AS response FROM turns WHERE conversation_id=%s ORDER BY created_at",
        (cid,),
    ).fetchall()
    return row
