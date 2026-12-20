"""Bounded deterministic calculations over named columns. No generated SQL."""

import csv
import io
import re
import statistics
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from .core import current, database, required
from .ai import MEASURE_GROUPS, terms

router = APIRouter(prefix="/datasets")
FIELDS = """SELECT d.id,d.name,d.sheet_name,f.description,f.file_type,f.created_at,f.source_url,
 jsonb_array_length(records) row_count,jsonb_array_length(columns_json) column_count,'ready' status"""
JOIN = " FROM datasets d JOIN files f ON f.id=d.file_id WHERE (f.owner_id=%s OR f.owner_id IS NULL)"


def fetch(db, uid, did):
    return required(
        db.execute(
            FIELDS + ",d.records,d.columns_json" + JOIN + " AND d.id=%s", (uid, did)
        ).fetchone()
    )


def profile(cols, rows):
    for c in cols:
        vals = [r[c] for r in rows if r[c] is not None]
        numeric = bool(vals) and all(type(v) in (int, float) for v in vals)
        yield dict(
            name=c,
            data_type="numeric" if numeric else "text",
            is_numeric=numeric,
            is_date=False,
            null_count=len(rows) - len(vals),
            distinct_count=len(set(vals)),
            min_value=min(vals) if numeric else None,
            max_value=max(vals) if numeric else None,
            mean_value=round(statistics.mean(vals), 4) if numeric else None,
        )


def analyse(ds, q):
    rows = ds["records"]
    cols = ds["columns_json"]
    nums = [p["name"] for p in profile(cols, rows) if p["is_numeric"]]
    label = next((c for c in cols if c not in nums), None)
    q = q.lower()

    def words(s):
        return set(re.findall(r"\w+", s.lower().replace("_", " ")))

    if not nums:
        raise HTTPException(422, "No numeric column in this table.")

    def match(c):
        return (words(c) <= words(q), len(words(c) & words(q)))

    metric = max(nums, key=match)
    # A heading can overlap the subject without measuring what was asked.
    # "Drone surveys" counts surveys, while "survey cost" asks for money.
    query_terms, column_terms = terms(q), terms(metric)
    if any(
        group & query_terms and not group & column_terms for group in MEASURE_GROUPS
    ):
        raise HTTPException(422, "The requested measure is not in this table.")
    # A request for a different measure must not silently aggregate the
    # only numeric column, e.g. "Total loans" on a parcels sheet.
    operators = set(
        "average sum total count mean median highest lowest top bottom max min "
        "summary maximum minimum most least largest smallest first".split()
    )
    if sum(match(c) == match(metric) for c in nums) > 1 or (
        not words(metric) & words(q)
        and (
            not words(q) & operators
            or words(q)
            - operators
            - set("the of all values rows show me please".split())
            - set(re.findall(r"\d+", q))
        )
    ):
        raise HTTPException(
            422, "Name a column, for example “Top 5 by " + nums[0] + "”."
        )
    filters = []
    matched = []
    if label:
        matched = [
            r
            for r in rows
            if r[label] is not None
            and re.search(r"(?<!\w)" + re.escape(str(r[label]).lower()) + r"(?!\w)", q)
        ]
    # Preserve explicit row restrictions. An absent state must not turn
    # into a table-wide total or a preview of the first five states.
    for part in re.finditer(r"\b(?:in|for|from)\s+(?:the\s+)?([\w-]+)", q):
        key = part[1]
        if key in {
            "all",
            "each",
            "every",
            "this",
            "my",
            "our",
            "these",
            "both",
            "total",
            "descending",
            "ascending",
        } | words(metric):
            continue
        if not any(key in words(str(r[label])) for r in matched):
            raise HTTPException(422, "No matching row for this selection.")
    if matched:
        rows = matched
        filters = [str(r[label]) for r in rows[:20]]
    data = [
        (str(r[label]) if label else str(i + 1), r[metric])
        for i, r in enumerate(rows)
        if r[metric] is not None
    ]
    if not data:
        raise HTTPException(422, "No values for that selection.")
    limit = re.search(r"\b(?:top|bottom|first)\s*(\d{1,4})", q)
    n = min(50, max(1, int(limit[1]))) if limit else 5
    low = bool(words(q) & {"lowest", "bottom", "minimum", "smallest", "least", "min"})
    ranked = low or bool(
        words(q) & {"top", "highest", "most", "max", "maximum", "largest"}
    )
    agg = next(
        (
            a
            for a in ("average", "mean", "median", "sum", "count", "total")
            if a in words(q.replace(metric.lower(), ""))
        ),
        None,
    )
    if agg and not ranked:
        func = {
            "average": statistics.mean,
            "mean": statistics.mean,
            "median": statistics.median,
            "sum": sum,
            "total": sum,
            "count": len,
        }[agg]
        method = f"{agg.title()} of {metric} over {len(data)} non-null rows"
        data = [(agg, round(func([v for _, v in data]), 4))]
    else:
        if ranked:
            data.sort(key=lambda r: r[1], reverse=not low)
        method = (
            "Lowest" if low else "Highest" if ranked else "First"
        ) + f" {min(n, len(data))} of {len(data)} non-null rows by {metric}"
        data = data[:n]
    if filters:
        method += " · " + ", ".join(filters)
    return dict(
        answer=method + " — " + ", ".join(f"{k} = {v}" for k, v in data[:5]),
        calculation_method=method,
        columns_used=[label, metric] if label else [metric],
        filters_applied=filters,
        result_table=[
            {label if label and not (agg and not ranked) else "Item": k, metric: v}
            for k, v in data
        ],
        chart_data=[dict(name=k, value=v) for k, v in data],
        chart_type="bar",
    )


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=500, pattern=r"\S")


@router.get("")
def datasets(db=Depends(database), user=Depends(current)):
    return db.execute(
        FIELDS + JOIN + " ORDER BY f.created_at DESC", (user["id"],)
    ).fetchall()


@router.get("/{did}/profile")
def describe(did: UUID, db=Depends(database), user=Depends(current)):
    ds = fetch(db, user["id"], did)
    rows = ds.pop("records")
    return dict(
        dataset=ds,
        columns=list(profile(ds.pop("columns_json"), rows)),
        sample_rows=rows[:20],
    )


@router.get("/{did}/preview")
def preview(
    did: UUID,
    limit: int = Query(20, ge=1, le=100),
    db=Depends(database),
    user=Depends(current),
):
    return fetch(db, user["id"], did)["records"][:limit]


@router.post("/{did}/analyse")
def calculate(
    did: UUID, payload: Question, db=Depends(database), user=Depends(current)
):
    return analyse(fetch(db, user["id"], did), payload.question)


@router.get("/{did}/export")
def export(did: UUID, format: str = "csv", db=Depends(database), user=Depends(current)):
    ds = fetch(db, user["id"], did)

    def safe(v):
        return (
            "'" + v
            if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
            else v
        )

    cols = ds["columns_json"]
    if format == "xlsx":
        from openpyxl import Workbook

        buf = io.BytesIO()
        book = Workbook(write_only=True)
        put = book.create_sheet().append
    else:
        buf = io.StringIO()
        put = csv.writer(buf).writerow
    put(list(map(safe, cols)))
    for r in ds["records"]:
        put([safe(r[c]) for c in cols])
    if format == "xlsx":
        book.save(buf)
    return Response(
        buf.getvalue(),
        media_type="text/csv"
        if format != "xlsx"
        else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
