"""Run on a disposable local PostgreSQL database, with real weights. No external API."""

import io
import os
import uuid
from urllib.parse import urlsplit

import fitz
import pytest
from app.core import connect
from app.ingest import parse
from app.main import app
from app.policy import Scenario, project
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    assert urlsplit(os.environ["DATABASE_URL"]).hostname in (
        "localhost",
        "127.0.0.1",
        "db",
    ), "Use a local test database"
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def users(client):
    accounts = []
    for _ in range(2):
        data = dict(
            email=f"{uuid.uuid4()}@example.com",
            password=uuid.uuid4().hex,
            full_name="Integration test",
        )
        r = client.post("/api/auth/register", json=data)
        assert r.status_code == 201
        assert r.json()["user"]["role"] == "researcher"
        accounts.append(
            (
                r.json()["user"]["id"],
                data,
                {"Authorization": "Bearer " + r.json()["access_token"]},
            )
        )
    yield accounts
    with connect() as db:
        for uid, _, _ in accounts:
            db.execute("DELETE FROM accounts WHERE id=%s", (uid,))


def test_auth(client, users):
    _, data, h = users[0]
    assert client.get("/api/admin", headers=h).status_code == 403
    assert client.get("/api/files").status_code == 401
    assert (
        client.post("/api/auth/register", json={**data, "role": "admin"}).status_code
        == 422
    )
    login = client.post(
        "/api/auth/login", json={k: data[k] for k in ["email", "password"]}
    ).json()
    alt = {"Authorization": "Bearer " + login["access_token"]}
    assert client.post("/api/auth/logout", headers=alt).status_code == 200
    assert client.get("/api/auth/me", headers=alt).status_code == 401


def test_pdf_and_access(client, users):
    h, other = [u[2] for u in users]
    with fitz.open() as doc:
        doc.new_page().insert_text((30, 30), "Survey manual")
        doc.new_page().insert_text(
            (30, 30), "The cadastral survey covers 427 villages in the river basin."
        )
        raw = doc.tobytes()
    res = client.post("/api/files/upload", headers=h, files={"file": ("map.pdf", raw)})
    assert res.status_code == 200, res.text
    fid = res.json()["id"]
    path = "/api/files/" + fid
    assert client.get(path + "/download", headers=h).content == raw
    assert client.get(path + "/preview", headers=h).json()["page_count"] == 2
    assert client.get("/api/files?search=river", headers=h).json()["total"] == 1
    assert client.get("/api/files?search=river", headers=other).json()["total"] == 0
    assert client.get(path + "/download", headers=other).status_code == 404
    payload = dict(
        question="How many villages does the cadastral survey cover?", file_ids=[fid]
    )
    assert (
        client.post("/api/research/ask", headers=other, json=payload).status_code == 404
    )
    r = client.post("/api/research/ask", headers=h, json=payload).json()
    assert "427" in r["answer"] and r["citations"][0]["page_number"] == 2
    assert "extractive" in r["metadata"]["generator_status"]
    thread = "/api/research/conversations/" + r["conversation_id"]
    assert client.get(thread, headers=h).json()["turns"][0]["response"] == r
    assert client.get(thread, headers=other).status_code == 404
    assert client.delete(path, headers=other).status_code == 404
    assert client.delete(path, headers=h).status_code == 204
    assert client.get(thread, headers=h).status_code == 404


def test_rag(client, users):
    h = users[0][2]
    files = client.get("/api/files", headers=h).json()["items"]
    fid = next(f["id"] for f in files if f["shared"] and f["is_document"])
    assert client.delete("/api/files/" + fid, headers=h).status_code == 404
    for q, answer in [
        ("What is the main objective of SVAMITVA?", "Record of Rights"),
        ("How many loans were issued?", "11,147"),
        ("Which technology is used for mapping?", "drone"),
    ]:
        r = client.post(
            "/api/research/ask", headers=h, json=dict(question=q, file_ids=[fid])
        ).json()
        print(q, r["answer"], r["metadata"])
        assert answer in r["answer"] and "[1]" in r["answer"] and r["citations"]
        assert "extractive" in r["metadata"]["generator_status"]
    for q in (
        "What is the capital of France?",
        "What is the SVAMITVA lunar mission budget?",
    ):
        r = client.post(
            "/api/research/ask", headers=h, json=dict(question=q, file_ids=[fid])
        ).json()
        assert not r["citations"] and "do not adequately" in r["answer"]


def test_batch(client, users):
    h, other = [u[2] for u in users]
    pair = [
        ("files", ("report.txt", b"Property records are checked on Fridays.")),
        ("files", ("counts.csv", b"State,Parcels\nAlpha,10\nBeta,20")),
    ]
    assert (
        client.post(
            "/api/files/upload-multiple",
            headers=h,
            files=pair + [("files", ("bad.exe", b"X"))],
        ).status_code
        == 422
    )
    assert client.get("/api/files?search=Fridays", headers=h).json()["total"] == 0
    files = client.post("/api/files/upload-multiple", headers=h, files=pair).json()
    assert len(files) == 2
    ds = client.get("/api/datasets", headers=h).json()[0]
    p = "/api/datasets/" + ds["id"]
    assert (
        client.get(p + "/profile", headers=h).json()["columns"][1]["mean_value"] == 15
    )
    assert client.get(p + "/export", headers=other).status_code == 404
    assert b"Beta,20" in client.get(p + "/export", headers=h).content
    assert (
        client.post(
            p + "/analyse", headers=h, json={"question": "Total Parcels"}
        ).json()["chart_data"][0]["value"]
        == 30
    )
    r = client.post(
        "/api/research/ask",
        headers=h,
        json=dict(
            question="Top 1 by Parcels",
            analysis_scope="dataset",
            file_ids=[files[1]["id"]],
        ),
    ).json()
    assert r["charts"][0]["data"] == [{"name": "Beta", "value": 20}]


def test_geo(client, users):
    h, other = [u[2] for u in users]
    for kind in ("equal_intervals", "quantiles"):
        r = client.get(
            "/api/geo/map?indicator_id=card&classification=" + kind, headers=h
        ).json()
        assert len(r["features"]) == 22 and len(r["breaks"]) == 6
        props = next(
            f["properties"]
            for f in r["features"]
            if f["properties"]["name"] == "Gujarat"
        )
        assert props["value"] == round(11624 / 14951 * 100, 2)
    ids = []
    for rate in [2, 5]:
        payload = dict(
            name="Run",
            area_id=props["area_id"],
            indicator_id="card",
            annual_increment=rate,
            formula_type="absolute_increase",
            num_periods=5,
        )
        row = client.post("/api/scenarios", headers=h, json=payload).json()
        assert row["baseline_value"] == props["value"]
        assert row["results"][4]["value"] == min(100, props["value"] + rate * 5)
        ids.append(row["id"])
    assert (
        len(client.post("/api/scenarios/compare", headers=h, json={"ids": ids}).json())
        == 2
    )
    assert (
        client.post(
            "/api/scenarios/compare", headers=other, json={"ids": ids}
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    "formula,end",
    [("absolute_increase", 70), ("percentage_increase", 60), ("compound_growth", 60.5)],
)
def test_projection(formula, end):
    p = Scenario(
        name="Case",
        area_id="x",
        indicator_id="card",
        annual_increment=10,
        num_periods=2,
        formula_type=formula,
    )
    assert project(p, 50)["results"][-1]["value"] == end


def test_office():
    from docx import Document
    from openpyxl import Workbook

    d = Document()
    d.add_paragraph("Property records")
    raw = io.BytesIO()
    d.save(raw)
    assert "Property records" in parse(raw.getvalue(), "docx")[0][0][1]
    book = Workbook()
    book.active.append(["State", "Count"])
    book.active.append(["A", 3])
    raw = io.BytesIO()
    book.save(raw)
    assert parse(raw.getvalue(), "xlsx")[1][0][2][0]["Count"] == 3


def test_personal_archive(client, users):
    import json
    import zipfile

    h, other = [u[2] for u in users]
    assert client.get("/api/account/export").status_code == 401
    original = b"An archived record of 29 cadastral parcels."
    res = client.post(
        "/api/files/upload", headers=h, files={"file": ("private.txt", original)}
    )
    assert res.status_code == 200
    for headers, expected in [(h, True), (other, False)]:
        response = client.get("/api/account/export", headers=headers)
        with zipfile.ZipFile(io.BytesIO(response.content)) as z:
            manifest = json.loads(z.read("files.json"))
            match = [x for x in manifest if x["filename"] == "private.txt"]
            assert bool(match) == expected
            if expected:
                assert z.read(match[0]["archive_path"]) == original
            assert b"password_hash" not in z.read("workspaces.json")
            assert headers["Authorization"].encode() not in z.read("research.jsonl")


def test_explicit_location_and_metric():
    from app.analytics import analyse
    from fastapi import HTTPException

    table = dict(
        columns_json=["State", "Parcels"],
        records=[{"State": "Goa", "Parcels": 12}, {"State": "Haryana", "Parcels": 3}],
    )
    assert analyse(table, "Total parcels in Goa")["chart_data"][0]["value"] == 12
    assert analyse(table, "Total parcels")["chart_data"][0]["value"] == 15
    for question in (
        "Total parcels in Delhi",
        "Parcels for Kaveri",
        "Total loans",
        "What did the parcels cost?",
    ):
        with pytest.raises(HTTPException) as error:
            analyse(table, question)
        assert error.value.status_code == 422


def test_combined_scope_and_history(client, users):
    h = users[0][2]
    ids = [
        f["id"]
        for f in client.get("/api/files", headers=h).json()["items"]
        if f["shared"]
    ]

    def ask(place):
        result = client.post(
            "/api/research/ask",
            headers=h,
            json=dict(
                question=f"How many property cards were distributed in {place}?",
                file_ids=ids,
                analysis_scope="combined",
            ),
        )
        assert result.status_code == 200
        return result.json()

    res = ask("Gujarat")
    assert res["charts"][0]["data"] == [{"name": "Gujarat", "value": 1271464}]
    assert [c["citation_type"] for c in res["citations"]] == ["dataset"]
    path = "/api/research/conversations/" + res["conversation_id"]
    turn = client.get(path, headers=h).json()["turns"][0]
    assert set(turn["file_ids"]) == set(ids)
    assert turn["response"]["metadata"]["analysis_type"] == "combined"
    unavailable = client.post(
        "/api/research/ask",
        headers=h,
        json={
            "question": "What did each drone survey cost?",
            "analysis_scope": "combined",
            "file_ids": ids,
        },
    ).json()
    assert not unavailable["citations"] and not unavailable["charts"]
    missing = ask("Delhi")
    assert not missing["charts"] and not missing["citations"]


def test_workspace_evidence(client, users):
    h = users[1][2]
    ws = client.post("/api/workspaces", headers=h, json={"name": "Area audit"}).json()[
        "id"
    ]
    r = client.post(
        "/api/files/upload-multiple",
        headers=h,
        data={"workspace_id": ws},
        files=[
            (
                "files",
                (
                    "district.txt",
                    b"The audit found 72 unregistered parcels in Kaveri taluk.",
                ),
            ),
            ("files", ("other.csv", b"Place,Parcels\nAlpha,12\nBeta,43")),
        ],
    )
    assert r.status_code == 200
    res = client.post(
        "/api/research/ask",
        headers=h,
        json=dict(
            analysis_scope="workspace",
            workspace_id=ws,
            question="How many unregistered parcels did the audit find in Kaveri taluk?",
        ),
    ).json()
    assert "72" in res["answer"] and not res["charts"]
    assert res["metadata"]["workspace_id"] == ws
    for f in r.json():
        assert client.delete("/api/files/" + f["id"], headers=h).status_code == 204


def test_answer_must_support_the_requested_measure():
    from app.ai import qualifiers, has_qualifiers

    passage = "The agency funds drone surveys."
    for question in (
        "What did each drone survey cost?",
        "Which state had the most drone surveys?",
    ):
        assert not has_qualifiers(passage, qualifiers(question))
    assert has_qualifiers(
        "Goa has the highest count.", qualifiers("Which state had the most surveys?")
    )
    assert has_qualifiers("The price was 25.", qualifiers("What was the cost?"))
    assert not has_qualifiers(
        "The survey counted 427 villages in the Lotus basin.",
        qualifiers("How many villages were recorded in the Cedar basin?"),
    )
