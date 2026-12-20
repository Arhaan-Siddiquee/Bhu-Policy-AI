"""Parse in memory and persist originals, tables and page-level evidence atomically."""

import csv
import io
import json
import math
import re
import zipfile
from pathlib import Path

from psycopg.types.json import Jsonb

from . import ai
from .core import DATA, SOURCE


def clean(v):
    if v is None or v == "":
        return None
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)[:2000]
    if isinstance(v, (float, int)):
        return v if math.isfinite(v) else None
    s = str(v).strip().replace("\0", "")
    if re.fullmatch(r"[+-]?(?:0|[1-9]\d*)(?:\.\d+)?", s) and len(s) < 16:
        return float(s) if "." in s else int(s)
    return s or None


def table(rows):
    rows = iter(rows)
    cols = [str(c or "").strip() for c in next(rows, [])]
    if not cols or len(cols) > 100 or len(set(cols)) != len(cols) or not all(cols):
        raise ValueError("Use 1–100 distinct, nonempty column headings.")
    records = []
    for row in rows:
        if not row:
            continue
        if len(row) != len(cols):
            raise ValueError("Row length differs from the header.")
        record = dict(zip(cols, map(clean, row)))
        if any(v is not None for v in record.values()):
            records.append(record)
        if len(records) > 10000 or len(records) * len(cols) > 100000:
            raise ValueError("Table exceeds 10,000 rows or 100,000 cells.")
    if not records:
        raise ValueError("No data rows found.")
    return cols, records


def parse(raw, ext):
    pages, tables = [], []
    stream = io.BytesIO(raw)
    if ext in ("docx", "xlsx", "zip"):
        with zipfile.ZipFile(stream) as z:
            if sum(i.file_size for i in z.infolist()) > 24 * 1024**2:
                raise ValueError("Expanded archive exceeds 24 MB.")
        stream.seek(0)
    if ext in ("txt", "md"):
        pages = [(None, raw.decode("utf-8-sig"))]
    elif ext == "pdf":
        import fitz

        with fitz.open(stream=raw, filetype="pdf") as pdf:
            if len(pdf) > 250:
                raise ValueError("Maximum 250 pages per PDF.")
            pages = [(i + 1, p.get_text(sort=True)) for i, p in enumerate(pdf)]
    elif ext == "docx":
        from docx import Document

        doc = Document(stream)
        pages = [
            (
                None,
                "\n".join(
                    [p.text for p in doc.paragraphs]
                    + [
                        " | ".join(c.text for c in r.cells)
                        for t in doc.tables
                        for r in t.rows
                    ]
                ),
            )
        ]
    elif ext == "csv":
        tables = [(None, *table(csv.reader(io.StringIO(raw.decode("utf-8-sig")))))]
    elif ext == "xlsx":
        import openpyxl

        book = openpyxl.load_workbook(
            stream, read_only=True, data_only=True, keep_links=False
        )
        for sheet in book:
            if (
                sheet.max_row == 1
                and sheet.max_column == 1
                and sheet["A1"].value is None
            ):
                continue
            tables.append((sheet.title, *table(sheet.values)))
        book.close()
    elif ext == "xls":
        import xlrd

        for sh in xlrd.open_workbook(file_contents=raw).sheets():
            if sh.nrows:
                tables.append(
                    (sh.name, *table(sh.row_values(i) for i in range(sh.nrows)))
                )
    elif ext in ("json", "geojson", "zip"):
        if ext == "zip":
            import shapefile

            with zipfile.ZipFile(stream) as z:
                dbf = next(n for n in z.namelist() if n.lower().endswith(".dbf"))
                with shapefile.Reader(dbf=io.BytesIO(z.read(dbf))) as shp:
                    data = [r.as_dict() for r in shp.iterRecords()]
        else:
            data = json.loads(raw)
        if isinstance(data, dict) and data.get("type") == "FeatureCollection":
            data = [
                {
                    **(f.get("properties") or {}),
                    "Geometry type": (f.get("geometry") or {}).get("type"),
                }
                for f in data["features"]
            ]
        if isinstance(data, list) and data and all(isinstance(d, dict) for d in data):
            cols = list(dict.fromkeys(k for d in data for k in d))
            rows = ([d.get(c) for c in cols] for d in data)
            from itertools import chain

            tables = [(None, *table(chain([cols], rows)))]
        else:
            pages = [(None, json.dumps(data, ensure_ascii=False, indent=2))]
    else:
        raise ValueError("Unsupported file type.")
    pages = [(i, t.replace("\0", "").strip()) for i, t in pages]
    if not tables and not any(t for _, t in pages):
        raise ValueError("No readable text. Run OCR on scanned pages before upload.")
    if (
        sum(len(t) for _, t in pages) > 500000
        or sum(len(rows) * len(cols) for _, cols, rows in tables) > 100000
    ):
        raise ValueError("Split the document or spreadsheet into smaller files.")
    return pages, tables


def ingest(db, owner, workspace, name, title, raw, category, description="", url=""):
    ext = Path(name).suffix[1:].lower()
    pages, tables = parse(raw, ext)
    body = "\n".join(t for _, t in pages) if pages else None
    fid = db.execute(
        """INSERT INTO files(owner_id,workspace_id,filename,title,category,description,source_url,file_type,raw,body,pages)
     VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (
            owner,
            workspace,
            name,
            title,
            category,
            description,
            url,
            ext,
            raw,
            body,
            len(pages) if ext == "pdf" else None,
        ),
    ).fetchone()["id"]
    if pages:
        ai.index(db, fid, pages)
    for sheet, cols, rows in tables:
        db.execute(
            "INSERT INTO datasets(file_id,name,sheet_name,columns_json,records) VALUES(%s,%s,%s,%s,%s)",
            (
                fid,
                title + (" / " + sheet if sheet else ""),
                sheet,
                Jsonb(cols),
                Jsonb(rows),
            ),
        )
    return fid


def seed(db):
    if db.execute("SELECT 1 FROM files WHERE owner_id IS NULL LIMIT 1").fetchone():
        return
    for ext, label in [
        ("csv", "SVAMITVA · 22 states"),
        ("txt", "SVAMITVA · research brief"),
    ]:
        name = "svamitva." + ext
        ingest(
            db,
            None,
            None,
            name,
            label,
            (DATA / name).read_bytes(),
            "Land Records",
            "PIB, 4 August 2026. Selected figures and research summary.",
            SOURCE,
        )
    shapes = json.loads((DATA / "states.json").read_text())
    for row in csv.DictReader((DATA / "svamitva.csv").read_text().splitlines()):
        item = shapes[row["State"]]
        db.execute(
            "INSERT INTO regions VALUES(%s,%s,ST_SetSRID(ST_GeomFromGeoJSON(%s),4326))",
            (item["code"], row["State"], json.dumps(item["geometry"])),
        )
        for metric, key in [("drone", "Drone surveys"), ("card", "Card villages")]:
            percent = round(100 * int(row[key]) / int(row["Notified villages"]), 2)
            db.execute(
                "INSERT INTO observations VALUES(%s,%s,'2026',%s)",
                (item["code"], metric, percent),
            )
