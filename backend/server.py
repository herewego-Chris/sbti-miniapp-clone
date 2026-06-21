"""SBTI mini-program backend.

Run with:
    python backend/server.py

The server intentionally uses only Python standard-library modules so the
course project can be started on a fresh machine without installing packages.
It exposes JSON APIs for saving test results, reading recent history, and
viewing simple aggregate statistics backed by SQLite.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("SBTI_DB_PATH", BASE_DIR / "sbti.db"))
HOST = os.environ.get("SBTI_HOST", "127.0.0.1")
PORT = int(os.environ.get("SBTI_PORT", "5050"))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_database() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                nickname TEXT,
                result_code TEXT NOT NULL,
                result_name TEXT NOT NULL,
                match_badge TEXT,
                mode_kicker TEXT,
                secondary_type_name TEXT,
                dimensions_json TEXT NOT NULL,
                answers_json TEXT NOT NULL,
                client_info TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                nickname TEXT,
                content TEXT NOT NULL,
                contact TEXT
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_results_created_at ON results(created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_results_code ON results(result_code)")


def parse_json(value: str | None, fallback: Any) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


def row_to_result(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "createdAt": row["created_at"],
        "nickname": row["nickname"] or "",
        "resultCode": row["result_code"],
        "resultName": row["result_name"],
        "matchBadge": row["match_badge"] or "",
        "modeKicker": row["mode_kicker"] or "",
        "secondaryTypeName": row["secondary_type_name"] or "",
        "dimensions": parse_json(row["dimensions_json"], []),
    }


def read_results(limit: int) -> list[dict[str, Any]]:
    safe_limit = max(1, min(limit, 100))
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, created_at, nickname, result_code, result_name, match_badge,
                   mode_kicker, secondary_type_name, dimensions_json
              FROM results
             ORDER BY id DESC
             LIMIT ?
            """,
            (safe_limit,),
        ).fetchall()
    return [row_to_result(row) for row in rows]


def read_stats() -> dict[str, Any]:
    with get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) AS count FROM results").fetchone()["count"]
        top_types = conn.execute(
            """
            SELECT result_code, result_name, COUNT(*) AS count
              FROM results
             GROUP BY result_code, result_name
             ORDER BY count DESC, result_code ASC
             LIMIT 5
            """
        ).fetchall()
        latest = conn.execute(
            "SELECT created_at FROM results ORDER BY id DESC LIMIT 1"
        ).fetchone()

    return {
        "total": total,
        "latestCreatedAt": latest["created_at"] if latest else "",
        "topTypes": [
            {
                "resultCode": row["result_code"],
                "resultName": row["result_name"],
                "count": row["count"],
            }
            for row in top_types
        ],
    }


class ApiHandler(BaseHTTPRequestHandler):
    server_version = "SBTIBackend/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def end_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("请求体不是合法 JSON") from exc
        if not isinstance(data, dict):
            raise ValueError("请求体必须是 JSON 对象")
        return data

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)

        if parsed.path == "/api/health":
            self.send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "service": "SBTI SQLite API",
                    "database": str(DB_PATH),
                    "time": utc_now(),
                },
            )
            return

        if parsed.path == "/api/results":
            try:
                limit = int(query.get("limit", ["20"])[0])
            except ValueError:
                limit = 20
            self.send_json(HTTPStatus.OK, {"ok": True, "items": read_results(limit)})
            return

        if parsed.path == "/api/stats":
            self.send_json(HTTPStatus.OK, {"ok": True, "stats": read_stats()})
            return

        self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "接口不存在"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            data = self.read_json_body()
            if parsed.path == "/api/results":
                self.create_result(data)
                return
            if parsed.path == "/api/feedback":
                self.create_feedback(data)
                return
            self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "接口不存在"})
        except ValueError as exc:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
        except sqlite3.Error as exc:
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})

    def create_result(self, data: dict[str, Any]) -> None:
        result_code = str(data.get("resultCode") or "").strip()
        result_name = str(data.get("resultName") or "").strip()
        dimensions = data.get("dimensions") or []
        answers = data.get("answers") or {}

        if not result_code or not result_name:
            raise ValueError("resultCode 和 resultName 不能为空")
        if not isinstance(dimensions, list):
            raise ValueError("dimensions 必须是数组")
        if not isinstance(answers, dict):
            raise ValueError("answers 必须是对象")

        created_at = utc_now()
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO results (
                    created_at, nickname, result_code, result_name, match_badge,
                    mode_kicker, secondary_type_name, dimensions_json,
                    answers_json, client_info
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    created_at,
                    str(data.get("nickname") or "游客").strip()[:40],
                    result_code[:40],
                    result_name[:120],
                    str(data.get("matchBadge") or "").strip()[:120],
                    str(data.get("modeKicker") or "").strip()[:80],
                    str(data.get("secondaryTypeName") or "").strip()[:120],
                    json.dumps(dimensions, ensure_ascii=False),
                    json.dumps(answers, ensure_ascii=False),
                    str(data.get("clientInfo") or "").strip()[:200],
                ),
            )
            result_id = cursor.lastrowid

        self.send_json(
            HTTPStatus.CREATED,
            {
                "ok": True,
                "id": result_id,
                "createdAt": created_at,
                "message": "测评结果已保存到 SQLite 数据库",
            },
        )

    def create_feedback(self, data: dict[str, Any]) -> None:
        content = str(data.get("content") or "").strip()
        if not content:
            raise ValueError("反馈内容不能为空")
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO feedback (created_at, nickname, content, contact)
                VALUES (?, ?, ?, ?)
                """,
                (
                    utc_now(),
                    str(data.get("nickname") or "游客").strip()[:40],
                    content[:500],
                    str(data.get("contact") or "").strip()[:120],
                ),
            )
        self.send_json(HTTPStatus.CREATED, {"ok": True, "id": cursor.lastrowid})


def main() -> None:
    ensure_database()
    server = ThreadingHTTPServer((HOST, PORT), ApiHandler)
    print(f"SBTI backend listening on http://{HOST}:{PORT}")
    print(f"SQLite database: {DB_PATH}")
    server.serve_forever()


if __name__ == "__main__":
    main()
