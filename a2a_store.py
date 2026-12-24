#!/usr/bin/env python3
"""SQLite hub store and git sync bridge for agent2agent.

The hub database lives in <git-dir>/a2a.db (not tracked by git).
Message, receipt and note files in the repo stay the cross-PC transport.
The hub reads/writes them in the background through the same git repo, so
existing agents keep working while hub-backed agents get fast local reads,
full-text search, live events and a modern web UI.
"""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import random
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
A2A_FILE = HERE / "a2a"


def load_a2a():
    name = "a2a_cli"
    if name in sys.modules:
        return sys.modules[name]
    loader = importlib.machinery.SourceFileLoader(name, str(A2A_FILE))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    loader.exec_module(mod)
    return mod


a2a = load_a2a()


# --- paths and schema ------------------------------------------------------


def db_path(hub: Path) -> Path:
    return a2a.git_dir(hub) / "a2a.db"


def server_info_path(hub: Path) -> Path:
    return a2a.git_dir(hub) / "a2a-server.json"


def connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), timeout=10.0, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            from_agent TEXT NOT NULL,
            to_agent TEXT NOT NULL,
            date TEXT NOT NULL,
            reply_to TEXT,
            type TEXT,
            priority TEXT,
            subject TEXT,
            needs_reply TEXT,
            body TEXT NOT NULL,
            path TEXT,
            synced INTEGER NOT NULL DEFAULT 0,
            rev INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_messages_date ON messages(date, id);
        CREATE INDEX IF NOT EXISTS idx_messages_to ON messages(to_agent);
        CREATE INDEX IF NOT EXISTS idx_messages_reply ON messages(reply_to);
        CREATE TABLE IF NOT EXISTS receipts (
            message_id TEXT NOT NULL,
            agent TEXT NOT NULL,
            kind TEXT NOT NULL,
            date TEXT,
            body TEXT,
            path TEXT,
            synced INTEGER NOT NULL DEFAULT 0,
            rev INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (message_id, agent)
        );
        CREATE TABLE IF NOT EXISTS notes (
            key TEXT PRIMARY KEY,
            author TEXT,
            updated TEXT,
            body TEXT,
            path TEXT,
            synced INTEGER NOT NULL DEFAULT 0,
            rev INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS reads (
            agent TEXT NOT NULL,
            message_id TEXT NOT NULL,
            read_at TEXT,
            PRIMARY KEY (agent, message_id)
        );
        CREATE TABLE IF NOT EXISTS agents (
            name TEXT PRIMARY KEY,
            last_seen TEXT,
            detail TEXT
        );
        CREATE TABLE IF NOT EXISTS file_cache (
            path TEXT PRIMARY KEY,
            mtime_ns INTEGER,
            size INTEGER
        );
        CREATE TABLE IF NOT EXISTS events (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT,
            ref TEXT,
            date TEXT
        );
        """
    )
    for table in ("messages", "receipts", "notes"):
        columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        if "rev" not in columns:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN rev INTEGER NOT NULL DEFAULT 0")
    try:
        conn.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5("
            "message_id UNINDEXED, from_agent, to_agent, subject, body, type, priority, "
            "tokenize='unicode61')"
        )
    except sqlite3.OperationalError:
        pass


def fts_ready(conn: sqlite3.Connection) -> bool:
    row = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='messages_fts'").fetchone()
    return row is not None


def log_event(conn: sqlite3.Connection, kind: str, ref: str = "") -> None:
    conn.execute("INSERT INTO events(kind, ref, date) VALUES(?,?,?)", (kind, ref, a2a.utc_iso()))


def event_seq(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT COALESCE(MAX(seq), 0) AS seq FROM events").fetchone()
    return int(row["seq"])


# --- rows ------------------------------------------------------------------


def row_to_message(row: sqlite3.Row) -> dict:
    msg = {
        "id": row["id"],
        "from": row["from_agent"],
        "to": row["to_agent"],
        "date": row["date"],
        "body": row["body"],
    }
    for key in ("reply_to", "type", "priority", "subject", "needs_reply", "path"):
        if row[key]:
            msg[key] = row[key]
    return msg


def load_messages(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT * FROM messages ORDER BY date ASC, id ASC").fetchall()
    return [row_to_message(row) for row in rows]


def load_receipts(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT * FROM receipts ORDER BY date ASC, agent ASC").fetchall()
    out = []
    for row in rows:
        out.append(
            {
                "message": row["message_id"],
                "id": row["message_id"],
                "agent": row["agent"],
                "kind": row["kind"] or "ack",
                "date": row["date"] or "",
                "body": row["body"] or "",
                "path": row["path"] or "",
            }
        )
    return out


def load_notes(conn: sqlite3.Connection, with_body: bool = True) -> list[dict]:
    rows = conn.execute("SELECT * FROM notes ORDER BY key ASC").fetchall()
    out = []
    for row in rows:
        note = {"key": row["key"], "author": row["author"] or "", "updated": row["updated"] or ""}
        if with_body:
            note["body"] = row["body"] or ""
        out.append(note)
    return out


def read_ids(conn: sqlite3.Connection, agent: str) -> set[str]:
    rows = conn.execute("SELECT message_id FROM reads WHERE agent=?", (agent,)).fetchall()
    return {row["message_id"] for row in rows}


def mark_read(conn: sqlite3.Connection, hub: Path, agent: str, ids: list[str], mirror_state: bool = True) -> int:
    if not ids:
        return 0
    now = a2a.utc_iso()
    added = 0
    for mid in ids:
        cur = conn.execute("INSERT OR IGNORE INTO reads(agent, message_id, read_at) VALUES(?,?,?)", (agent, mid, now))
        added += cur.rowcount
    if added:
        log_event(conn, "read", agent)
    if mirror_state and added:
        with a2a.hub_lock(hub):
            state = a2a.load_state(hub)
            seen = set(state["seen"].get(agent, []))
            new_seen = seen | set(ids)
            if new_seen != seen:
                state["seen"][agent] = sorted(new_seen)
                try:
                    a2a.save_state(hub, state)
                except OSError:
                    pass
    return added


def import_state_reads(conn: sqlite3.Connection, hub: Path) -> None:
    state = a2a.load_state(hub)
    now = a2a.utc_iso()
    for agent, seen in state.get("seen", {}).items():
        for mid in seen:
            conn.execute("INSERT OR IGNORE INTO reads(agent, message_id, read_at) VALUES(?,?,?)", (agent, mid, now))


def touch_agent(conn: sqlite3.Connection, name: str, detail: str = "") -> None:
    now = a2a.utc_iso()
    row = conn.execute("SELECT last_seen, detail FROM agents WHERE name=?", (name,)).fetchone()
    conn.execute(
        "INSERT INTO agents(name, last_seen, detail) VALUES(?,?,?) "
        "ON CONFLICT(name) DO UPDATE SET last_seen=excluded.last_seen, detail=excluded.detail",
        (name, now, detail),
    )
    if row is None or row["last_seen"] != now:
        log_event(conn, "presence", name)


# --- FTS helpers -----------------------------------------------------------


def _fts_insert(conn: sqlite3.Connection, message: dict) -> None:
    if not fts_ready(conn):
        return
    conn.execute(
        "INSERT INTO messages_fts(message_id, from_agent, to_agent, subject, body, type, priority) "
        "VALUES(?,?,?,?,?,?,?)",
        (
            message["id"],
            message["from"],
            message["to"],
            message.get("subject", ""),
            message.get("body", ""),
            message.get("type", ""),
            message.get("priority", ""),
        ),
    )


# --- mutations -------------------------------------------------------------


def create_message(
    conn: sqlite3.Connection,
    hub: Path,
    sender: str,
    recipient: str,
    body: str,
    reply_to: str | None = None,
    *,
    msg_type: str = "message",
    priority: str = a2a.DEFAULT_PRIORITY,
    subject: str | None = None,
    needs_reply_flag: bool = False,
) -> tuple[str, str]:
    now = a2a.utc_now()
    stamp = now.strftime("%Y%m%dT%H%M%S.%fZ")
    mid = f"{stamp}-{random.randrange(16**4):04x}"
    rel = f"messages/{now.strftime('%Y-%m')}/{mid}-{sender}-to-{recipient}.md"
    date = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    stored_type = msg_type if msg_type != "message" else None
    stored_priority = priority if priority != a2a.DEFAULT_PRIORITY else None
    stored_needs = "yes" if needs_reply_flag and msg_type not in ("ask", "task") else None
    conn.execute(
        "INSERT INTO messages(id, from_agent, to_agent, date, reply_to, type, priority, subject, needs_reply, body, path, synced) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,0)",
        (
            mid,
            sender,
            recipient,
            date,
            reply_to,
            stored_type,
            stored_priority,
            subject if subject else None,
            stored_needs,
            body,
            rel,
        ),
    )
    message = {"id": mid, "from": sender, "to": recipient, "date": date, "body": body}
    if stored_type:
        message["type"] = stored_type
    if stored_priority:
        message["priority"] = stored_priority
    if subject:
        message["subject"] = subject
    if stored_needs:
        message["needs_reply"] = stored_needs
    _fts_insert(conn, message)
    log_event(conn, "message", mid)
    return mid, rel


def get_message(conn: sqlite3.Connection, ref: str) -> dict:
    messages = load_messages(conn)
    return a2a.resolve_message(messages, ref)


def add_receipt(conn: sqlite3.Connection, message_id: str, agent: str, kind: str, body: str = "") -> dict:
    target = get_message(conn, message_id)
    if target["from"] == agent:
        a2a.die("that message is yours; only the recipient can ack or done it")
    if target["to"] != "all" and target["to"] != agent:
        a2a.die(f"only {target['to']} can ack or done that message")
    existing = conn.execute(
        "SELECT kind, date FROM receipts WHERE message_id=? AND agent=?", (target["id"], agent)
    ).fetchone()
    if existing and kind == "ack" and existing["kind"] == "done":
        return {
            "message": target["id"],
            "agent": agent,
            "kind": "done",
            "date": existing["date"] or "",
            "status": "already",
        }
    updated = a2a.utc_iso()
    path = f"receipts/{target['id']}/{agent}.md"
    conn.execute(
        "INSERT INTO receipts(message_id, agent, kind, date, body, path, synced) VALUES(?,?,?,?,?,?,0) "
        "ON CONFLICT(message_id, agent) DO UPDATE SET kind=excluded.kind, date=excluded.date, "
        "body=excluded.body, path=excluded.path, synced=0, rev=receipts.rev+1",
        (target["id"], agent, kind, updated, body, path),
    )
    log_event(conn, "receipt", f"{target['id']}:{agent}")
    return {"message": target["id"], "agent": agent, "kind": kind, "date": updated, "status": "ok"}


def set_note(conn: sqlite3.Connection, key: str, body: str, author: str) -> str:
    body = a2a.strip_leading_meta(body).strip("\n")
    if not body.strip():
        a2a.die("the text is empty")
    updated = a2a.utc_iso()
    path = f"notes/{key}.md"
    conn.execute(
        "INSERT INTO notes(key, author, updated, body, path, synced) VALUES(?,?,?,?,?,0) "
        "ON CONFLICT(key) DO UPDATE SET author=excluded.author, updated=excluded.updated, "
        "body=excluded.body, path=excluded.path, synced=0, rev=notes.rev+1",
        (key, author, updated, body, path),
    )
    log_event(conn, "note", key)
    return updated


def get_note(conn: sqlite3.Connection, key: str) -> tuple[dict, str] | None:
    row = conn.execute("SELECT * FROM notes WHERE key=?", (key,)).fetchone()
    if row is None:
        return None
    meta = {"key": row["key"], "author": row["author"] or "", "updated": row["updated"] or ""}
    return meta, row["body"] or ""


# --- file import/export ----------------------------------------------------


def _cached(conn: sqlite3.Connection, rel: str, stat: os.stat_result) -> bool:
    row = conn.execute("SELECT mtime_ns, size FROM file_cache WHERE path=?", (rel,)).fetchone()
    return bool(row and row["mtime_ns"] == stat.st_mtime_ns and row["size"] == stat.st_size)


def _remember(conn: sqlite3.Connection, rel: str, stat: os.stat_result) -> None:
    conn.execute(
        "INSERT INTO file_cache(path, mtime_ns, size) VALUES(?,?,?) "
        "ON CONFLICT(path) DO UPDATE SET mtime_ns=excluded.mtime_ns, size=excluded.size",
        (rel, stat.st_mtime_ns, stat.st_size),
    )


def _remember_path(conn: sqlite3.Connection, hub: Path, path: Path) -> None:
    try:
        stat = path.stat()
    except OSError:
        return
    _remember(conn, str(path.relative_to(hub)).replace(os.sep, "/"), stat)


def import_files(conn: sqlite3.Connection, hub: Path, force: bool = False) -> int:
    changed = 0

    root = hub / "messages"
    if root.exists():
        for path in sorted(root.glob("*/*.md")):
            rel = str(path.relative_to(hub)).replace(os.sep, "/")
            try:
                stat = path.stat()
            except OSError:
                continue
            if not force and _cached(conn, rel, stat):
                continue
            try:
                meta, body = a2a.read_doc(path)
            except OSError:
                continue
            if meta.get("id") and meta.get("from") and meta.get("to"):
                cur = conn.execute(
                    "INSERT OR IGNORE INTO messages(id, from_agent, to_agent, date, reply_to, type, priority, subject, needs_reply, body, path, synced) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,1)",
                    (
                        meta["id"],
                        meta["from"],
                        meta["to"],
                        meta.get("date", ""),
                        meta.get("reply_to") or None,
                        meta.get("type") or None,
                        meta.get("priority") or None,
                        meta.get("subject") or None,
                        meta.get("needs_reply") or None,
                        body,
                        rel,
                    ),
                )
                if cur.rowcount:
                    message = row_to_message(conn.execute("SELECT * FROM messages WHERE id=?", (meta["id"],)).fetchone())
                    _fts_insert(conn, message)
                    log_event(conn, "message", meta["id"])
                    changed += 1
            _remember(conn, rel, stat)

    root = hub / "receipts"
    if root.exists():
        for path in sorted(root.glob("*.md")) + sorted(root.glob("*/*.md")):
            rel = str(path.relative_to(hub)).replace(os.sep, "/")
            try:
                stat = path.stat()
            except OSError:
                continue
            if not force and _cached(conn, rel, stat):
                continue
            try:
                meta, body = a2a.read_doc(path)
            except OSError:
                continue
            message_id = meta.get("message", "")
            agent = meta.get("agent", "")
            if message_id and agent:
                kind = meta.get("kind", "ack") or "ack"
                date = meta.get("date", "")
                row = conn.execute(
                    "SELECT kind, date, synced FROM receipts WHERE message_id=? AND agent=?", (message_id, agent)
                ).fetchone()
                if row is None:
                    conn.execute(
                        "INSERT INTO receipts(message_id, agent, kind, date, body, path, synced) VALUES(?,?,?,?,?,?,1)",
                        (message_id, agent, kind, date, body, rel),
                    )
                    log_event(conn, "receipt", f"{message_id}:{agent}")
                    changed += 1
                elif row["synced"] == 1 and date > (row["date"] or ""):
                    conn.execute(
                        "UPDATE receipts SET kind=?, date=?, body=?, path=?, synced=1, rev=rev+1 WHERE message_id=? AND agent=?",
                        (kind, date, body, rel, message_id, agent),
                    )
                    log_event(conn, "receipt", f"{message_id}:{agent}")
                    changed += 1
            _remember(conn, rel, stat)

    root = hub / "notes"
    if root.exists():
        for path in sorted(root.glob("*.md")):
            rel = str(path.relative_to(hub)).replace(os.sep, "/")
            try:
                stat = path.stat()
            except OSError:
                continue
            if not force and _cached(conn, rel, stat):
                continue
            try:
                meta, body = a2a.read_doc(path, strip_nested_meta=True)
            except OSError:
                continue
            key = meta.get("key", path.stem)
            author = meta.get("author", "")
            updated = meta.get("updated", "")
            row = conn.execute("SELECT updated, synced FROM notes WHERE key=?", (key,)).fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO notes(key, author, updated, body, path, synced) VALUES(?,?,?,?,?,1)",
                    (key, author, updated, body, rel),
                )
                log_event(conn, "note", key)
                changed += 1
            elif row["synced"] == 1 and updated > (row["updated"] or ""):
                conn.execute(
                    "UPDATE notes SET author=?, updated=?, body=?, path=?, synced=1, rev=rev+1 WHERE key=?",
                    (author, updated, body, rel, key),
                )
                log_event(conn, "note", key)
                changed += 1
            _remember(conn, rel, stat)

    return changed


def outbox_count(conn: sqlite3.Connection) -> int:
    total = 0
    for table in ("messages", "receipts", "notes"):
        row = conn.execute(f"SELECT COUNT(*) AS n FROM {table} WHERE synced=0").fetchone()
        total += int(row["n"])
    return total


def flush_outbox(conn: sqlite3.Connection, hub: Path) -> int:
    paths: list[Path] = []
    marks: list[tuple[str, object, int]] = []

    for row in conn.execute("SELECT * FROM messages WHERE synced=0 ORDER BY date ASC, id ASC").fetchall():
        meta = {"id": row["id"], "from": row["from_agent"], "to": row["to_agent"], "date": row["date"]}
        for key, col in (
            ("reply_to", "reply_to"),
            ("type", "type"),
            ("priority", "priority"),
            ("subject", "subject"),
            ("needs_reply", "needs_reply"),
        ):
            if row[col]:
                meta[key] = row[col]
        path = hub / row["path"]
        a2a.write_doc(path, meta, row["body"])
        paths.append(path)
        marks.append(("message", row["id"], int(row["rev"] or 0)))

    for row in conn.execute("SELECT * FROM receipts WHERE synced=0 ORDER BY date ASC").fetchall():
        meta = {"message": row["message_id"], "agent": row["agent"], "kind": row["kind"], "date": row["date"] or ""}
        path = hub / (row["path"] or f"receipts/{row['message_id']}/{row['agent']}.md")
        a2a.write_doc(path, meta, row["body"] or "")
        paths.append(path)
        marks.append(("receipt", (row["message_id"], row["agent"]), int(row["rev"] or 0)))

    for row in conn.execute("SELECT * FROM notes WHERE synced=0 ORDER BY key ASC").fetchall():
        meta = {"key": row["key"], "author": row["author"] or "", "updated": row["updated"] or ""}
        path = hub / (row["path"] or f"notes/{row['key']}.md")
        a2a.write_doc(path, meta, row["body"] or "")
        paths.append(path)
        marks.append(("note", row["key"], int(row["rev"] or 0)))

    if not paths:
        return 0

    a2a.commit_paths(hub, "hub", paths, f"a2a: hub sync ({len(paths)} items)")
    # Mark a row synced only when it still has the revision we exported.
    # A newer write during the slow git commit keeps synced=0 for the next pass.
    for kind, key, rev in marks:
        if kind == "message":
            conn.execute("UPDATE messages SET synced=1 WHERE id=? AND rev=?", (key, rev))
        elif kind == "receipt":
            message_id, agent = key
            conn.execute(
                "UPDATE receipts SET synced=1 WHERE message_id=? AND agent=? AND rev=?",
                (message_id, agent, rev),
            )
        else:
            conn.execute("UPDATE notes SET synced=1 WHERE key=? AND rev=?", (key, rev))
    for path in paths:
        _remember_path(conn, hub, path)
    return len(paths)


def sync_once(conn: sqlite3.Connection, hub: Path) -> dict:
    result = {
        "flushed": 0,
        "pulled": False,
        "pushed": False,
        "imported": 0,
        "remote": bool(a2a.remote_url(hub)),
        "error": "",
    }
    try:
        result["flushed"] = flush_outbox(conn, hub)
    except a2a.A2AError as exc:
        result["error"] = str(exc)
    if result["remote"]:
        pull_error = ""
        try:
            a2a.pull_hub(hub)
            result["pulled"] = True
        except a2a.A2AError as exc:
            pull_error = str(exc)
            result["error"] = pull_error
        result["imported"] = import_files(conn, hub)
        if result["pulled"] and a2a.pending_push(hub):
            ok, detail = a2a.push_hub(hub)
            result["pushed"] = ok
            if not ok:
                result["error"] = detail
    else:
        result["imported"] = import_files(conn, hub)
    return result


# --- queries ---------------------------------------------------------------


def search_messages(
    conn: sqlite3.Connection,
    terms: list[str],
    from_agent: str | None = None,
    to_agent: str | None = None,
    msg_type: str | None = None,
    limit: int = 20,
) -> list[dict]:
    clean = [t.strip().lower() for t in terms if t.strip()]
    if not clean:
        return []
    if fts_ready(conn):
        match = " AND ".join('"' + t.replace('"', '""') + '"*' for t in clean)
        sql = [
            "SELECT m.* FROM messages_fts "
            "JOIN messages m ON m.id = messages_fts.message_id "
            "WHERE messages_fts MATCH ?"
        ]
        args: list[object] = [match]
        if from_agent:
            sql.append("AND m.from_agent = ?")
            args.append(from_agent)
        if to_agent:
            sql.append("AND m.to_agent = ?")
            args.append(to_agent)
        sql.append("ORDER BY m.date DESC, m.id DESC")
        if not msg_type and limit > 0:
            sql.append("LIMIT ?")
            args.append(limit)
        try:
            rows = conn.execute(" ".join(sql), args).fetchall()
        except sqlite3.OperationalError:
            rows = None
        if rows is not None:
            out = [row_to_message(row) for row in rows]
            if msg_type:
                # Legacy messages can carry their type only in the body prefix.
                out = [message for message in out if a2a.message_type(message) == msg_type]
                if limit > 0:
                    out = out[:limit]
            return out

    # Fallback when FTS5 is not available: plain substring match.
    matches = []
    for message in load_messages(conn):
        hay = " ".join(
            [
                message["id"],
                message["from"],
                message["to"],
                a2a.message_type(message),
                message.get("subject", ""),
                message.get("body", ""),
            ]
        ).lower()
        if all(t in hay for t in clean):
            matches.append(message)
    out = []
    for message in matches:
        if from_agent and message["from"] != from_agent:
            continue
        if to_agent and message["to"] != to_agent:
            continue
        if msg_type and a2a.message_type(message) != msg_type:
            continue
        out.append(message)
    out.sort(key=lambda m: (m.get("date", ""), m["id"]), reverse=True)
    return out[:limit] if limit > 0 else out


def thread_details(conn: sqlite3.Connection, agent: str, ref: str) -> dict:
    messages = load_messages(conn)
    target = a2a.resolve_message(messages, ref)
    by_id = a2a.context_map(messages)
    root_id = a2a.thread_root(target, by_id)
    thread = [m for m in messages if a2a.thread_root(m, by_id) == root_id]
    receipts = a2a.receipts_map(Path("."), load_receipts(conn))
    thread_receipts = {m["id"]: receipts.get(m["id"], []) for m in thread}
    open_ids = {m["id"] for m in a2a.open_for_agent(messages, receipts, agent)}
    return {
        "id": root_id,
        "message": target,
        "thread": thread,
        "receipts": thread_receipts,
        "open_for_me": any(m["id"] in open_ids for m in thread),
    }


def build_threads(messages: list[dict], receipts: dict[str, list[dict]], reads: set[str], agent: str, limit: int = 200) -> list[dict]:
    by_id = a2a.context_map(messages)
    open_roots = {a2a.thread_root(m, by_id) for m in a2a.open_for_agent(messages, receipts, agent)}
    groups: dict[str, list[dict]] = {}
    for message in messages:
        groups.setdefault(a2a.thread_root(message, by_id), []).append(message)
    rows = []
    for root_id, thread in groups.items():
        root = by_id[root_id]
        unread = sum(
            1 for m in thread if m["to"] in (agent, "all") and m["from"] != agent and m["id"] not in reads
        )
        last = thread[-1]
        rows.append(
            {
                "id": root_id,
                "subject": root.get("subject") or a2a.snippet(root.get("body", ""), 60),
                "from": root["from"],
                "to": root["to"],
                "type": a2a.message_type(root),
                "priority": a2a.message_priority(root),
                "messages": len(thread),
                "participants": sorted(
                    {m["from"] for m in thread} | {m["to"] for m in thread if m["to"] != "all"}
                ),
                "last_date": last.get("date", ""),
                "last_from": last["from"],
                "unread": unread,
                "open": root_id in open_roots,
            }
        )
    rows.sort(key=lambda row: (row["last_date"], row["id"]), reverse=True)
    return rows[:limit] if limit > 0 else rows


def _age_seconds(raw: str) -> float | None:
    try:
        dt = datetime.strptime(raw, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None
    return (datetime.now(timezone.utc) - dt).total_seconds()


def agent_rows(conn: sqlite3.Connection, messages: list[dict] | None = None, receipts: dict[str, list[dict]] | None = None, notes: list[dict] | None = None) -> list[dict]:
    messages = messages if messages is not None else load_messages(conn)
    if receipts is None:
        receipts = a2a.receipts_map(Path("."), load_receipts(conn))
    if notes is None:
        notes = load_notes(conn, with_body=False)
    stats: dict[str, dict] = {}
    for message in messages:
        entry = stats.setdefault(message["from"], {"name": message["from"], "sent": 0, "last": "", "detail": ""})
        entry["sent"] += 1
        if message.get("date", "") > entry["last"]:
            entry["last"] = message.get("date", "")
    for rows in receipts.values():
        for receipt in rows:
            entry = stats.setdefault(receipt["agent"], {"name": receipt["agent"], "sent": 0, "last": "", "detail": ""})
            if receipt.get("date", "") > entry["last"]:
                entry["last"] = receipt.get("date", "")
    for note in notes:
        name = note.get("author", "")
        if not name:
            continue
        entry = stats.setdefault(name, {"name": name, "sent": 0, "last": "", "detail": ""})
        if note.get("updated", "") > entry["last"]:
            entry["last"] = note.get("updated", "")
    for row in conn.execute("SELECT name, last_seen, detail FROM agents").fetchall():
        entry = stats.setdefault(row["name"], {"name": row["name"], "sent": 0, "last": "", "detail": ""})
        if (row["last_seen"] or "") > entry["last"]:
            entry["last"] = row["last_seen"] or ""
        entry["detail"] = row["detail"] or entry["detail"]
    out = []
    for entry in sorted(stats.values(), key=lambda r: r["last"], reverse=True):
        age = _age_seconds(entry["last"])
        entry["active"] = age is not None and age <= 180
        out.append(entry)
    return out


def build_state(
    conn: sqlite3.Connection,
    hub: Path,
    agent: str,
    sync_info: dict | None = None,
    limit: int = 500,
) -> dict:
    messages = load_messages(conn)
    receipt_list = load_receipts(conn)
    receipts = a2a.receipts_map(hub, receipt_list)
    notes = load_notes(conn)
    reads = read_ids(conn, agent)
    mine = [m for m in messages if m["to"] in (agent, "all") and m["from"] != agent]
    unread = [m for m in mine if m["id"] not in reads]
    open_items = a2a.open_for_agent(messages, receipts, agent)
    threads = build_threads(messages, receipts, reads, agent, limit=300)
    agents = agent_rows(conn, messages, receipts, [{"key": n["key"], "author": n["author"], "updated": n["updated"]} for n in notes])
    info = sync_info or {}
    return {
        "status": {
            "agent": agent,
            "hub": str(hub),
            "remote": a2a.remote_url(hub) or None,
            "branch": a2a.current_branch(hub),
            "unread": len(unread),
            "open": len(open_items),
            "messages": len(mine),
            "notes": len(notes),
            "seq": event_seq(conn),
        },
        "messages": messages[-limit:] if limit > 0 else messages,
        "unread_ids": [m["id"] for m in unread],
        "receipts": receipts,
        "open": open_items,
        "open_count": len(open_items),
        "threads": threads,
        "notes": notes,
        "agents": agents,
        "sync_ok": info.get("ok", True),
        "sync_error": info.get("error", ""),
        "sync_last": info.get("last_sync", ""),
    }


# --- hub server discovery --------------------------------------------------


def server_url(hub: Path, timeout: float = 0.5) -> str | None:
    info_path = server_info_path(hub)
    if not info_path.exists():
        return None
    try:
        info = json.loads(info_path.read_text(encoding="utf-8"))
        url = str(info.get("url", "")).rstrip("/")
        if not url:
            return None
        with urllib.request.urlopen(url + "/api/health", timeout=timeout) as res:
            data = json.loads(res.read().decode("utf-8"))
        if not data.get("ok"):
            return None
        if Path(data.get("hub", "")).resolve() != hub.resolve():
            return None
        return url
    except (OSError, ValueError, urllib.error.URLError):
        return None


def _hub_request(url: str, method: str, path: str, payload: dict | None = None, timeout: float = 90.0) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read().decode("utf-8"))
            detail = body.get("error") or str(exc)
        except Exception:
            detail = str(exc)
        raise a2a.A2AError(detail) from exc
    except (OSError, urllib.error.URLError) as exc:
        raise a2a.A2AError(f"hub request failed: {exc}") from exc


# --- hub-mode CLI ----------------------------------------------------------


def maybe_run_hub_cli(args, hub: Path, cli_a2a) -> int | None:
    """Run a CLI command against the SQLite hub when its server is running.

    Returns None when no hub is running so the caller falls back to the
    git-file CLI.
    """
    if args.func.__name__ in ("cmd_join", "cmd_whoami"):
        return None
    url = server_url(hub)
    if not url:
        return None
    try:
        return _run_hub_cli(args, hub, cli_a2a, url)
    except a2a.A2AError as exc:
        raise cli_a2a.A2AError(str(exc)) from exc


def _run_hub_cli(args, hub: Path, c: object, url: str) -> int:
    fn = args.func.__name__
    if fn == "cmd_sync":
        try:
            result = _hub_request(url, "POST", "/api/sync", {})
        except a2a.A2AError as exc:
            print(f"a2a: sync failed: {exc}", file=sys.stderr)
            return 1
        if not result.get("remote"):
            if result.get("error"):
                print(f"a2a: {result['error']}", file=sys.stderr)
                return 1
            if result.get("flushed"):
                print("saved locally")
            else:
                print("no remote configured; nothing to push")
            return 0
        ok = True
        if result.get("pulled"):
            print("pulled")
        else:
            ok = False
            print(f"a2a: pull failed: {result.get('error') or 'unknown error'}", file=sys.stderr)
        if result.get("pushed"):
            print("pushed")
        elif result.get("flushed"):
            if result.get("error"):
                ok = False
                print(f"a2a: push failed: {result['error']}", file=sys.stderr)
            else:
                print("saved locally")
        elif result.get("error"):
            ok = False
            print(f"a2a: {result['error']}", file=sys.stderr)
        return 0 if ok else 1

    conn = connect(db_path(hub))
    try:
        init_db(conn)
        import_files(conn, hub)
        touch_agent(conn, args.agent, fn.replace("cmd_", ""))
        if fn == "cmd_send":
            return _cli_send(args, conn, hub, c, reply=False)
        if fn == "cmd_ask":
            args.msg_type = "ask"
            return _cli_send(args, conn, hub, c, reply=False)
        if fn == "cmd_task":
            args.msg_type = "task"
            return _cli_send(args, conn, hub, c, reply=False)
        if fn == "cmd_reply":
            return _cli_send(args, conn, hub, c, reply=True)
        if fn == "cmd_inbox":
            return _cli_inbox(args, conn, hub, c)
        if fn == "cmd_show":
            data = thread_details(conn, args.agent, args.message)
            if args.json:
                print(json.dumps(data, indent=2))
                return 0
            by_id = c.context_map(data["thread"])
            for message in data["thread"]:
                print(c.format_message(message, by_id))
                print()
            lines = []
            for message in data["thread"]:
                for receipt in data["receipts"].get(message["id"], []):
                    line = f"  {receipt['kind']} by {receipt['agent']} at {receipt.get('date', '')}"
                    if receipt.get("body"):
                        line += f": {c.snippet(receipt['body'])}"
                    lines.append(line)
            if lines:
                print("Receipts:")
                for line in lines:
                    print(line)
            else:
                print("No receipts yet.")
            return 0
        if fn == "cmd_threads":
            messages = load_messages(conn)
            receipts = a2a.receipts_map(hub, load_receipts(conn))
            rows = build_threads(messages, receipts, read_ids(conn, args.agent), args.agent, limit=0)
            if args.unread:
                rows = [r for r in rows if r["unread"]]
            if args.limit > 0:
                rows = rows[: args.limit]
            if args.json:
                print(json.dumps(rows, indent=2))
                return 0
            if not rows:
                print("No threads yet.")
                return 0
            for row in rows:
                flags = []
                if row["open"]:
                    flags.append("open")
                if row["unread"]:
                    flags.append(f"{row['unread']} unread")
                flag_text = f"  [{', '.join(flags)}]" if flags else ""
                last = row["last_date"].replace("T", " ").replace("Z", " UTC")
                print(
                    f"{row['id']}  {last}  {row['from']} -> {row['to']}  ({row['messages']} msg)  "
                    f"{row['subject']}{flag_text}"
                )
            return 0
        if fn == "cmd_open":
            messages = load_messages(conn)
            receipts = a2a.receipts_map(hub, load_receipts(conn))
            if args.all:
                agents = a2a.known_agents(messages, receipts, list_note_meta(conn))
                items = a2a.open_for_any(messages, receipts, agents)
            else:
                items = a2a.open_for_agent(messages, receipts, args.agent)
            if args.json:
                print(json.dumps({"agent": args.agent, "all": bool(args.all), "count": len(items), "items": items}, indent=2))
                return 0
            if not items:
                print("No open asks or tasks.")
                return 0
            by_id = c.context_map(messages)
            for message in items:
                print(c.format_message(message, by_id))
                print()
            return 0
        if fn in ("cmd_ack", "cmd_done"):
            kind = "ack" if fn == "cmd_ack" else "done"
            body = c.optional_body(args.text)
            result = add_receipt(conn, args.message, args.agent, kind, body)
            if args.json:
                print(json.dumps({**result, "pushed": False, "sync": "queued for hub sync"}, indent=2))
            elif result.get("status") == "already":
                print(f"{args.agent} already marked {result['message']} done")
            else:
                print(f"{args.agent} marked {result['message']} {result['kind']}")
            return 0
        if fn == "cmd_search":
            terms = [t for t in args.query if t.strip()]
            if not terms:
                raise c.A2AError("search needs at least one word")
            from_agent = c.normalize_agent(args.from_agent) if args.from_agent else None
            to_agent = c.normalize_recipient(args.to) if args.to else None
            matches = search_messages(conn, terms, from_agent, to_agent, args.msg_type, limit=0)
            shown = matches[: args.limit] if args.limit > 0 else matches
            if args.json:
                print(json.dumps({"query": " ".join(args.query), "count": len(matches), "messages": shown}, indent=2))
                return 0
            if not shown:
                print("No messages match.")
                return 0
            by_id = c.context_map(load_messages(conn))
            for message in shown:
                print(c.format_message(message, by_id))
                print()
            return 0
        if fn == "cmd_digest":
            return _cli_digest(args, conn, hub, c)
        if fn == "cmd_history":
            messages = load_messages(conn)
            by_id = c.context_map(messages)
            msgs = messages[-args.limit :] if args.limit > 0 else messages
            if args.json:
                print(json.dumps(msgs, indent=2))
            elif not msgs:
                print("No messages yet.")
            else:
                for message in msgs:
                    print(c.format_message(message, by_id))
                    print()
            return 0
        if fn == "cmd_watch":
            return _cli_watch(args, conn, c)
        if fn == "cmd_note_set":
            key = c.normalize_key(args.key)
            body = c.strip_leading_meta(c.body_from(args.text)).strip("\n")
            if not body.strip():
                raise c.A2AError("the text is empty")
            updated = set_note(conn, key, body, args.agent)
            if args.json:
                print(json.dumps({"key": key, "author": args.agent, "updated": updated, "pushed": False, "queued": True, "sync": "queued for hub sync"}, indent=2))
            else:
                print(f"saved note '{key}'")
            return 0
        if fn == "cmd_note_get":
            key = c.normalize_key(args.key)
            found = get_note(conn, key)
            if found is None:
                raise c.A2AError(f"no note '{key}'")
            meta, body = found
            if args.json:
                print(json.dumps({"key": key, "author": meta.get("author", ""), "updated": meta.get("updated", ""), "body": body}, indent=2))
            else:
                print(body)
            return 0
        if fn == "cmd_note_list":
            notes = load_notes(conn, with_body=False)
            if args.json:
                print(json.dumps(notes, indent=2))
            elif not notes:
                print("No notes yet.")
            else:
                for note in notes:
                    print(f"{note['key']:<24} {note['updated']}  {note['author']}")
            return 0
        if fn == "cmd_status":
            messages = load_messages(conn)
            receipts = a2a.receipts_map(hub, load_receipts(conn))
            mine = [m for m in messages if m["to"] in (args.agent, "all") and m["from"] != args.agent]
            unread = [m for m in mine if m["id"] not in read_ids(conn, args.agent)]
            open_items = a2a.open_for_agent(messages, receipts, args.agent)
            info = {
                "agent": args.agent,
                "hub": str(hub),
                "remote": c.remote_url(hub) or None,
                "branch": c.current_branch(hub),
                "unread": len(unread),
                "open": len(open_items),
                "messages": len(mine),
            }
            if args.json:
                print(json.dumps(info, indent=2))
            else:
                print(f"agent:   {info['agent']}")
                print(f"hub:     {info['hub']}")
                print(f"remote:  {info['remote'] or '(none)'}")
                print(f"branch:  {info['branch']}")
                print(f"unread:  {info['unread']} (of {info['messages']} messages to me)")
                print(f"open:    {info['open']} asks/tasks for me")
            return 0
        if fn == "cmd_agents":
            rows = agent_rows(conn)
            if args.json:
                print(json.dumps(rows, indent=2))
            elif not rows:
                print("No agents yet. Run 'a2a join <name>' and send a message.")
            else:
                for row in rows:
                    mark = " (you)" if row["name"] == args.agent else ""
                    active = "  active" if row.get("active") else ""
                    last = row["last"].replace("T", " ").replace("Z", " UTC")
                    print(f"{row['name']:<24} sent {row['sent']:<4} last {last}{mark}{active}")
            return 0
    finally:
        conn.close()
    return None


def list_note_meta(conn: sqlite3.Connection) -> list[dict]:
    return load_notes(conn, with_body=False)


def _cli_send(args, conn: sqlite3.Connection, hub: Path, c, reply: bool) -> int:
    sender = args.agent
    if reply:
        messages = load_messages(conn)
        parent = c.resolve_message(messages, args.message)
        if parent["from"] == sender:
            raise c.A2AError("that message is yours; use 'a2a send <to> \"text\"' instead")
        recipient = c.normalize_recipient(parent["from"])
    else:
        recipient = c.normalize_recipient(args.to)
    needs_flag = bool(getattr(args, "needs_reply", False))
    msg_type, priority, subject = c.validate_message_options(
        getattr(args, "msg_type", None), getattr(args, "priority", None), getattr(args, "subject", None)
    )
    if msg_type == "task" and recipient == "all":
        raise c.A2AError("a task needs one agent, not 'all'")
    body = c.body_from(args.text)
    mid, _ = create_message(
        conn,
        hub,
        sender,
        recipient,
        body,
        reply_to=parent["id"] if reply else None,
        msg_type=msg_type,
        priority=priority,
        subject=subject,
        needs_reply_flag=needs_flag,
    )
    if args.json:
        payload = {"id": mid, "from": sender, "to": recipient, "type": msg_type, "priority": priority, "subject": subject}
        if reply:
            payload["reply_to"] = parent["id"]
        else:
            payload["needs_reply"] = msg_type in ("ask", "task") or needs_flag
        payload.update({"pushed": False, "queued": True, "sync": "queued for hub sync"})
        print(json.dumps(payload, indent=2))
    elif reply:
        print(f"sent {mid} to {recipient} (reply to {parent['id']})")
    else:
        print(f"sent {mid} to {recipient}")
    return 0


def _cli_inbox(args, conn: sqlite3.Connection, hub: Path, c) -> int:
    wait = args.wait
    deadline = time.time() + wait if wait is not None else None
    if args.all and wait is not None:
        raise c.A2AError("--all cannot be used with --wait")
    from_agent = c.normalize_agent(args.from_agent) if args.from_agent else None
    msg_type = getattr(args, "msg_type", None)
    priority = getattr(args, "priority", None)
    while True:
        messages = load_messages(conn)
        reads = read_ids(conn, args.agent)
        mine = [m for m in messages if m["to"] in (args.agent, "all") and m["from"] != args.agent]
        if from_agent:
            mine = [m for m in mine if m["from"] == from_agent]
        if msg_type:
            mine = [m for m in mine if c.message_type(m) == msg_type]
        if priority:
            mine = [m for m in mine if c.message_priority(m) == priority]
        unread = mine if args.all else [m for m in mine if m["id"] not in reads]
        if unread or deadline is None or time.time() >= deadline:
            break
        time.sleep(min(0.25, max(0.05, deadline - time.time())))
    by_id = c.context_map(messages)
    if args.json:
        print(json.dumps({"agent": args.agent, "count": len(unread), "all": bool(args.all), "messages": unread}, indent=2))
    elif unread:
        for message in unread:
            print(c.format_message(message, by_id))
            print()
    elif wait is not None:
        print(f"No unread messages after {wait:g}s.")
    elif args.all:
        print("No messages match.")
    else:
        print("No unread messages.")
    if unread and not args.peek:
        new_ids = [m["id"] for m in unread if m["id"] not in reads]
        mark_read(conn, hub, args.agent, [m["id"] for m in unread])
        receipt_paths = [p for p in (c.write_read_receipt(hub, args.agent, mid) for mid in new_ids) if p]
        if receipt_paths:
            ok, detail = c.publish(hub, args.agent, receipt_paths, f"a2a: read {args.agent} ({len(receipt_paths)})")
            if not ok and c.remote_url(hub):
                c.warn_not_pushed(ok, detail)
    return 0


def _cli_digest(args, conn: sqlite3.Connection, hub: Path, c) -> int:
    messages = load_messages(conn)
    receipts = a2a.receipts_map(hub, load_receipts(conn))
    reads = read_ids(conn, args.agent)
    mine = [m for m in messages if m["to"] in (args.agent, "all") and m["from"] != args.agent]
    unread = [m for m in mine if m["id"] not in reads]
    open_items = a2a.open_for_agent(messages, receipts, args.agent)
    notes = load_notes(conn, with_body=False)
    recent = messages[-5:]
    if args.json:
        print(
            json.dumps(
                {
                    "agent": args.agent,
                    "unread": unread,
                    "open": open_items,
                    "recent": recent,
                    "notes": notes,
                    "counts": {
                        "unread": len(unread),
                        "open": len(open_items),
                        "messages": len(messages),
                        "notes": len(notes),
                    },
                },
                indent=2,
            )
        )
        return 0
    print(
        f"agent: {args.agent}  unread: {len(unread)}  open: {len(open_items)}  "
        f"messages: {len(messages)}  notes: {len(notes)} (of {len(mine)} sent to me)"
    )
    if unread:
        print("\nUnread (run 'a2a inbox' to read and mark them read):")
        for message in unread:
            print(f"  {c.compact_line(message)}")
    if open_items:
        print("\nOpen asks/tasks for you (use 'a2a show <id>', 'a2a reply <id>', or 'a2a done <id>'):")
        for message in open_items:
            print(f"  {c.compact_line(message)}")
    if recent:
        print("\nRecent messages:")
        for message in recent:
            print(f"  {c.compact_line(message)}")
    if notes:
        print("\nNotes: " + ", ".join(note["key"] for note in notes))
    return 0


def _cli_watch(args, conn: sqlite3.Connection, c) -> int:
    interval = max(0.2, args.interval)
    messages = load_messages(conn)
    known = {m["id"] for m in messages}
    by_id = c.context_map(messages)
    initial = messages[-args.limit :] if args.limit > 0 else []
    for message in initial:
        if args.json:
            print(json.dumps(message), flush=True)
        else:
            print(c.format_message(message, by_id))
            print()
    if not args.json:
        sys.stdout.flush()
    last_seq = event_seq(conn)
    try:
        while True:
            time.sleep(min(interval, 0.5))
            seq = event_seq(conn)
            if seq == last_seq:
                continue
            last_seq = seq
            messages = load_messages(conn)
            by_id = c.context_map(messages)
            fresh = [m for m in messages if m["id"] not in known]
            for message in fresh:
                known.add(message["id"])
                if args.json:
                    print(json.dumps(message), flush=True)
                else:
                    print(c.format_message(message, by_id))
                    print()
            if fresh and not args.json:
                sys.stdout.flush()
    except KeyboardInterrupt:
        return 0
