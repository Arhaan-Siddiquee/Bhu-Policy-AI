import logging
from pathlib import Path
from threading import BoundedSemaphore
from urllib.parse import quote, urlsplit
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, Form, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel, Field

from .core import SOURCE, current, database, required, throttle
from .ingest import ingest

router = APIRouter()
busy = BoundedSemaphore(1)
FIELDS = """SELECT id,filename,filename original_filename,file_type,octet_length(raw) file_size,title,
 description,category,source_url,workspace_id,'ready' status,NULL error_message,created_at,created_at updated_at,
 owner_id IS NULL shared, body IS NOT NULL AS is_document FROM files WHERE (owner_id=%s OR owner_id IS NULL)"""


def get_file(db, uid, fid):
    return required(db.execute(FIELDS + " AND id=%s", (uid, fid)).fetchone())


@router.get("/workspaces")
def spaces(db=Depends(database), user=Depends(current)):
    return db.execute(
        """SELECT w.*,count(f.id) file_count FROM workspaces w LEFT JOIN files f ON f.workspace_id=w.id
    WHERE w.owner_id=%s GROUP BY w.id ORDER BY is_default DESC,w.created_at""",
        (user["id"],),
    ).fetchall()


class Space(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)


@router.post("/workspaces")
def new_space(payload: Space, db=Depends(database), user=Depends(current)):
    return db.execute(
        "INSERT INTO workspaces (name,description,owner_id) VALUES(%s,%s,%s) RETURNING *",
        (payload.name, payload.description, user["id"]),
    ).fetchone()


@router.get("/files")
def files(
    search: str = "",
    category_filter: str = "",
    status_filter: str = "",
    workspace_id: UUID | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=100),
    db=Depends(database),
    user=Depends(current),
):
    sql = FIELDS
    args = [user["id"]]
    if workspace_id:
        sql += " AND workspace_id=%s"
        args.append(workspace_id)
    if search.strip():
        sql += " AND strpos(lower(concat_ws(' ',title,filename,description,body)),lower(%s))>0"
        args.append(search.strip()[:300])
    if category_filter:
        sql += " AND category=%s"
        args.append(category_filter)
    if status_filter and status_filter != "ready":
        sql += " AND false"
    rows = db.execute(sql + " ORDER BY created_at DESC", args).fetchall()
    return dict(
        items=rows[(page - 1) * page_size : page * page_size],
        total=len(rows),
        page=page,
        page_size=page_size,
    )


def save(db, uid, uploads, workspace, category, title="", description="", url=""):
    throttle(("upload", uid), 10)
    if url and (
        urlsplit(url).scheme not in ["http", "https"] or not urlsplit(url).hostname
    ):
        raise HTTPException(422, "Use a full http or https source URL.")
    if not 1 <= len(uploads) <= 5:
        raise HTTPException(422, "Upload 1–5 files at a time.")
    if not busy.acquire(blocking=False):
        raise HTTPException(429, "Another upload is being indexed. Retry shortly.")
    try:
        ws = required(
            db.execute(
                "SELECT id FROM workspaces WHERE owner_id=%s AND "
                + ("id=%s" if workspace else "is_default"),
                (uid, workspace) if workspace else (uid,),
            ).fetchone()
        )
        db.execute("SELECT id FROM accounts WHERE id=%s FOR UPDATE", (uid,))
        quota = db.execute(
            "SELECT count(*) n,COALESCE(sum(octet_length(raw)),0) size FROM files WHERE owner_id=%s",
            (uid,),
        ).fetchone()
        if quota["n"] + len(uploads) > 40:
            raise HTTPException(
                413, "Maximum 40 private files. Remove older uploads first."
            )
        result = []
        for upload in uploads:
            name = Path((upload.filename or "").replace("\\", "/")).name[:200]
            raw = upload.file.read(8 * 1024**2 + 1)
            quota["size"] += len(raw)
            if not raw or len(raw) > 8 * 1024**2 or quota["size"] > 32 * 1024**2:
                raise HTTPException(
                    413,
                    "Empty file or size limit exceeded (8 MB per file, 32 MB per account).",
                )
            fid = ingest(
                db,
                uid,
                ws["id"],
                name,
                title.strip()[:250] or name,
                raw,
                category[:80],
                description[:1500],
                url[:2048],
            )
            result.append(get_file(db, uid, fid))
        return result
    except HTTPException:
        raise
    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            409, "File already indexed. Change the title or remove the earlier copy."
        )
    except (ValueError, UnicodeError) as e:
        raise HTTPException(422, str(e)[:180])
    except Exception as e:
        logging.warning("Upload failed (%s)", type(e).__name__)
        raise HTTPException(
            422, "Unable to index this file. Verify the format and contents."
        )
    finally:
        busy.release()


@router.post("/files/upload")
def upload(
    file: UploadFile,
    workspace_id: UUID | None = Form(None),
    title: str = Form(""),
    category: str = Form("Land Records"),
    source_url: str = Form(""),
    description: str = Form(""),
    db=Depends(database),
    user=Depends(current),
):
    return save(
        db, user["id"], [file], workspace_id, category, title, description, source_url
    )[0]


@router.post("/files/upload-multiple")
def multiple(
    files: list[UploadFile],
    workspace_id: UUID | None = Form(None),
    category: str = Form("Land Records"),
    db=Depends(database),
    user=Depends(current),
):
    return save(db, user["id"], files, workspace_id, category)


@router.get("/files/{fid}")
@router.get("/files/{fid}/status")
def details(fid: UUID, db=Depends(database), user=Depends(current)):
    return get_file(db, user["id"], fid)


@router.get("/files/{fid}/preview")
def preview(fid: UUID, db=Depends(database), user=Depends(current)):
    f = get_file(db, user["id"], fid)
    data = db.execute(
        "SELECT left(body,30000) preview_text,pages page_count FROM files WHERE id=%s",
        (fid,),
    ).fetchone()
    ds = db.execute(
        "SELECT columns_json,records FROM datasets WHERE file_id=%s LIMIT 1", (fid,)
    ).fetchone()
    if ds:
        data.update(columns=ds["columns_json"], preview_rows=ds["records"][:20])
    return dict(**f, file_id=fid, **data)


@router.get("/files/{fid}/download")
def download(fid: UUID, db=Depends(database), user=Depends(current)):
    f = get_file(db, user["id"], fid)
    return Response(
        db.execute("SELECT raw FROM files WHERE id=%s", (fid,)).fetchone()["raw"],
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''"
            + quote(f["filename"])
        },
    )


@router.delete("/files/{fid}", status_code=204)
def delete(fid: UUID, db=Depends(database), user=Depends(current)):
    required(
        db.execute(
            "DELETE FROM files WHERE id=%s AND owner_id=%s RETURNING id",
            (fid, user["id"]),
        ).fetchone()
    )
    db.execute("DELETE FROM turns WHERE %s=ANY(file_ids)", (fid,))
    db.execute(
        "DELETE FROM conversations c WHERE owner_id=%s AND NOT EXISTS (SELECT 1 FROM turns t WHERE t.conversation_id=c.id)",
        (user["id"],),
    )


@router.get("/dashboard/summary")
def dashboard(db=Depends(database), user=Depends(current)):
    rows = db.execute(FIELDS + " ORDER BY created_at DESC", (user["id"],)).fetchall()
    metrics = db.execute(
        """SELECT (SELECT count(*) FROM datasets d JOIN files f ON d.file_id=f.id
     WHERE f.owner_id IS NULL OR f.owner_id=%s) total_datasets,
     (SELECT count(*) FROM workspaces WHERE owner_id=%s) active_workspaces,
     (SELECT count(*) FROM conversations WHERE owner_id=%s) total_conversations""",
        (user["id"],) * 3,
    ).fetchone()
    return dict(
        total_documents=sum(r["is_document"] for r in rows),
        total_uploads=len(rows),
        recent_uploads=rows[:5],
        **metrics,
    )


@router.get("/sources")
def sources(user=Depends(current)):
    return [
        dict(
            id="svamitva",
            name="SVAMITVA scheme · Annexure I",
            official_url=SOURCE,
            attribution="Ministry of Panchayati Raj, Press Information Bureau. Research brief and 22 selected states.",
            limitations="The number of notified villages varies by state. The rates describe scheme coverage within that group only.",
            last_reporting_period="4 August 2026",
            status="available",
            integration_method="Curated snapshot",
        ),
        dict(
            id="states",
            name="Natural Earth · Admin 1",
            official_url="https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/",
            attribution="Natural Earth, public domain. Simplified state boundaries for thematic display.",
            limitations="Approximate boundaries. Unsuitable for title, cadastral or legal decisions.",
            last_reporting_period="Static geometry",
            status="available",
            integration_method="PostGIS",
        ),
    ]


@router.get("/account/export")
def export_account(db=Depends(database), user=Depends(current)):
    """Stream a personal export without including passwords, sessions or other accounts."""
    import json
    import tempfile
    import zipfile

    from fastapi.responses import StreamingResponse
    from starlette.background import BackgroundTask

    uid = user["id"]
    throttle(("archive", uid), 2)
    # Spool to disk to avoid holding a whole account in web worker memory.
    handle = tempfile.TemporaryFile()
    try:
        with zipfile.ZipFile(
            handle, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1
        ) as archive:

            def write_json(name, data):
                archive.writestr(
                    name, json.dumps(data, default=str, ensure_ascii=False, indent=2)
                )

            manifest = db.execute(
                FIELDS + " AND owner_id=%s ORDER BY created_at", (uid, uid)
            ).fetchall()
            for f in manifest:
                # Store originals under generated IDs. Never treat a user filename as a zip path.
                original = required(
                    db.execute(
                        "SELECT raw FROM files WHERE id=%s AND owner_id=%s",
                        (f["id"], uid),
                    ).fetchone()
                )
                f["archive_path"] = f"uploads/{f['id']}.{f['file_type']}"
                archive.writestr(f["archive_path"], original["raw"])
            write_json("files.json", manifest)
            write_json("workspaces.json", spaces(db, user))
            write_json(
                "scenarios.json",
                db.execute(
                    "SELECT id,created_at,payload FROM scenarios WHERE owner_id=%s ORDER BY created_at",
                    (uid,),
                ).fetchall(),
            )
            with db.cursor(name="personal_history") as cur:
                cur.execute(
                    """SELECT c.id AS thread,c.title,t.question,t.result,t.created_at
                FROM conversations c JOIN turns t ON c.id=t.conversation_id
                WHERE c.owner_id=%s ORDER BY t.created_at""",
                    (uid,),
                )
                cur.itersize = 10
                with archive.open("research.jsonl", "w") as history:
                    for row in cur:
                        history.write(
                            (
                                json.dumps(row, default=str, ensure_ascii=False) + "\n"
                            ).encode()
                        )
        handle.seek(0)
        return StreamingResponse(
            iter(lambda: handle.read(65536), b""),
            media_type="application/zip",
            headers={
                "Content-Disposition": "attachment; filename=bhupolicy-research.zip"
            },
            background=BackgroundTask(handle.close),
        )
    except Exception:
        handle.close()
        raise
