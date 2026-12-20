"""Database and authentication boundaries shared by API modules."""

import hashlib
import os
import secrets
import threading
import time
from pathlib import Path

import psycopg
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, EmailStr, Field

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SOURCE = "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2294294"
router = APIRouter(prefix="/auth")
passwords = PasswordHasher(memory_cost=19456, time_cost=2, parallelism=1)
bearer = HTTPBearer(auto_error=False)
limiter = {}
lock = threading.Lock()


def throttle(key, limit):
    now = time.monotonic()
    with lock:
        if len(limiter) > 1000:
            for k in list(limiter):
                if limiter[k][0] < now:
                    del limiter[k]
        until, count = limiter.get(key, (0, 0))
        if until < now:
            until, count = now + 60, 0
        if count >= limit:
            raise HTTPException(429, "Too many requests. Try again in a minute.")
        limiter[key] = (until, count + 1)


def connect():
    return psycopg.connect(
        os.environ["DATABASE_URL"],
        row_factory=dict_row,
        connect_timeout=12,
        prepare_threshold=None,
    )


def database():
    with connect() as db:
        yield db


def required(row):
    if row is None:
        raise HTTPException(404, "Record unavailable.")
    return row


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current(db=Depends(database), token=Depends(bearer)):
    row = (
        token
        and db.execute(
            """SELECT a.id,a.email,a.full_name,a.role,a.is_active,a.created_at
     FROM accounts a JOIN sessions s ON a.id=s.owner_id
     WHERE s.digest=%s AND s.expires>now() AND a.is_active""",
            (digest(token.credentials),),
        ).fetchone()
    )
    if not row:
        raise HTTPException(401, "Please sign in again.")
    return row


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class Registration(Credentials):
    full_name: str = Field(min_length=1, max_length=100, pattern=r"\S")


def issue(db, row):
    token = secrets.token_urlsafe(32)
    db.execute("DELETE FROM sessions WHERE expires<now()")
    db.execute(
        "INSERT INTO sessions VALUES(%s,%s,now()+interval '24 hours')",
        (digest(token), row["id"]),
    )
    row.pop("password_hash", None)
    return dict(user=row, access_token=token, token_type="bearer")


@router.post("/register", status_code=201)
def register(payload: Registration, request: Request, db=Depends(database)):
    throttle(("register", request.client.host), 6)
    row = db.execute(
        """INSERT INTO accounts(email,full_name,password_hash) VALUES(%s,%s,%s)
     ON CONFLICT DO NOTHING RETURNING *""",
        (
            payload.email.lower(),
            payload.full_name.strip(),
            passwords.hash(payload.password),
        ),
    ).fetchone()
    if not row:
        raise HTTPException(409, "Email already registered.")
    db.execute(
        "INSERT INTO workspaces(owner_id,name,is_default) VALUES(%s,'My research',true)",
        (row["id"],),
    )
    return issue(db, row)


@router.post("/login")
def login(payload: Credentials, request: Request, db=Depends(database)):
    throttle(("login", request.client.host), 20)
    row = db.execute(
        "SELECT * FROM accounts WHERE email=%s AND is_active", (payload.email.lower(),)
    ).fetchone()
    try:
        if row and passwords.verify(row["password_hash"], payload.password):
            return issue(db, row)
    except VerifyMismatchError:
        pass
    raise HTTPException(401, "Invalid credentials.")


@router.get("/me")
def me(user=Depends(current)):
    return user


@router.post("/logout")
def logout(db=Depends(database), token=Depends(bearer), user=Depends(current)):
    db.execute("DELETE FROM sessions WHERE digest=%s", (digest(token.credentials),))
    return {"message": "Signed out"}
