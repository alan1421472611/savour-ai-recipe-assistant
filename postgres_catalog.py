"""PostgreSQL storage for the exact project-original recipe catalog."""
import json
import os
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import psycopg
from psycopg.types.json import Jsonb

from public_corpus import PUBLIC_RECIPES, is_public_recipe, public_recipe_copy

_ALLOWED = tuple(recipe["recipe_id"] for recipe in PUBLIC_RECIPES)
_EXPECTED_FIELDS = frozenset(PUBLIC_RECIPES[0])


def _validate_rows(rows):
    by_id = {}
    for recipe_id, payload in rows:
        if (
            recipe_id in by_id
            or not is_public_recipe(payload)
            or payload["recipe_id"] != recipe_id
            or payload.keys() != _EXPECTED_FIELDS
        ):
            raise ValueError("The database contains an unapproved or invalid recipe.")
        by_id[recipe_id] = public_recipe_copy(payload)
    if set(by_id) != set(_ALLOWED):
        raise ValueError("The database does not contain the complete approved catalog.")
    return tuple(by_id[recipe_id] for recipe_id in _ALLOWED)


def _read_rows(cursor):
    # Read one extra row so unauthorized additions fail closed.
    cursor.execute(
        "SELECT recipe_id, payload FROM savour_demo.recipes ORDER BY recipe_id LIMIT %s",
        (len(_ALLOWED) + 1,),
    )
    return _validate_rows(cursor.fetchall())


def _connect(dsn):
    return psycopg.connect(
        dsn,
        connect_timeout=8,
        sslmode="verify-full",
        sslrootcert="system",
        options="-c statement_timeout=8000",
    )


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _read_neon_catalog(dsn, host):
    # The read-only PostgreSQL role limits the credential server-side.
    request = Request(
        f"https://{host}/sql",
        data=json.dumps({
            "query": "SELECT recipe_id, payload FROM savour_demo.recipes ORDER BY recipe_id LIMIT $1",
            "params": [len(_ALLOWED) + 1],
        }).encode(),
        headers={
            "Content-Type": "application/json",
            "Neon-Connection-String": dsn,
            "Neon-Raw-Text-Output": "false",
            "Neon-Array-Mode": "false",
        },
    )
    with build_opener(_NoRedirect()).open(request, timeout=10) as response:
        payload = json.loads(response.read(256_000))
    return _validate_rows((row["recipe_id"], row["payload"]) for row in payload["rows"])


def load_catalog(dsn):
    """Use only the exact approved catalog with the application's reader role."""
    target = urlsplit(dsn)
    if (
        target.scheme in {"postgresql", "postgres"}
        and target.hostname
        and target.hostname.endswith(".neon.tech")
        and target.port in {None, 5432}
    ):
        return _read_neon_catalog(dsn, target.hostname)
    with _connect(dsn) as conn, conn.cursor() as cursor:
        cursor.execute("SET TRANSACTION READ ONLY")
        return _read_rows(cursor)


def seed_catalog(dsn):
    """Initialize the dedicated table and seed only canonical project data."""
    with _connect(dsn) as conn, conn.cursor() as cursor:
        cursor.execute("CREATE SCHEMA IF NOT EXISTS savour_demo")
        cursor.execute("REVOKE ALL ON SCHEMA savour_demo FROM PUBLIC")
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS savour_demo.recipes "
            "(recipe_id text PRIMARY KEY, payload jsonb NOT NULL)"
        )
        cursor.execute("REVOKE ALL ON TABLE savour_demo.recipes FROM PUBLIC")
        cursor.executemany(
            "INSERT INTO savour_demo.recipes (recipe_id, payload) VALUES (%s, %s) "
            "ON CONFLICT (recipe_id) DO NOTHING",
            [(recipe["recipe_id"], Jsonb(dict(recipe))) for recipe in PUBLIC_RECIPES],
        )
        return len(_read_rows(cursor))


if __name__ == "__main__":
    dsn = os.environ.get("SAVOUR_SEED_DB_URL")
    if not dsn:
        raise SystemExit("Set SAVOUR_SEED_DB_URL securely before running the seeder.")
    try:
        count = seed_catalog(dsn)
    except (psycopg.Error, ValueError):
        raise SystemExit("Database seed failed; check the connection and approved catalog.") from None
    print(f"Seeded and verified {count} approved recipes.")
