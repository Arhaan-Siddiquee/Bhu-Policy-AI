"""Operator-only database copy. Never called by an HTTP request."""

import os
import hashlib
import psycopg
from psycopg import sql

TABLES = (
    "accounts",
    "sessions",
    "workspaces",
    "files",
    "passages",
    "datasets",
    "regions",
    "observations",
    "scenarios",
    "conversations",
    "turns",
)


class Stop(Exception):
    pass


def columns(db, name):
    rows = db.execute(
        """SELECT column_name, udt_name FROM information_schema.columns
        WHERE table_schema='public' AND table_name=%s AND is_generated='NEVER'
        ORDER BY ordinal_position""",
        (name,),
    ).fetchall()
    if not rows:
        raise Stop("Missing table " + name + ". Check the selected database.")
    return rows


def stream(db, statement, writer=None):
    digest = hashlib.sha256()
    count = 0
    with db.cursor() as cur, cur.copy(statement) as reader:
        for block in reader:
            digest.update(block)
            count += bytes(block).count(b"\n")
            if writer is not None:
                writer.write(block)
    return count, digest.digest()


def migrate(src, dst):
    # A SHARE lock permits reads and prevents concurrent writes during the copy.
    # The source is never modified. Keep the app suspended until cutover.
    for db in (src, dst):
        db.execute("SET LOCAL search_path TO public, pg_catalog")
        db.execute("SET LOCAL lock_timeout TO '10s'")
        db.execute("SET LOCAL TIME ZONE 'UTC'")
        db.execute("SET LOCAL DateStyle TO 'ISO, YMD'")
        db.execute("SET LOCAL extra_float_digits TO 3")
        db.execute("SET LOCAL bytea_output TO 'hex'")
    tables = sql.SQL(", ").join(map(sql.Identifier, TABLES))
    src.execute(sql.SQL("LOCK TABLE {} IN SHARE MODE").format(tables))
    dst.execute(sql.SQL("LOCK TABLE {} IN SHARE ROW EXCLUSIVE MODE").format(tables))
    if src.execute("SELECT count(*) FROM regions").fetchone()[0] < 1:
        raise Stop("The Render database is missing its reference data.")
    for name in TABLES:
        if dst.execute(
            sql.SQL("SELECT 1 FROM {} LIMIT 1").format(sql.Identifier(name))
        ).fetchone():
            raise Stop(
                "Neon already contains data in " + name + ". Nothing overwritten."
            )
    for name in TABLES:
        fields = columns(src, name)
        if fields != columns(dst, name):
            raise Stop("Different table definitions for " + name + ".")
        cols = sql.SQL(", ").join(sql.Identifier(f[0]) for f in fields)
        order = sql.SQL("1,2,3") if name == "observations" else sql.SQL("1")
        out = sql.SQL("COPY (SELECT {} FROM {} ORDER BY {}) TO STDOUT").format(
            cols, sql.Identifier(name), order
        )
        into = sql.SQL("COPY {} ({}) FROM STDIN").format(sql.Identifier(name), cols)
        with dst.cursor() as cur, cur.copy(into) as writer:
            before = stream(src, out, writer)
        if before != stream(dst, out):
            raise Stop("Verification failed for " + name + ".")
        print(f"{name:16} {before[0]:8} rows verified")
    # Sole write transaction, committed by the destination context manager.
    # PostgreSQL regenerates the full-text search column from passage text.


def run(mode):
    # An operator deploys freeze and waits for the former worker to drain
    # before switching to copy. No write is allowed on either HTTP deployment.
    with (
        psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=15) as src,
        psycopg.connect(os.environ["NEON_DATABASE_URL"], connect_timeout=20) as dst,
    ):
        if (
            src.info.dbname != "bhu_policy_db_48te"
            or dst.info.dbname != "neondb"
            or dst.info.user != "bhupolicy_app"
        ):
            raise Stop("Unexpected source or target")
        if not dst.info.host.endswith(".neon.tech") or not dst.pgconn.ssl_in_use:
            raise Stop("Neon requires a secure connection")
        for name in TABLES:
            if columns(src, name) != columns(dst, name):
                raise Stop("Schema mismatch: " + name)
            if dst.execute(
                sql.SQL("SELECT 1 FROM {} LIMIT 1").format(sql.Identifier(name))
            ).fetchone():
                raise Stop("Destination not empty: " + name)
        if mode == "copy":
            migrate(src, dst)
    print("Transfer phase completed:", mode, flush=True)
