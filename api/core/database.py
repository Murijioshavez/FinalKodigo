import sqlite3
from contextlib import closing
from uuid import UUID

import httpx
from fastapi import HTTPException

from api.core.config import settings
from api.models.schemas import StoredBracket


class LocalStore:
    def __init__(self, path: str):
        self.path = path

    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.execute(
            "CREATE TABLE IF NOT EXISTS brackets (id TEXT PRIMARY KEY, rev INTEGER NOT NULL, data TEXT NOT NULL)"
        )
        return connection

    def list(self):
        with closing(self.connect()) as db:
            return [StoredBracket.model_validate_json(row[0])
                    for row in db.execute("SELECT data FROM brackets ORDER BY rowid DESC")]

    def get(self, tournament_id: UUID):
        with closing(self.connect()) as db:
            row = db.execute("SELECT data, rev FROM brackets WHERE id = ?", (str(tournament_id),)).fetchone()
        if row is None:
            raise HTTPException(404, "Torneo no encontrado.")
        return StoredBracket.model_validate_json(row[0]), row[1]

    def save(self, bracket: StoredBracket, expected: int | None = None):
        data = bracket.model_dump_json()
        with closing(self.connect()) as db, db:
            if expected is None:
                db.execute("INSERT INTO brackets VALUES (?, 0, ?)", (str(bracket.id), data))
                return True
            result = db.execute(
                "UPDATE brackets SET data = ?, rev = rev + 1 WHERE id = ? AND rev = ?",
                (data, str(bracket.id), expected),
            )
            return result.rowcount == 1


class SupabaseStore:
    def __init__(self, url: str, secret: str):
        self.url = url.rstrip("/") + "/rest/v1/"
        self.headers = {"apikey": secret}
        if not secret.startswith("sb_secret_"):
            self.headers["Authorization"] = f"Bearer {secret}"

    def request(self, method, path, **kwargs):
        try:
            response = httpx.request(method, self.url + path, headers=self.headers, timeout=8, **kwargs)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError):
            raise HTTPException(503, "Supabase no disponible. Revisa el esquema y la configuración.") from None

    @staticmethod
    def parse(row):
        matches = sorted(
            (match["data"] for match in row["matches"]),
            key=lambda match: (match["round"], match["position"]),
        )
        return StoredBracket.model_validate({**row, "matches": matches})

    def list(self):
        rows = self.request("GET", "tournaments", params={"select": "*,matches(data)", "order": "created_at.desc"})
        return [self.parse(row) if len(row["matches"]) == max(0, row["size"] - 1) else self.get(row["id"])[0]
                for row in rows]

    def get(self, tournament_id):
        tournament_filter = {"id": f"eq.{tournament_id}"}
        for _ in range(3):
            rows = self.request("GET", "tournaments", params={"select": "*,matches(data)", **tournament_filter})
            if not rows:
                raise HTTPException(404, "Torneo no encontrado.")
            row = rows[0]
            expected_matches = max(0, row["size"] - 1)
            if len(row["matches"]) == expected_matches:
                return self.parse(row), row["revision"]

            # PostgREST can cap an embedded relationship. Page the matches in a stable order.
            matches = []
            while len(matches) < expected_matches:
                page = self.request("GET", "matches", params={
                    "select": "data", "tournament_id": tournament_filter["id"], "order": "match_id.asc",
                    "offset": len(matches), "limit": min(500, expected_matches - len(matches)),
                })
                if not page:
                    raise HTTPException(503, "La llave almacenada está incompleta.")
                matches.extend(page)
            latest = self.request("GET", "tournaments", params={"select": "revision", **tournament_filter})
            if latest and latest[0]["revision"] == row["revision"]:
                return self.parse({**row, "matches": matches}), row["revision"]
        raise HTTPException(409, "El torneo cambió mientras se cargaba la llave. Intenta nuevamente.")

    def save(self, bracket, expected=None):
        return self.request("POST", "rpc/save_managed_bracket", json={
            "payload": bracket.model_dump(mode="json"), "expected_revision": expected,
        })


def store():
    config = settings()
    if config.storage_mode == "local":
        return LocalStore(config.local_db)
    secret = config.supabase_secret_key.get_secret_value()
    if not config.supabase_url or not secret:
        raise HTTPException(503, "Configura SUPABASE_URL y SUPABASE_SECRET_KEY en el servidor.")
    return SupabaseStore(config.supabase_url, secret)


def find_match(bracket, match_id):
    for match in bracket.matches:
        if match.id == match_id:
            return match
    raise HTTPException(404, "Partido no encontrado.")
