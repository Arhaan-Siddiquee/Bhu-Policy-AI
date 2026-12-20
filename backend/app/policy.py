from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from .core import SOURCE, current, database, required

router = APIRouter()
INDICATORS = {
    "card": "Villages with property cards prepared",
    "drone": "Villages surveyed by drone",
}


@router.get("/geo/regions")
def regions(db=Depends(database), user=Depends(current)):
    return db.execute(
        "SELECT code id,code,name,'state' AS level,NULL parent_id FROM regions ORDER BY name"
    ).fetchall()


@router.get("/geo/indicators")
def indicators(user=Depends(current)):
    return [
        dict(id=k, name=v, unit="%", category="SVAMITVA") for k, v in INDICATORS.items()
    ]


@router.get("/geo/observations")
@router.get("/geo/comparisons")
def observations(
    indicator_id: str,
    period: str = "2026",
    area_id: str = "",
    area_ids: str = "",
    db=Depends(database),
    user=Depends(current),
):
    rows = db.execute(
        """SELECT region area_id,indicator indicator_id,period reporting_period,
           period::int reporting_year,value FROM observations WHERE indicator=%s AND period=%s""",
        (indicator_id, period),
    )
    return [
        dict(r, source=SOURCE)
        for r in rows
        if (not area_id or r["area_id"] == area_id)
        and (not area_ids or r["area_id"] in area_ids.split(","))
    ]


@router.get("/geo/map")
def geo(
    indicator_id: str = "card",
    reporting_period: str = "2026",
    classification: Literal["quantiles", "equal_intervals"] = "equal_intervals",
    db=Depends(database),
    user=Depends(current),
):
    rows = db.execute(
        """SELECT r.code,r.name,o.value,ST_AsGeoJSON(r.geom)::json geometry FROM regions r
      JOIN observations o ON o.region=r.code WHERE indicator=%s AND period=%s ORDER BY o.value DESC,r.name""",
        (indicator_id, reporting_period),
    ).fetchall()
    if not rows:
        raise HTTPException(404, "No observations for this period.")
    vals = sorted(r["value"] for r in rows)
    breaks = [
        vals[round((len(vals) - 1) * i / 5)]
        if classification == "quantiles"
        else vals[0] + (vals[-1] - vals[0]) * i / 5
        for i in range(6)
    ]
    features = [
        dict(
            type="Feature",
            geometry=r.pop("geometry"),
            properties=dict(**r, level="state", area_id=r["code"]),
        )
        for r in rows
    ]
    return dict(
        type="FeatureCollection",
        period=reporting_period,
        features=features,
        breaks=breaks,
        classification_method=classification,
        source=SOURCE,
    )


class Scenario(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    area_id: str
    indicator_id: str
    baseline_period: str = Field(default="2026", pattern=r"^\d{4}$")
    baseline_value: float | None = Field(default=None, ge=0, le=100)
    annual_increment: float = Field(ge=-100, le=100)
    num_periods: int = Field(ge=1, le=20)
    upper_bound: float = Field(default=100, gt=0, le=100)
    formula_type: Literal["absolute_increase", "percentage_increase", "compound_growth"]


def project(p, b):
    inc = p.annual_increment
    rate = inc / 100
    formula, calculate = {
        "absolute_increase": ("B + N × t", lambda t: b + inc * t),
        "percentage_increase": ("B × (1 + N/100 × t)", lambda t: b * (1 + rate * t)),
        "compound_growth": ("B × (1 + N/100)^t", lambda t: b * (1 + rate) ** t),
    }[p.formula_type]
    results = []
    for t in range(1, p.num_periods + 1):
        v = round(max(0, min(p.upper_bound, calculate(t))), 2)
        results.append(
            dict(
                period=t,
                year=str(int(p.baseline_period) + t),
                value=v,
                absolute_change=round(v - b, 2),
                percentage_change=round(100 * (v - b) / b, 2) if b else None,
            )
        )
    return dict(
        **p.model_dump(exclude={"baseline_value"}),
        baseline_value=b,
        results=results,
        formula=formula,
    )


@router.post("/scenarios")
def simulate(p: Scenario, db=Depends(database), user=Depends(current)):
    row = required(
        db.execute(
            """SELECT name,value FROM observations JOIN regions ON region=code
       WHERE code=%s AND indicator=%s AND period=%s""",
            (p.area_id, p.indicator_id, p.baseline_period),
        ).fetchone()
    )
    b = p.baseline_value if p.baseline_value is not None else row["value"]
    if b > p.upper_bound:
        raise HTTPException(422, "Set the cap at or above the starting value.")
    payload = dict(
        **project(p, b),
        area_name=row["name"],
        indicator_name=INDICATORS[p.indicator_id],
        observed=row["value"],
    )
    info = db.execute(
        "INSERT INTO scenarios(owner_id,payload) VALUES(%s,%s) RETURNING id,created_at",
        (user["id"], Jsonb(payload)),
    ).fetchone()
    return {**info, **payload}


@router.get("/scenarios")
def saved(db=Depends(database), user=Depends(current)):
    return [
        dict(id=r["id"], created_at=r["created_at"], **r["payload"])
        for r in db.execute(
            "SELECT * FROM scenarios WHERE owner_id=%s ORDER BY created_at DESC LIMIT 100",
            (user["id"],),
        )
    ]


@router.get("/scenarios/{sid}")
def detail(sid: UUID, db=Depends(database), user=Depends(current)):
    r = required(
        db.execute(
            "SELECT * FROM scenarios WHERE owner_id=%s AND id=%s", (user["id"], sid)
        ).fetchone()
    )
    return dict(id=r["id"], created_at=r["created_at"], **r["payload"])


class Comparison(BaseModel):
    ids: list[UUID] = Field(min_length=2, max_length=5)


@router.post("/scenarios/compare")
def compare(p: Comparison, db=Depends(database), user=Depends(current)):
    return [detail(s, db, user) for s in p.ids]
