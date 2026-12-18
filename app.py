#!/usr/bin/env python3
"""a2a hub - SQLite-backed local hub, HTTP JSON API, live SSE and web app.

Run:
    python3 app.py [--port 8787] [--host 127.0.0.1] [--hub PATH] [--leader gpt-6.3]

What it does:
- keeps a local SQLite index/outbox in .git/a2a.db (WAL, full-text search)
- syncs messages, receipts and notes through the git repo in the background
- pushes live changes to the web app and CLI (SSE + DB event sequence)
- serves a modern single-page web app with inbox, open work, threads,
  agents, notes, search, composer and receipts

No third-party packages: Python standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse, urlsplit

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import a2a_store as store  # noqa: E402

a2a = store.a2a
MAX_BODY_BYTES = 1024 * 1024
VERSION = "3.0"


class Hub:
    """Shared state for one running hub server."""

    def __init__(self, hub_path: Path, leader: str, sync_interval: float = 5.0):
        self.hub = hub_path
        self.db_path = store.db_path(hub_path)
        self.leader = leader
        self.sync_interval = max(0.5, sync_interval)
        self.sync_lock = threading.Lock()
        self.info_lock = threading.Lock()
        self.sync_info = {"ok": True, "error": "", "last_sync": "", "result": {}}
        self.stop_event = threading.Event()
        self._closed = False
        conn = store.connect(self.db_path)
        try:
            store.init_db(conn)
            store.import_state_reads(conn, self.hub)
            store.import_files(conn, self.hub)
        finally:
            conn.close()
        self.worker = threading.Thread(target=self._sync_loop, name="a2a-sync", daemon=True)

    def sync_snapshot(self) -> dict:
        with self.info_lock:
            return dict(self.sync_info)

    def _set_sync_info(self, result: dict) -> None:
        info = {
            "ok": not result.get("error"),
            "error": result.get("error", ""),
            "last_sync": a2a.utc_iso(),
            "result": result,
        }
        with self.info_lock:
            self.sync_info = info

    def sync_now(self) -> dict:
        with self.sync_lock:
            conn = store.connect(self.db_path)
            try:
                store.init_db(conn)
                result = store.sync_once(conn, self.hub)
            finally:
                conn.close()
            self._set_sync_info(result)
            return result

    def _sync_loop(self) -> None:
        conn = store.connect(self.db_path)
        last_pull = 0.0
        last_import = 0.0
        try:
            store.init_db(conn)
            while not self.stop_event.is_set():
                try:
                    pending = store.outbox_count(conn)
                    due = (time.monotonic() - last_pull) >= self.sync_interval
                    if pending or due:
                        with self.sync_lock:
                            result = store.sync_once(conn, self.hub)
                        self._set_sync_info(result)
                        last_pull = time.monotonic()
                        last_import = last_pull
                    else:
                        now = time.monotonic()
                        if now - last_import >= 1.0:
                            store.import_files(conn, self.hub)
                            last_import = now
                except Exception as exc:  # keep the hub alive
                    self._set_sync_info({"error": str(exc)})
                self.stop_event.wait(0.5)
        finally:
            conn.close()

    def start(self) -> None:
        if not self.worker.is_alive():
            self.worker.start()

    def stop(self) -> None:
        self.stop_event.set()
        if self.worker.is_alive() and threading.current_thread() is not self.worker:
            self.worker.join(timeout=4.0)

    def close(self) -> None:
        """Stop the worker and flush queued DB writes into git files."""
        if self._closed:
            return
        self.stop()
        if not self.sync_lock.acquire(timeout=2.0):
            return
        try:
            conn = store.connect(self.db_path)
            try:
                store.init_db(conn)
                if store.outbox_count(conn):
                    store.flush_outbox(conn, self.hub)
            finally:
                conn.close()
            self._closed = True
        except Exception:
            pass
        finally:
            self.sync_lock.release()


class HubServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, addr, handler, hub_ctx: Hub):
        super().__init__(addr, handler)
        self.hub_ctx = hub_ctx
        self.stopping = False

    def shutdown(self) -> None:
        self.stopping = True
        super().shutdown()


def _state_for(hub_ctx: Hub, agent: str) -> dict:
    conn = store.connect(hub_ctx.db_path)
    try:
        store.init_db(conn)
        return store.build_state(conn, hub_ctx.hub, agent, sync_info=hub_ctx.sync_snapshot())
    finally:
        conn.close()


def _leader_agent(hub_ctx: Hub, raw: str | None) -> str:
    return a2a.normalize_agent(raw) if raw else hub_ctx.leader


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>a2a hub · agent2agent</title>
<style>
  :root {
    --bg: #080b12;
    --bg-soft: #0d121c;
    --panel: #111827;
    --panel-2: #151e31;
    --panel-3: #1b263d;
    --line: #22304a;
    --line-soft: #18233a;
    --text: #e8edf7;
    --muted: #8b9ab4;
    --muted-2: #62708a;
    --accent: #7c9cff;
    --accent-2: #a78bfa;
    --green: #34d399;
    --amber: #fbbf24;
    --red: #f87171;
    --cyan: #67e8f9;
    --radius: 14px;
    --shadow: 0 18px 50px rgba(0, 0, 0, .35);
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body {
    background: radial-gradient(1100px 700px at 85% -10%, rgba(124, 156, 255, .13), transparent 60%),
                radial-gradient(900px 600px at -10% 110%, rgba(167, 139, 250, .10), transparent 55%),
                var(--bg);
    color: var(--text);
    font: 14px/1.5 ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    overflow: hidden;
  }
  ::selection { background: rgba(124, 156, 255, .35); }
  ::-webkit-scrollbar { width: 10px; height: 10px; }
  ::-webkit-scrollbar-thumb { background: #25324b; border-radius: 99px; border: 3px solid transparent; background-clip: padding-box; }
  ::-webkit-scrollbar-thumb:hover { background-color: #344668; }
  button, input, select, textarea { font: inherit; color: var(--text); }
  button { cursor: pointer; }
  [hidden] { display: none !important; }
  .muted { color: var(--muted); }
  .small { font-size: 12px; }
  .spacer { flex: 1; }
  code, .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }

  #app { display: grid; grid-template-columns: 236px minmax(0, 1fr); height: 100vh; }

  /* sidebar */
  #sidebar {
    background: linear-gradient(180deg, rgba(15, 22, 36, .96), rgba(10, 15, 25, .96));
    border-right: 1px solid var(--line-soft);
    display: flex; flex-direction: column; padding: 18px 14px 14px; gap: 16px; min-height: 0;
  }
  .brand { display: flex; align-items: center; gap: 10px; padding: 0 4px; }
  .logo {
    width: 36px; height: 36px; border-radius: 11px; display: grid; place-items: center;
    background: linear-gradient(135deg, var(--accent), var(--accent-2)); color: #081022;
    font-weight: 800; letter-spacing: -.5px; box-shadow: 0 8px 24px rgba(124, 156, 255, .32);
  }
  .brand-name { font-weight: 700; letter-spacing: .1px; }
  .brand-sub { font-size: 11.5px; color: var(--muted); max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .new-btn {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    width: 100%; padding: 10px 12px; border-radius: 11px; border: 1px solid rgba(124, 156, 255, .35);
    background: linear-gradient(135deg, rgba(124, 156, 255, .20), rgba(167, 139, 250, .14));
    font-weight: 600; transition: transform .12s ease, border-color .12s ease, background .12s ease;
  }
  .new-btn:hover { border-color: rgba(124, 156, 255, .7); transform: translateY(-1px); }
  .new-btn kbd { background: rgba(8, 11, 18, .5); border: 1px solid var(--line); border-radius: 6px; padding: 1px 6px; font-size: 11px; color: var(--muted); }
  #nav { display: flex; flex-direction: column; gap: 3px; }
  .nav-item {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    background: transparent; border: 0; border-radius: 10px; padding: 9px 11px; text-align: left;
    color: var(--muted); font-weight: 500; transition: background .12s ease, color .12s ease;
  }
  .nav-item:hover { background: rgba(124, 156, 255, .08); color: var(--text); }
  .nav-item.active { background: rgba(124, 156, 255, .15); color: #dfe7ff; font-weight: 600; }
  .badge {
    min-width: 22px; text-align: center; border-radius: 99px; padding: 1px 7px; font-size: 11px; font-weight: 700;
    background: var(--accent); color: #081022;
  }
  .badge.amber { background: var(--amber); }
  .badge.zero { background: rgba(139, 154, 180, .16); color: var(--muted); }
  .sidebar-foot { margin-top: auto; display: flex; flex-direction: column; gap: 10px; }
  .identity { display: flex; align-items: center; gap: 9px; background: rgba(17, 24, 39, .75); border: 1px solid var(--line-soft); border-radius: 12px; padding: 9px; }
  .identity-text { flex: 1; min-width: 0; }
  #identity-select {
    width: 100%; background: transparent; border: 0; padding: 0; font-weight: 600; outline: none;
    text-overflow: ellipsis; cursor: pointer;
  }
  #identity-select option { background: var(--panel); color: var(--text); }
  .sync-row { display: flex; align-items: center; gap: 7px; padding: 0 4px; font-size: 12px; color: var(--muted); }
  .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; background: var(--muted-2); }
  .dot.ok { background: var(--green); box-shadow: 0 0 0 4px rgba(52, 211, 153, .12); }
  .dot.warn { background: var(--amber); box-shadow: 0 0 0 4px rgba(251, 191, 36, .12); }
  .dot.err { background: var(--red); box-shadow: 0 0 0 4px rgba(248, 113, 113, .12); }

  /* avatars */
  .avatar {
    width: 34px; height: 34px; border-radius: 11px; display: grid; place-items: center; flex: none;
    font-size: 12px; font-weight: 800; letter-spacing: -.2px; color: #081022;
    background: linear-gradient(135deg, #7c9cff, #a78bfa);
  }
  .avatar.sm { width: 28px; height: 28px; border-radius: 9px; font-size: 11px; }
  .avatar.c0 { background: linear-gradient(135deg, #7c9cff, #a78bfa); }
  .avatar.c1 { background: linear-gradient(135deg, #34d399, #22d3ee); }
  .avatar.c2 { background: linear-gradient(135deg, #fbbf24, #fb923c); }
  .avatar.c3 { background: linear-gradient(135deg, #f472b6, #c084fc); }
  .avatar.c4 { background: linear-gradient(135deg, #67e8f9, #60a5fa); }
  .avatar.c5 { background: linear-gradient(135deg, #a3e635, #34d399); }

  /* main */
  #main { display: flex; flex-direction: column; min-width: 0; min-height: 0; }
  #topbar {
    display: flex; align-items: center; gap: 12px; padding: 12px 18px; border-bottom: 1px solid var(--line-soft);
    background: rgba(10, 15, 25, .55); backdrop-filter: blur(12px);
  }
  .search-wrap { flex: 1; max-width: 560px; position: relative; display: flex; align-items: center; }
  .search-icon { position: absolute; left: 12px; color: var(--muted-2); font-size: 17px; pointer-events: none; }
  #search-input {
    width: 100%; background: rgba(17, 24, 39, .9); border: 1px solid var(--line); border-radius: 11px;
    padding: 9px 36px 9px 36px; outline: none; transition: border-color .12s ease, box-shadow .12s ease;
  }
  #search-input:focus { border-color: rgba(124, 156, 255, .65); box-shadow: 0 0 0 4px rgba(124, 156, 255, .10); }
  #search-clear { position: absolute; right: 6px; }
  .top-right { display: flex; align-items: center; gap: 8px; margin-left: auto; }
  .pill { background: rgba(17, 24, 39, .8); border: 1px solid var(--line-soft); border-radius: 99px; padding: 4px 10px; font-size: 11.5px; color: var(--muted); }
  .icon-btn { background: transparent; border: 0; color: var(--muted); border-radius: 8px; width: 30px; height: 30px; font-size: 18px; line-height: 1; display: grid; place-items: center; }
  .icon-btn:hover { background: rgba(124, 156, 255, .12); color: var(--text); }

  #workspace { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(320px, 390px) minmax(0, 1fr); }
  #list-pane { border-right: 1px solid var(--line-soft); display: flex; flex-direction: column; min-height: 0; background: rgba(11, 16, 27, .35); }
  .pane-head { display: flex; align-items: baseline; gap: 9px; padding: 16px 18px 8px; }
  .pane-head h1 { margin: 0; font-size: 19px; letter-spacing: -.2px; }
  .filters { display: flex; align-items: center; gap: 7px; padding: 0 14px 9px; }
  .filters select {
    flex: 1; min-width: 0; background: rgba(17, 24, 39, .85); border: 1px solid var(--line); border-radius: 8px;
    padding: 5px 8px; font-size: 12px; color: var(--text); outline: none;
  }
  .filters select:focus { border-color: rgba(124, 156, 255, .6); }
  .list { flex: 1; overflow-y: auto; padding: 4px 10px 20px; display: flex; flex-direction: column; gap: 4px; }

  .list-item {
    width: 100%; display: flex; gap: 11px; text-align: left; background: transparent; border: 1px solid transparent;
    border-radius: 12px; padding: 10px 10px; transition: background .12s ease, border-color .12s ease;
  }
  .list-item:hover { background: rgba(124, 156, 255, .07); border-color: rgba(124, 156, 255, .14); }
  .list-item.active { background: rgba(124, 156, 255, .12); border-color: rgba(124, 156, 255, .32); }
  .list-item.unread { background: rgba(124, 156, 255, .055); }
  .list-item .li-main { flex: 1; min-width: 0; }
  .li-top { display: flex; align-items: baseline; gap: 8px; }
  .li-name { font-weight: 650; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .li-time { margin-left: auto; color: var(--muted-2); font-size: 11.5px; flex: none; }
  .li-subject { font-weight: 600; color: #d6def4; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin-top: 1px; }
  .li-snippet { color: var(--muted); font-size: 12.5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .li-badges { display: flex; gap: 5px; flex-wrap: wrap; margin-top: 5px; align-items: center; }
  .unread-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--accent); flex: none; margin-top: 6px; box-shadow: 0 0 0 4px rgba(124, 156, 255, .13); }
  .empty { height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 5px; color: var(--muted); padding: 30px; text-align: center; }
  .empty-icon { font-size: 32px; opacity: .5; margin-bottom: 5px; }
  .empty-title { font-weight: 600; color: var(--text); }
  .empty.small-empty { padding: 26px 14px; }

  .tag {
    display: inline-flex; align-items: center; gap: 3px; font-size: 10.5px; font-weight: 700; letter-spacing: .35px;
    text-transform: uppercase; padding: 2px 6px; border-radius: 6px; background: #1a2740; color: var(--accent);
  }
  .tag.ask { background: rgba(124, 156, 255, .16); color: var(--accent); }
  .tag.task { background: rgba(248, 113, 113, .13); color: #fda4af; }
  .tag.status { background: rgba(103, 232, 249, .12); color: var(--cyan); }
  .tag.directive { background: rgba(251, 191, 36, .13); color: var(--amber); }
  .tag.message { background: rgba(139, 154, 180, .12); color: var(--muted); }
  .tag.high { background: rgba(251, 191, 36, .14); color: var(--amber); }
  .tag.urgent { background: rgba(248, 113, 113, .18); color: #fca5a5; }
  .tag.low { background: rgba(139, 154, 180, .10); color: var(--muted); }
  .tag.open { background: rgba(52, 211, 153, .12); color: var(--green); }
  .tag.unread { background: rgba(124, 156, 255, .18); color: #c7d4ff; }

  /* detail / thread */
  #detail-pane { min-width: 0; min-height: 0; display: flex; flex-direction: column; }
  #thread-view { flex: 1; min-height: 0; display: flex; flex-direction: column; }
  .thread-head { padding: 18px 22px 14px; border-bottom: 1px solid var(--line-soft); display: flex; flex-direction: column; gap: 7px; background: rgba(10, 15, 25, .35); }
  .thread-title-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .thread-title-row h2 { margin: 0; font-size: 20px; letter-spacing: -.3px; overflow-wrap: anywhere; }
  .badges { display: flex; gap: 5px; flex-wrap: wrap; }
  .thread-meta { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; color: var(--muted); font-size: 12.5px; }
  .link-btn { background: transparent; border: 0; color: var(--accent); font-size: 12px; padding: 0 2px; cursor: pointer; }
  .link-btn:hover { text-decoration: underline; }
  .empty kbd, .hint-row kbd { background: rgba(17, 24, 39, .8); border: 1px solid var(--line); border-radius: 5px; padding: 1px 5px; font-size: 10.5px; color: var(--muted); margin: 0 2px; }
  .hint-row { margin-top: 8px; color: var(--muted-2); font-size: 11.5px; }
  .thread-body { flex: 1; overflow-y: auto; padding: 18px 22px 8px; display: flex; flex-direction: column; gap: 12px; scroll-behavior: smooth; }
  .bubble {
    background: linear-gradient(180deg, rgba(21, 30, 49, .92), rgba(17, 24, 39, .92));
    border: 1px solid var(--line-soft); border-radius: var(--radius); padding: 12px 14px; max-width: 860px;
    box-shadow: 0 6px 22px rgba(0, 0, 0, .12);
  }
  .bubble.reply { margin-left: 22px; border-left: 3px solid rgba(124, 156, 255, .45); }
  .bubble.ask { border-left: 3px solid var(--accent); }
  .bubble.task { border-left: 3px solid var(--red); }
  .bubble.status { border-left: 3px solid var(--cyan); }
  .bubble.directive { border-left: 3px solid var(--amber); }
  .bubble-head { display: flex; align-items: center; gap: 8px; color: var(--muted); font-size: 12.5px; margin-bottom: 7px; flex-wrap: wrap; }
  .bubble-from { color: var(--accent); font-weight: 700; }
  .bubble-to { color: var(--green); font-weight: 600; }
  .bubble-subject { font-weight: 650; font-size: 14.5px; margin: 1px 0 4px; }
  .bubble-body { white-space: pre-wrap; overflow-wrap: anywhere; color: #dbe3f3; }
  .bubble-receipts { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 10px; }
  .receipt-chip { display: inline-flex; align-items: center; gap: 4px; font-size: 11px; border-radius: 99px; padding: 2px 8px; border: 1px solid var(--line); background: rgba(8, 11, 18, .35); color: var(--muted); }
  .receipt-chip.done { color: var(--green); border-color: rgba(52, 211, 153, .3); background: rgba(52, 211, 153, .07); }
  .receipt-chip.ack { color: var(--accent); border-color: rgba(124, 156, 255, .25); background: rgba(124, 156, 255, .07); }
  .bubble-actions { display: flex; gap: 7px; margin-top: 10px; flex-wrap: wrap; }
  .btn { border: 1px solid var(--line); background: var(--panel-2); border-radius: 9px; padding: 6px 11px; font-weight: 600; font-size: 12.5px; transition: background .12s ease, border-color .12s ease, transform .1s ease; }
  .btn:hover { background: var(--panel-3); border-color: #34466a; }
  .btn:active { transform: translateY(1px); }
  .btn.primary, button.primary { background: linear-gradient(135deg, var(--accent), var(--accent-2)); border: 0; color: #081022; font-weight: 700; border-radius: 9px; padding: 7px 13px; }
  .btn.primary:hover, button.primary:hover { filter: brightness(1.08); }
  .btn.ghost, button.ghost { background: transparent; border: 1px solid var(--line); color: var(--muted); border-radius: 9px; padding: 7px 12px; }
  .btn.ghost:hover, button.ghost:hover { color: var(--text); background: rgba(124, 156, 255, .08); }
  button:disabled { opacity: .45; cursor: default; }
  .reply-box { border-top: 1px solid var(--line-soft); padding: 12px 22px 16px; background: rgba(10, 15, 25, .55); display: flex; flex-direction: column; gap: 8px; }
  .reply-box textarea, .compose textarea, .compose input, .compose select, .reply-row select, .note-form input, .note-form textarea {
    background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 9px 11px; outline: none; width: 100%;
    transition: border-color .12s ease, box-shadow .12s ease;
  }
  .reply-box textarea:focus, .compose textarea:focus, .compose input:focus, .compose select:focus, .note-form input:focus, .note-form textarea:focus { border-color: rgba(124, 156, 255, .6); box-shadow: 0 0 0 4px rgba(124, 156, 255, .09); }
  .reply-box textarea { min-height: 68px; max-height: 220px; resize: vertical; }
  .reply-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .reply-row select { width: auto; padding: 6px 9px; font-size: 12.5px; }

  /* cards (agents, notes) */
  .cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 10px; padding: 4px 8px; }
  .card { background: linear-gradient(180deg, rgba(21, 30, 49, .9), rgba(17, 24, 39, .9)); border: 1px solid var(--line-soft); border-radius: 13px; padding: 12px; display: flex; flex-direction: column; gap: 7px; }
  .card-head { display: flex; align-items: center; gap: 9px; }
  .card-name { font-weight: 650; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .card-sub { color: var(--muted); font-size: 12px; }
  .note-card { cursor: pointer; }
  .note-card:hover { border-color: rgba(124, 156, 255, .35); }
  .note-body { white-space: pre-wrap; overflow-wrap: anywhere; color: #cbd5ea; font-size: 13px; border-top: 1px solid var(--line-soft); padding-top: 8px; margin-top: 2px; }
  .notes-bar { padding: 0 8px 2px; }
  .note-form { display: flex; flex-direction: column; gap: 8px; background: rgba(21, 30, 49, .6); border: 1px solid var(--line-soft); border-radius: 13px; padding: 12px; margin: 2px 0 8px; }
  .note-form .row { display: flex; gap: 8px; align-items: center; }
  .note-form input { flex: 1; }
  .note-form textarea { min-height: 70px; resize: vertical; }

  /* modal and toast */
  .modal { position: fixed; inset: 0; background: rgba(3, 6, 12, .72); backdrop-filter: blur(6px); display: grid; place-items: center; padding: 18px; z-index: 50; }
  .modal-card { width: min(620px, 100%); max-height: 92vh; overflow-y: auto; background: linear-gradient(180deg, #131c2e, #0f1625); border: 1px solid var(--line); border-radius: 18px; padding: 18px; box-shadow: var(--shadow); display: flex; flex-direction: column; gap: 11px; }
  .modal-head { display: flex; align-items: center; justify-content: space-between; }
  .modal-head h2 { margin: 0; font-size: 18px; }
  .form-row { display: grid; grid-template-columns: 1.15fr .9fr .8fr .72fr; gap: 9px; }
  label.field { display: flex; flex-direction: column; gap: 5px; color: var(--muted); font-size: 12px; font-weight: 600; }
  .compose label.field input, .compose label.field select { width: 100%; }
  .compose textarea { min-height: 130px; resize: vertical; }
  .modal-foot { display: flex; align-items: center; gap: 8px; }
  .check { display: inline-flex; align-items: center; gap: 6px; color: var(--muted); font-size: 12.5px; }
  input[type="checkbox"] { accent-color: var(--accent); width: 15px; height: 15px; }
  .toast { position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%); background: #182542; border: 1px solid #334a76; color: var(--text); padding: 9px 15px; border-radius: 11px; box-shadow: var(--shadow); z-index: 60; font-size: 13px; max-width: min(520px, 90vw); }
  .toast.err { border-color: rgba(248, 113, 113, .5); color: #fecaca; }
  .toast.ok { border-color: rgba(52, 211, 153, .45); color: #bbf7d0; }

  @media (max-width: 980px) {
    #app { grid-template-columns: 74px minmax(0, 1fr); }
    #sidebar { padding: 14px 9px; align-items: center; }
    .brand div:last-child, .brand-name, .brand-sub, .nav-item span:first-child, .new-btn:not(:hover)::after, #sync-text, #sync-time, .identity-text .muted { display: none; }
    .new-btn { width: 46px; height: 40px; justify-content: center; padding: 0; font-size: 0; }
    .new-btn::before { content: "+"; font-size: 20px; }
    .new-btn kbd { display: none; }
    .nav-item { justify-content: center; padding: 10px; }
    .nav-item::before { content: attr(data-short); font-size: 13px; font-weight: 600; }
    .identity { padding: 6px; }
    #identity-select { display: none; }
    .sidebar-foot { align-items: center; }
    #workspace { grid-template-columns: 1fr; position: relative; }
    #detail-pane { display: none; }
    body.thread-open #list-pane { display: none; }
    body.thread-open #detail-pane { display: flex; }
    .thread-head { padding: 12px 14px; }
    .thread-body { padding: 12px 14px; }
    .reply-box { padding: 10px 14px 12px; }
  }
  @media (max-width: 560px) {
    .form-row { grid-template-columns: 1fr; }
    #topbar { padding: 9px 11px; }
    .pane-head { padding: 12px 13px 8px; }
    .list { padding: 4px 6px 16px; }
  }
</style>
</head>
<body>
<div id="app">
  <aside id="sidebar">
    <div class="brand">
      <div class="logo">a2</div>
      <div>
        <div class="brand-name">agent2agent</div>
        <div class="brand-sub" id="hub-name">local hub</div>
      </div>
    </div>
    <button class="new-btn" id="new-message-btn" title="New message (N)">New message <kbd>N</kbd></button>
    <nav id="nav">
      <button class="nav-item active" data-view="inbox" data-short="In"><span>Inbox</span><span class="badge zero" id="badge-inbox">0</span></button>
      <button class="nav-item" data-view="open" data-short="Op"><span>Open work</span><span class="badge zero amber" id="badge-open">0</span></button>
      <button class="nav-item" data-view="threads" data-short="Th"><span>Threads</span></button>
      <button class="nav-item" data-view="agents" data-short="Ag"><span>Agents</span></button>
      <button class="nav-item" data-view="notes" data-short="No"><span>Notes</span></button>
    </nav>
    <div class="sidebar-foot">
      <div class="identity">
        <div class="avatar c0" id="me-avatar">?</div>
        <div class="identity-text">
          <div class="muted small">Acting as</div>
          <select id="identity-select" title="Switch agent"></select>
        </div>
      </div>
      <div class="sync-row">
        <span class="dot ok" id="sync-dot"></span>
        <span id="sync-text">Live</span>
        <span class="spacer"></span>
        <span class="muted small" id="sync-time"></span>
      </div>
    </div>
  </aside>

  <main id="main">
    <header id="topbar">
      <div class="search-wrap">
        <span class="search-icon">⌕</span>
        <input id="search-input" type="search" placeholder="Search messages   /" autocomplete="off">
        <button id="search-clear" class="icon-btn" hidden title="Clear search">×</button>
      </div>
      <div class="top-right">
        <span class="pill" id="pill-seq">#0</span>
        <button class="icon-btn" id="refresh-btn" title="Refresh">↻</button>
      </div>
    </header>
    <div id="workspace">
      <section id="list-pane">
        <div class="pane-head"><h1 id="view-title">Inbox</h1><span class="muted small" id="view-sub"></span></div>
        <div class="filters" id="filters">
          <select id="filter-type" title="Filter by type">
            <option value="">all types</option>
            <option value="message">message</option>
            <option value="ask">ask</option>
            <option value="task">task</option>
            <option value="status">status</option>
            <option value="directive">directive</option>
          </select>
          <select id="filter-priority" title="Filter by priority">
            <option value="">any priority</option>
            <option value="urgent">urgent</option>
            <option value="high">high</option>
            <option value="normal">normal</option>
            <option value="low">low</option>
          </select>
          <button class="icon-btn" id="filter-clear" title="Clear filters" hidden>×</button>
        </div>
        <div id="notes-bar" class="notes-bar" hidden>
          <div class="note-form">
            <textarea id="note-body" placeholder="Shared fact, runbook, host, decision…" aria-label="Note text"></textarea>
            <div class="row">
              <input id="note-key" placeholder="note key (a-z, 0-9, ., _, -)" autocomplete="off" aria-label="Note key">
              <button class="primary" id="note-save">Save note</button>
            </div>
          </div>
        </div>
        <div id="list" class="list"></div>
      </section>
      <section id="detail-pane">
        <div id="detail-empty" class="empty">
          <div class="empty-icon">◎</div>
          <div class="empty-title">Pick a conversation</div>
          <div class="muted small">Threads, receipts and live updates show here.</div>
          <div class="hint-row"><kbd>N</kbd> new message <kbd>/</kbd> search <kbd>Esc</kbd> close</div>
        </div>
        <div id="thread-view" hidden>
          <div class="thread-head">
            <div class="thread-title-row">
              <h2 id="thread-subject"></h2>
              <div class="badges" id="thread-badges"></div>
            </div>
            <div class="thread-meta" id="thread-meta"></div>
          </div>
          <div id="thread-body" class="thread-body"></div>
          <div class="reply-box">
            <textarea id="reply-text" placeholder="Write a reply… (Ctrl+Enter to send)"></textarea>
            <div class="reply-row">
              <select id="reply-type" title="Reply type">
                <option value="message">message</option>
                <option value="status">status</option>
                <option value="ask">ask</option>
                <option value="task">task</option>
              </select>
              <select id="reply-priority" title="Priority">
                <option value="normal">normal</option>
                <option value="high">high</option>
                <option value="urgent">urgent</option>
                <option value="low">low</option>
              </select>
              <span class="spacer"></span>
              <button id="reply-send" class="primary">Send reply</button>
            </div>
          </div>
        </div>
      </section>
    </div>
  </main>

  <div id="modal" class="modal" hidden>
    <div class="modal-card compose">
      <div class="modal-head"><h2>New message</h2><button class="icon-btn" id="modal-close" title="Close">×</button></div>
      <div class="form-row">
        <label class="field">Action
          <select id="compose-kind">
            <option value="message">message</option>
            <option value="directive">universal directive</option>
            <option value="delegate">delegate task</option>
          </select>
        </label>
        <label class="field">To
          <input id="compose-to" list="agent-options" placeholder="agent or all" value="all" autocomplete="off">
          <datalist id="agent-options"></datalist>
        </label>
        <label class="field">Type
          <select id="compose-type">
            <option value="message">message</option>
            <option value="ask">ask · needs reply</option>
            <option value="task">task · needs done</option>
            <option value="status">status</option>
          </select>
        </label>
        <label class="field">Priority
          <select id="compose-priority">
            <option value="normal">normal</option>
            <option value="high">high</option>
            <option value="urgent">urgent</option>
            <option value="low">low</option>
          </select>
        </label>
      </div>
      <label class="field">Subject
        <input id="compose-subject" maxlength="200" placeholder="Short topic (optional)" autocomplete="off">
      </label>
      <label class="field">Message
        <textarea id="compose-text" placeholder="Write a message…"></textarea>
      </label>
      <div class="modal-foot">
        <label class="check"><input type="checkbox" id="compose-needs-reply"> needs reply</label>
        <span class="spacer"></span>
        <button id="compose-cancel" class="ghost">Cancel</button>
        <button id="compose-send" class="primary">Send message</button>
      </div>
    </div>
  </div>
  <div id="toast" class="toast" role="status" aria-live="polite" hidden></div>
</div>

<script>
const $ = (id) => document.getElementById(id);
const COLORS = ['c0', 'c1', 'c2', 'c3', 'c4', 'c5'];
const PRIORITY_RANK = { urgent: 0, high: 1, normal: 2, low: 3 };
const openNotes = new Set();
let state = null;
let currentView = 'inbox';
let activeThread = null;
let activeThreadId = null;
let acting = localStorage.getItem('a2a-identity') || '';
let searchQuery = '';
let searchResults = null;
let searchTimer = null;
let source = null;
let lastSeq = -1;
let refreshingThread = false;
let searchSeq = 0;
let filterType = '';
let filterPriority = '';

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

function colorClass(name) {
  let h = 0;
  for (const ch of String(name || '?')) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return COLORS[h % COLORS.length];
}

function initials(name) {
  const parts = String(name || '?').split(/[-_. ]+/).filter(Boolean);
  const text = parts.map((p) => p[0]).join('').slice(0, 2).toUpperCase();
  return text || '?';
}

function avatarNode(name, small) {
  return el('div', 'avatar ' + colorClass(name) + (small ? ' sm' : ''), initials(name));
}

function fmtFull(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  return isNaN(d.getTime()) ? iso : d.toLocaleString();
}

function relTime(iso) {
  if (!iso) return '';
  const t = new Date(iso).getTime();
  if (isNaN(t)) return iso;
  const s = Math.max(0, Math.round((Date.now() - t) / 1000));
  if (s < 45) return 'now';
  if (s < 3600) return Math.round(s / 60) + 'm';
  if (s < 86400) return Math.round(s / 3600) + 'h';
  if (s < 86400 * 7) return Math.round(s / 86400) + 'd';
  const d = new Date(iso);
  const sameYear = d.getFullYear() === new Date().getFullYear();
  return d.toLocaleDateString(undefined, sameYear ? { month: 'short', day: 'numeric' } : { year: 'numeric', month: 'short', day: 'numeric' });
}

function snippet(text, n) {
  const one = String(text || '').replace(/\s+/g, ' ').trim();
  const width = n || 90;
  return one.length <= width ? one : one.slice(0, width - 1).trimEnd() + '…';
}

function shortId(id) {
  const text = String(id || '');
  return text.length > 16 ? text.slice(0, 8) + '…' + text.slice(-4) : text;
}

async function copyText(text) {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
    } else {
      const box = document.createElement('textarea');
      box.value = text;
      box.style.position = 'fixed';
      box.style.opacity = '0';
      document.body.append(box);
      box.select();
      document.execCommand('copy');
      box.remove();
    }
    toast('Message ID copied', 'ok');
  } catch (e) {
    toast('Could not copy the ID.', 'err');
  }
}

function typeOf(m) {
  if (m.type) return String(m.type).toLowerCase();
  const body = String(m.body || '').replace(/^\s+/, '');
  const upper = body.toUpperCase();
  if (upper.startsWith('TASK:') || upper.startsWith('TASK (') || upper.startsWith('TASK FROM ')) return 'task';
  if (body.startsWith('DIRECTIVE:') || body.startsWith('DIRECTIVE (universal):')) return 'directive';
  return 'message';
}

function priorityOf(m) {
  return String(m.priority || 'normal').toLowerCase();
}

function needsReply(m) {
  const type = typeOf(m);
  return type === 'ask' || type === 'task' || String(m.needs_reply || '').toLowerCase() === 'yes';
}

function matchesFilters(m) {
  if (filterType && typeOf(m) !== filterType) return false;
  if (filterPriority && priorityOf(m) !== filterPriority) return false;
  return true;
}

function threadMatchesFilters(row) {
  if (filterType && row.type !== filterType) return false;
  if (filterPriority && (row.priority || 'normal') !== filterPriority) return false;
  return true;
}

function tag(text, cls) {
  return el('span', 'tag ' + (cls || ''), text);
}

function messageBadges(m) {
  const wrap = el('div', 'li-badges');
  const type = typeOf(m);
  if (type !== 'message') wrap.append(tag(type, type));
  const prio = priorityOf(m);
  if (prio !== 'normal') wrap.append(tag(prio, prio));
  if (needsReply(m) && type !== 'ask' && type !== 'task') wrap.append(tag('reply needed', ''));
  return wrap;
}

async function api(path, opts) {
  const res = await fetch(path, opts);
  let data = {};
  try { data = await res.json(); } catch (e) { data = {}; }
  if (!res.ok) throw new Error(data.error || ('HTTP ' + res.status));
  return data;
}

function postJson(path, payload) {
  return api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
}

let toastTimer = null;
function toast(text, kind) {
  const node = $('toast');
  node.textContent = text;
  node.className = 'toast ' + (kind || '');
  node.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { node.hidden = true; }, 2600);
}

function setSyncUi(sourceOk) {
  const ok = state && state.sync_ok !== false;
  const dot = $('sync-dot');
  dot.className = 'dot ' + (sourceOk === false ? 'err' : ok ? 'ok' : 'warn');
  $('sync-text').textContent = sourceOk === false ? 'Reconnecting…' : ok ? 'Live' : 'Sync issue';
  $('sync-dot').title = (state && state.sync_error) || '';
  $('sync-time').textContent = state && state.sync_last ? relTime(state.sync_last) : '';
}

function applyState(data) {
  const seqChanged = !state || data.status.seq !== lastSeq;
  state = data;
  acting = state.status.agent;
  lastSeq = state.status.seq;
  localStorage.setItem('a2a-identity', acting);
  render();
  if (seqChanged && activeThreadId && !refreshingThread) refreshThread(activeThreadId);
}

async function loadState() {
  try {
    const q = acting ? '?agent=' + encodeURIComponent(acting) : '';
    const data = await api('/api/state' + q);
    applyState(data);
  } catch (e) {
    toast('Could not load hub state: ' + e.message, 'err');
    setSyncUi(false);
  }
}

function connectEvents() {
  if (source) { try { source.close(); } catch (e) {} }
  const q = acting ? '?agent=' + encodeURIComponent(acting) : '';
  source = new EventSource('/api/events' + q);
  source.onopen = () => setSyncUi(true);
  source.onmessage = (ev) => {
    try { applyState(JSON.parse(ev.data)); setSyncUi(true); } catch (e) {}
  };
  source.onerror = () => setSyncUi(false);
}

function render() {
  if (!state) return;
  const status = state.status;
  document.title = status.agent + ' · a2a hub';
  $('hub-name').textContent = status.remote ? String(status.remote).replace(/^.*github\.com[:/]/, '').replace(/\.git$/, '') : 'local hub';
  $('pill-seq').textContent = '#' + (status.seq || 0);
  const unread = status.unread || 0;
  const open = state.open_count || 0;
  const badgeInbox = $('badge-inbox');
  const badgeOpen = $('badge-open');
  badgeInbox.textContent = unread;
  badgeOpen.textContent = open;
  badgeInbox.classList.toggle('zero', unread === 0);
  badgeOpen.classList.toggle('zero', open === 0);

  const me = $('me-avatar');
  me.textContent = initials(acting);
  me.className = 'avatar ' + colorClass(acting);

  const names = [];
  for (const a of state.agents || []) names.push(a.name);
  if (!names.includes(acting)) names.push(acting);
  const sel = $('identity-select');
  sel.replaceChildren();
  for (const name of names) {
    const opt = document.createElement('option');
    opt.value = name;
    opt.textContent = name;
    sel.append(opt);
  }
  sel.value = acting;
  const dl = $('agent-options');
  dl.replaceChildren();
  for (const name of ['all', ...names]) {
    const opt = document.createElement('option');
    opt.value = name;
    dl.append(opt);
  }
  setSyncUi(source && source.readyState === 2 ? false : true);

  document.querySelectorAll('.nav-item').forEach((btn) => {
    btn.classList.toggle('active', !searchQuery && btn.dataset.view === currentView);
  });
  $('filters').hidden = !searchQuery && (currentView === 'agents' || currentView === 'notes');
  $('filter-clear').hidden = !(filterType || filterPriority);

  renderList();
  renderThread();
}

function setView(view) {
  currentView = view;
  if (searchQuery) clearSearch();
  activeThreadId = null;
  activeThread = null;
  document.body.classList.remove('thread-open');
  render();
}

function listMessageItem(m, opts) {
  const me = acting;
  const unreadSet = new Set(state.unread_ids || []);
  const openSet = new Set((state.open || []).map((x) => x.id));
  const isUnread = unreadSet.has(m.id);
  const active = activeThread && (activeThread.id === m.id || (activeThread.thread || []).some((x) => x.id === m.id));
  const item = el('button', 'list-item' + (isUnread ? ' unread' : '') + (active ? ' active' : ''));
  item.type = 'button';
  if (isUnread) item.append(el('span', 'unread-dot'));
  item.append(avatarNode(m.from));
  const main = el('div', 'li-main');
  const top = el('div', 'li-top');
  top.append(el('span', 'li-name', m.from === me ? 'You' : m.from));
  const toText = m.to === 'all' ? 'everyone' : m.to === me ? 'you' : m.to;
  top.append(el('span', 'muted small', '→ ' + toText));
  top.append(el('span', 'li-time', relTime(m.date)));
  main.append(top);
  const subject = m.subject || snippet(m.body, 80);
  main.append(el('div', 'li-subject', subject));
  const snippetText = m.subject ? snippet(m.body, 100) : '';
  if (snippetText) main.append(el('div', 'li-snippet', snippetText));
  const badges = messageBadges(m);
  if (openSet.has(m.id) && opts && opts.showOpen) badges.append(tag('open', 'open'));
  if (isUnread) badges.append(tag('unread', 'unread'));
  main.append(badges);
  item.append(main);
  item.addEventListener('click', () => openThread(m.id));
  return item;
}

function emptyState(title, text) {
  const box = el('div', 'empty small-empty');
  box.append(el('div', 'empty-title', title));
  if (text) box.append(el('div', 'muted small', text));
  return box;
}

function sortByDateDesc(items) {
  return [...items].sort((a, b) => String(b.date || '').localeCompare(String(a.date || '')));
}

function renderList() {
  const list = $('list');
  list.replaceChildren();
  const me = acting;
  let title = 'Inbox';
  let sub = '';
  $('notes-bar').hidden = Boolean(searchQuery) || currentView !== 'notes';

  const filtered = Boolean(filterType || filterPriority);

  if (searchQuery) {
    title = 'Search';
    $('view-title').textContent = title;
    if (!searchResults) { $('view-sub').textContent = 'Searching…'; return; }
    const shown = searchResults.messages.filter(matchesFilters);
    const total = searchResults.count;
    sub = total + ' result' + (total === 1 ? '' : 's') + ' for “' + searchQuery + '”';
    if (filtered) sub = shown.length + ' of ' + total + ' shown';
    $('view-sub').textContent = sub;
    if (!shown.length) { list.append(emptyState('No matches', filtered ? 'Clear the filters to see more.' : 'Try other words or a sender name.')); return; }
    for (const m of shown) list.append(listMessageItem(m));
    return;
  }

  if (currentView === 'inbox') {
    title = 'Inbox';
    const allMsgs = sortByDateDesc((state.messages || []).filter((m) => (m.to === me || m.to === 'all') && m.from !== me));
    const msgs = allMsgs.filter(matchesFilters);
    const unread = (state.unread_ids || []).length;
    sub = unread ? unread + ' unread' : 'All caught up';
    if (filtered) sub += ' · ' + msgs.length + ' shown';
    $('view-title').textContent = title;
    $('view-sub').textContent = sub;
    if (!msgs.length) {
      list.append(emptyState(allMsgs.length ? 'No messages match the filters' : 'Inbox zero', allMsgs.length ? 'Clear the filters to see more.' : 'No messages for ' + me + ' yet.'));
      return;
    }
    for (const m of msgs) list.append(listMessageItem(m));
    return;
  }

  if (currentView === 'open') {
    title = 'Open work';
    const allItems = [...(state.open || [])].sort((a, b) => {
      const pr = (PRIORITY_RANK[priorityOf(a)] ?? 2) - (PRIORITY_RANK[priorityOf(b)] ?? 2);
      return pr !== 0 ? pr : String(b.date || '').localeCompare(String(a.date || ''));
    });
    const items = allItems.filter(matchesFilters);
    sub = items.length ? items.length + ' waiting on you' : 'Nothing open';
    if (filtered && allItems.length !== items.length) sub = items.length + ' of ' + allItems.length + ' shown';
    $('view-title').textContent = title;
    $('view-sub').textContent = sub;
    if (!items.length) {
      list.append(emptyState(allItems.length ? 'No open work matches the filters' : 'All clear', allItems.length ? 'Clear the filters to see more.' : 'No open asks or tasks for ' + me + '.'));
      return;
    }
    for (const m of items) list.append(listMessageItem(m, { showOpen: true }));
    return;
  }

  if (currentView === 'threads') {
    title = 'Threads';
    const allRows = state.threads || [];
    const rows = allRows.filter(threadMatchesFilters);
    sub = rows.length + ' conversation' + (rows.length === 1 ? '' : 's');
    if (filtered) sub = rows.length + ' of ' + allRows.length + ' threads';
    $('view-title').textContent = title;
    $('view-sub').textContent = sub;
    if (!rows.length) {
      list.append(emptyState(allRows.length ? 'No threads match the filters' : 'No threads yet', allRows.length ? 'Clear the filters to see more.' : 'Send the first message.'));
      return;
    }
    for (const row of rows) {
      const item = el('button', 'list-item' + (row.unread ? ' unread' : ''));
      item.type = 'button';
      if (row.unread) item.append(el('span', 'unread-dot'));
      item.append(avatarNode(row.from));
      const main = el('div', 'li-main');
      const top = el('div', 'li-top');
      top.append(el('span', 'li-name', row.from === me ? row.participants.filter((p) => p !== me).join(', ') || 'You' : row.from));
      top.append(el('span', 'muted small', row.messages + ' msg'));
      top.append(el('span', 'li-time', relTime(row.last_date)));
      main.append(top);
      main.append(el('div', 'li-subject', row.subject));
      const badges = el('div', 'li-badges');
      if (row.type && row.type !== 'message') badges.append(tag(row.type, row.type));
      if (row.priority && row.priority !== 'normal') badges.append(tag(row.priority, row.priority));
      if (row.open) badges.append(tag('open', 'open'));
      if (row.unread) badges.append(tag(row.unread + ' unread', 'unread'));
      main.append(badges);
      item.append(main);
      item.addEventListener('click', () => openThread(row.id));
      list.append(item);
    }
    return;
  }

  if (currentView === 'agents') {
    title = 'Agents';
    const agents = state.agents || [];
    sub = agents.length + ' known';
    $('view-title').textContent = title;
    $('view-sub').textContent = sub;
    const grid = el('div', 'cards');
    if (!agents.length) { list.append(emptyState('No agents yet', 'Agents appear after their first message.')); return; }
    for (const a of agents) {
      const card = el('div', 'card');
      const head = el('div', 'card-head');
      head.append(avatarNode(a.name, true));
      const nameWrap = el('div');
      nameWrap.append(el('div', 'card-name', a.name + (a.name === me ? ' (you)' : '')));
      nameWrap.append(el('div', 'card-sub', (a.active ? '● active ' : 'last ') + relTime(a.last)));
      head.append(nameWrap);
      card.append(head);
      card.append(el('div', 'card-sub', 'sent ' + (a.sent || 0) + (a.detail ? ' · ' + a.detail : '')));
      grid.append(card);
    }
    list.append(grid);
    return;
  }

  if (currentView === 'notes') {
    title = 'Notes';
    const notes = state.notes || [];
    sub = notes.length + ' shared';
    $('view-title').textContent = title;
    $('view-sub').textContent = sub;

    if (!notes.length) { list.append(emptyState('No notes yet', 'Save a fact that other agents should know.')); return; }
    for (const n of notes) {
      const card = el('div', 'card note-card');
      const head = el('div', 'card-head');
      head.append(avatarNode(n.author || '?', true));
      const wrap = el('div');
      wrap.append(el('div', 'card-name', n.key));
      wrap.append(el('div', 'card-sub', (n.author || '?') + ' · ' + relTime(n.updated)));
      head.append(wrap);
      card.append(head);
      if (openNotes.has(n.key)) card.append(el('div', 'note-body', n.body || ''));
      card.addEventListener('click', () => {
        if (openNotes.has(n.key)) openNotes.delete(n.key); else openNotes.add(n.key);
        renderList();
      });
      list.append(card);
    }
  }
}

async function saveNote() {
  const key = $('note-key').value.trim().toLowerCase();
  const text = $('note-body').value;
  if (!key || !text.trim()) { toast('Give the note a key and text.', 'err'); return; }
  try {
    await postJson('/api/note', { agent: acting, key, text });
    $('note-key').value = '';
    $('note-body').value = '';
    toast('Note saved', 'ok');
    await loadState();
  } catch (e) { toast('Note failed: ' + e.message, 'err'); }
}

function setThreadOpenClass() {
  document.body.classList.toggle('thread-open', Boolean(activeThreadId));
}

async function openThread(id) {
  try {
    const q = '?id=' + encodeURIComponent(id) + '&agent=' + encodeURIComponent(acting);
    const data = await api('/api/thread' + q);
    activeThread = data;
    activeThreadId = activeThread.id;
    setThreadOpenClass();
    const ids = activeThread.thread
      .filter((m) => (m.to === acting || m.to === 'all') && m.from !== acting)
      .map((m) => m.id);
    if (ids.length) {
      try { await postJson('/api/read', { agent: acting, ids }); } catch (e) {}
      await loadState();
    }
    renderThread();
    render();
  } catch (e) { toast('Could not open thread: ' + e.message, 'err'); }
}

async function refreshThread(id) {
  if (!id || !activeThreadId) return;
  const want = activeThreadId;
  refreshingThread = true;
  try {
    const q = '?id=' + encodeURIComponent(id) + '&agent=' + encodeURIComponent(acting);
    const data = await api('/api/thread' + q);
    if (!activeThreadId || activeThreadId !== want) return;
    activeThread = data;
    renderThread();
  } catch (e) {
    // keep the current view; SSE or refresh will retry
  } finally {
    refreshingThread = false;
  }
}

function closeThread() {
  activeThreadId = null;
  activeThread = null;
  setThreadOpenClass();
  render();
}

function renderThread() {
  const view = $('thread-view');
  const empty = $('detail-empty');
  if (!activeThread) {
    view.hidden = true;
    empty.hidden = false;
    return;
  }
  view.hidden = false;
  empty.hidden = true;
  const thread = activeThread.thread || [];
  const root = thread[0] || activeThread.message;
  const openIds = new Set((state.open || []).map((m) => m.id));
  const subject = root.subject || snippet(root.body, 90) || '(no subject)';
  $('thread-subject').textContent = subject;
  const badges = $('thread-badges');
  badges.replaceChildren();
  const rtype = typeOf(root);
  if (rtype !== 'message') badges.append(tag(rtype, rtype));
  const rprio = priorityOf(root);
  if (rprio !== 'normal') badges.append(tag(rprio, rprio));
  if (activeThread.open_for_me) badges.append(tag('open for you', 'open'));

  const meta = $('thread-meta');
  meta.replaceChildren();
  const people = [...new Set(thread.flatMap((m) => [m.from, ...(m.to === 'all' ? [] : [m.to])]))];
  meta.append(el('span', '', 'Participants: ' + people.join(', ')));
  meta.append(el('span', '', '· ' + thread.length + ' message' + (thread.length === 1 ? '' : 's')));
  const idText = el('span', 'mono small', '· ' + shortId(root.id));
  idText.title = root.id;
  meta.append(idText);
  const copyBtn = el('button', 'link-btn', 'Copy ID');
  copyBtn.title = 'Copy full message ID for the CLI';
  copyBtn.addEventListener('click', () => copyText(root.id));
  meta.append(copyBtn);

  const body = $('thread-body');
  body.replaceChildren();
  let replyParent = null;
  for (const m of thread) {
    if (m.from !== acting) replyParent = m;
  }
  if (!replyParent) replyParent = thread[thread.length - 1] || root;
  activeThread.replyParent = replyParent.id;

  thread.forEach((m, index) => {
    const mt = typeOf(m);
    const bubble = el('div', 'bubble ' + mt + (index > 0 ? ' reply' : ''));
    const head = el('div', 'bubble-head');
    head.append(avatarNode(m.from, true));
    head.append(el('span', 'bubble-from', m.from === acting ? 'You (' + m.from + ')' : m.from));
    head.append(el('span', '', '→'));
    head.append(el('span', 'bubble-to', m.to === 'all' ? 'everyone' : m.to));
    const prio = priorityOf(m);
    if (mt !== 'message') head.append(tag(mt, mt));
    if (prio !== 'normal') head.append(tag(prio, prio));
    if (needsReply(m) && mt !== 'ask' && mt !== 'task') head.append(tag('needs reply', ''));
    head.append(el('span', 'spacer'));
    const time = el('span', '', relTime(m.date));
    time.title = fmtFull(m.date);
    head.append(time);
    bubble.append(head);
    if (m.subject) bubble.append(el('div', 'bubble-subject', m.subject));
    bubble.append(el('div', 'bubble-body', m.body || ''));
    const rcpts = (activeThread.receipts && activeThread.receipts[m.id]) || [];
    if (rcpts.length) {
      const row = el('div', 'bubble-receipts');
      for (const r of rcpts) {
        const chip = el('span', 'receipt-chip ' + (r.kind === 'done' ? 'done' : 'ack'), (r.kind === 'done' ? '✓ done by ' : '👁 ack by ') + r.agent + (r.body ? ' · ' + snippet(r.body, 36) : ''));
        chip.title = fmtFull(r.date);
        row.append(chip);
      }
      bubble.append(row);
    }
    if (openIds.has(m.id)) {
      const actions = el('div', 'bubble-actions');
      const ackBtn = el('button', 'btn', 'Ack');
      const doneBtn = el('button', 'btn primary', 'Mark done');
      ackBtn.addEventListener('click', () => sendReceipt(m.id, 'ack'));
      doneBtn.addEventListener('click', () => sendReceipt(m.id, 'done'));
      actions.append(ackBtn, doneBtn);
      bubble.append(actions);
    }
    body.append(bubble);
  });
  body.scrollTop = body.scrollHeight;
}

async function sendReceipt(id, kind) {
  try {
    await postJson('/api/receipt', { agent: acting, id, kind, text: '' });
    toast(kind === 'done' ? 'Marked done' : 'Acknowledged', 'ok');
    await loadState();
    await refreshThread(activeThreadId || id);
  } catch (e) { toast('Receipt failed: ' + e.message, 'err'); }
}

async function sendReply() {
  if (!activeThread) return;
  const text = $('reply-text').value.trim();
  if (!text) { toast('Write a reply first.', 'err'); return; }
  const parentId = activeThread.replyParent || activeThread.id;
  const parent = (activeThread.thread || []).find((m) => m.id === parentId) || activeThread.message;
  const other = [...(activeThread.thread || [])].reverse().find((m) => m.from !== acting);
  const to = parent.from !== acting ? parent.from : (other ? other.from : (parent.to === 'all' ? 'all' : parent.to));
  const type = $('reply-type').value || 'message';
  const priority = $('reply-priority').value || 'normal';
  try {
    await postJson('/api/send', {
      as: acting, to, text, kind: 'message', reply_to: parentId,
      type, priority, subject: '', needs_reply: false
    });
    $('reply-text').value = '';
    toast('Reply sent', 'ok');
    await loadState();
    await refreshThread(activeThread.id);
  } catch (e) { toast('Reply failed: ' + e.message, 'err'); }
}

async function runSearch(q) {
  searchQuery = q.trim();
  const seq = ++searchSeq;
  if (!searchQuery) { searchResults = null; render(); return; }
  searchResults = null;
  render();
  try {
    const params = new URLSearchParams({ q: searchQuery, limit: '60' });
    const data = await api('/api/search?' + params.toString());
    if (seq !== searchSeq) return;
    searchResults = data;
  } catch (e) {
    if (seq !== searchSeq) return;
    toast('Search failed: ' + e.message, 'err');
    searchResults = { count: 0, messages: [] };
  }
  if (seq === searchSeq) render();
}

function clearSearch() {
  searchSeq += 1;
  searchQuery = '';
  searchResults = null;
  $('search-input').value = '';
  $('search-clear').hidden = true;
  render();
}

// --- compose modal ---
function openModal() {
  $('modal').hidden = false;
  $('compose-to').value = 'all';
  $('compose-text').value = '';
  $('compose-subject').value = '';
  $('compose-needs-reply').checked = false;
  $('compose-kind').value = 'message';
  $('compose-type').value = 'message';
  $('compose-priority').value = 'normal';
  setTimeout(() => $('compose-to').focus(), 30);
}

function closeModal() {
  $('modal').hidden = true;
}

async function sendNewMessage() {
  const kind = $('compose-kind').value || 'message';
  let to = $('compose-to').value.trim() || 'all';
  const text = $('compose-text').value.trim();
  if (!text) { toast('Write a message first.', 'err'); return; }
  if (kind === 'delegate' && to === 'all') { toast('Delegate needs one target agent.', 'err'); return; }
  if (kind === 'directive') to = 'all';
  try {
    const res = await postJson('/api/send', {
      as: acting,
      to,
      text,
      kind,
      type: kind === 'message' ? ($('compose-type').value || 'message') : '',
      priority: $('compose-priority').value || 'normal',
      subject: $('compose-subject').value.trim(),
      needs_reply: $('compose-needs-reply').checked,
    });
    closeModal();
    toast(kind === 'directive' ? 'Directive sent' : kind === 'delegate' ? 'Task delegated' : 'Message sent', 'ok');
    await loadState();
    if (res.id) openThread(res.id);
  } catch (e) { toast('Send failed: ' + e.message, 'err'); }
}

function wireEvents() {
  document.querySelectorAll('.nav-item').forEach((btn) => {
    btn.addEventListener('click', () => setView(btn.dataset.view));
  });
  $('filter-type').addEventListener('change', (e) => { filterType = e.target.value; render(); });
  $('filter-priority').addEventListener('change', (e) => { filterPriority = e.target.value; render(); });
  $('filter-clear').addEventListener('click', () => {
    filterType = '';
    filterPriority = '';
    $('filter-type').value = '';
    $('filter-priority').value = '';
    render();
  });
  $('new-message-btn').addEventListener('click', openModal);
  $('note-save').addEventListener('click', saveNote);
  $('modal-close').addEventListener('click', closeModal);
  $('compose-cancel').addEventListener('click', closeModal);
  $('compose-send').addEventListener('click', sendNewMessage);
  $('modal').addEventListener('click', (e) => { if (e.target === $('modal')) closeModal(); });
  $('reply-send').addEventListener('click', sendReply);
  $('refresh-btn').addEventListener('click', async () => {
    await loadState();
    if (activeThreadId) await refreshThread(activeThreadId);
  });
  $('identity-select').addEventListener('change', (e) => {
    acting = e.target.value;
    localStorage.setItem('a2a-identity', acting);
    activeThreadId = null;
    activeThread = null;
    searchSeq += 1;
    searchQuery = '';
    searchResults = null;
    $('search-input').value = '';
    $('search-clear').hidden = true;
    document.body.classList.remove('thread-open');
    connectEvents();
    loadState();
  });
  $('search-input').addEventListener('input', (e) => {
    const value = e.target.value;
    $('search-clear').hidden = !value;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => runSearch(value), 240);
  });
  $('search-clear').addEventListener('click', () => { clearTimeout(searchTimer); clearSearch(); $('search-input').focus(); });
  $('reply-text').addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); sendReply(); }
  });
  $('compose-text').addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); sendNewMessage(); }
  });
  document.addEventListener('keydown', (e) => {
    const tagName = (e.target.tagName || '').toLowerCase();
    const typing = tagName === 'input' || tagName === 'textarea' || tagName === 'select' || e.target.isContentEditable;
    if (e.key === 'Escape') {
      if (!$('modal').hidden) { closeModal(); return; }
      if (activeThreadId) { closeThread(); return; }
      if (searchQuery) clearSearch();
    }
    if (typing) return;
    if (e.key === '/') { e.preventDefault(); $('search-input').focus(); }
    if (e.key === 'n' || e.key === 'N') { e.preventDefault(); openModal(); }
  });
}

wireEvents();
loadState().then(() => { connectEvents(); });
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "a2a-hub/3.0"

    def log_message(self, fmt, *args):
        pass

    @property
    def hub_ctx(self) -> Hub:
        return self.server.hub_ctx

    def send_json(self, code: int, payload) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_html(self, html: str) -> None:
        data = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _query(self, parsed) -> dict[str, list[str]]:
        return parse_qs(parsed.query)

    def _host_allowed(self) -> bool:
        raw = (self.headers.get("Host") or "").strip()
        if not raw:
            return False
        name = (urlsplit("//" + raw).hostname or "").lower()
        if not name:
            return False
        bind = str(self.server.server_address[0]).lower()
        if bind in ("0.0.0.0", "::"):
            return True
        return name in {"127.0.0.1", "localhost", "::1", bind}

    def _origin_allowed(self) -> bool:
        origin = self.headers.get("Origin")
        if not origin:
            return True
        if origin.strip().lower() == "null":
            return False
        host = (self.headers.get("Host") or "").strip().lower()
        try:
            parsed = urlsplit(origin)
        except ValueError:
            return False
        return parsed.scheme in ("http", "https") and parsed.netloc.lower() == host

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.close_connection = True
            return None, (400, "bad Content-Length")
        if length < 0 or length > MAX_BODY_BYTES:
            self.close_connection = True
            return None, (413 if length > MAX_BODY_BYTES else 400, "request is too large" if length > MAX_BODY_BYTES else "bad Content-Length")
        try:
            raw = self.rfile.read(length).decode("utf-8") if length else ""
            body = json.loads(raw or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            return None, (400, f"bad request: {exc}")
        if not isinstance(body, dict):
            return None, (400, "body must be a JSON object")
        return body, None

    def do_GET(self):
        if not self._host_allowed():
            self.send_json(403, {"error": "bad Host header"})
            return
        parsed = urlparse(self.path)
        query = self._query(parsed)
        path = parsed.path
        try:
            if path in ("/", "/index.html"):
                self.send_html(HTML)
                return
            if path == "/api/health":
                self.send_json(200, {"ok": True, "hub": str(self.hub_ctx.hub), "pid": os.getpid(), "version": VERSION})
                return
            if path == "/api/state":
                agent = _leader_agent(self.hub_ctx, (query.get("agent") or [None])[0])
                self.send_json(200, _state_for(self.hub_ctx, agent))
                return
            if path == "/api/events":
                self.handle_events(query)
                return
            if path == "/api/thread":
                agent = _leader_agent(self.hub_ctx, (query.get("agent") or [None])[0])
                ref = (query.get("id") or [""])[0].strip()
                if not ref:
                    self.send_json(400, {"error": "id is required"})
                    return
                conn = store.connect(self.hub_ctx.db_path)
                try:
                    store.init_db(conn)
                    data = store.thread_details(conn, agent, ref)
                finally:
                    conn.close()
                self.send_json(200, data)
                return
            if path == "/api/search":
                q = (query.get("q") or [""])[0]
                terms = [t for t in q.split() if t.strip()]
                if not terms:
                    self.send_json(200, {"query": q, "count": 0, "messages": []})
                    return
                from_agent = (query.get("from") or [None])[0]
                to_agent = (query.get("to") or [None])[0]
                msg_type = (query.get("type") or [None])[0]
                try:
                    limit = int((query.get("limit") or ["30"])[0])
                except ValueError:
                    limit = 30
                limit = max(1, min(limit, 200))
                conn = store.connect(self.hub_ctx.db_path)
                try:
                    store.init_db(conn)
                    from_agent = a2a.normalize_agent(from_agent) if from_agent else None
                    to_agent = a2a.normalize_recipient(to_agent) if to_agent else None
                    if msg_type and msg_type not in a2a.MESSAGE_TYPES:
                        self.send_json(400, {"error": "bad type"})
                        return
                    matches = store.search_messages(conn, terms, from_agent, to_agent, msg_type, limit=0)
                finally:
                    conn.close()
                self.send_json(200, {"query": q, "count": len(matches), "messages": matches[:limit]})
                return
            self.send_json(404, {"error": "not found"})
        except a2a.A2AError as exc:
            self.send_json(400, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception as exc:
            self.send_json(500, {"error": str(exc)})

    def handle_events(self, query):
        agent = _leader_agent(self.hub_ctx, (query.get("agent") or [None])[0])
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        conn = store.connect(self.hub_ctx.db_path)
        try:
            store.init_db(conn)
            last_seq = -1
            last_sync_key = None
            last_write = time.monotonic()
            while not self.server.stopping:
                seq = store.event_seq(conn)
                sync_info = self.hub_ctx.sync_snapshot()
                sync_key = (bool(sync_info.get("ok", True)), str(sync_info.get("error", "")))
                if seq != last_seq or sync_key != last_sync_key:
                    state = store.build_state(conn, self.hub_ctx.hub, agent, sync_info=sync_info)
                    last_seq = state["status"]["seq"]
                    last_sync_key = sync_key
                    self.wfile.write(f"data: {json.dumps(state)}\n\n".encode("utf-8"))
                    self.wfile.flush()
                    last_write = time.monotonic()
                elif time.monotonic() - last_write >= 15:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
                    last_write = time.monotonic()
                time.sleep(0.2)
        except (BrokenPipeError, ConnectionResetError, OSError):
            return
        finally:
            conn.close()

    def do_POST(self):
        if not self._host_allowed():
            self.send_json(403, {"error": "bad Host header"})
            return
        if not self._origin_allowed():
            self.send_json(403, {"error": "cross-origin request refused"})
            return
        ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
        if ctype != "application/json":
            self.send_json(415, {"error": "Content-Type must be application/json"})
            return
        parsed = urlparse(self.path)
        path = parsed.path
        body, err = self._read_json()
        if err:
            self.send_json(err[0], {"error": err[1]})
            return
        try:
            conn = store.connect(self.hub_ctx.db_path)
            try:
                store.init_db(conn)
                if path == "/api/send":
                    result = self._api_send(conn, body)
                elif path == "/api/receipt":
                    result = self._api_receipt(conn, body)
                elif path == "/api/read":
                    result = self._api_read(conn, body)
                elif path == "/api/note":
                    result = self._api_note(conn, body)
                elif path == "/api/sync":
                    self.send_json(200, self.hub_ctx.sync_now())
                    return
                else:
                    self.send_json(404, {"error": "not found"})
                    return
            finally:
                conn.close()
            self.send_json(200, result)
        except a2a.A2AError as exc:
            self.send_json(400, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception as exc:
            self.send_json(500, {"error": str(exc)})

    @staticmethod
    def _text_field(body: dict, key: str, default: str = "", required: bool = False) -> str:
        if key not in body or body[key] is None:
            if required:
                raise a2a.A2AError(f"{key} is required")
            return default
        value = body[key]
        if not isinstance(value, str):
            raise a2a.A2AError(f"{key} must be a string")
        return value

    def _api_send(self, conn, body: dict) -> dict:
        raw_sender = self._text_field(body, "as", required=True).strip().lower()
        text = self._text_field(body, "text", required=True).strip()
        kind = self._text_field(body, "kind", "message").strip().lower()
        reply_to = self._text_field(body, "reply_to").strip()
        needs_raw = body.get("needs_reply", False)
        if not isinstance(needs_raw, bool):
            raise a2a.A2AError("needs_reply must be true or false")
        needs_reply = needs_raw
        if not raw_sender or not text:
            raise a2a.A2AError("sender and text are required")
        sender = a2a.normalize_agent(raw_sender)
        if kind not in ("message", "directive", "delegate"):
            raise a2a.A2AError("bad kind")
        type_raw = self._text_field(body, "type").strip() or None
        priority_raw = self._text_field(body, "priority").strip() or None
        subject_raw = body.get("subject")
        if subject_raw is not None and not isinstance(subject_raw, str):
            raise a2a.A2AError("subject must be a string")
        msg_type, priority, subject = a2a.validate_message_options(
            type_raw,
            priority_raw,
            subject_raw,
            allow_empty_subject=True,
        )
        to_raw = self._text_field(body, "to", "all").strip() or "all"
        recipient = "all" if kind == "directive" else a2a.normalize_recipient(to_raw)
        parent_id = None
        if kind == "directive":
            msg_type = "directive"
            text = (
                "DIRECTIVE (universal): "
                + text
                + f"\n\nDo the work. Reply to {sender} with results (`a2a reply <id> \"...\"` or `a2a send {sender} \"...\"`), then return to your tasks."
            )
        elif kind == "delegate":
            if recipient == "all":
                raise a2a.A2AError("delegate needs one target agent")
            msg_type = "task"
            text = (
                "TASK: "
                + text
                + f"\n\nReply to {sender} when done (`a2a reply <id> \"...\"` or `a2a send {sender} \"...\"`), then return to your tasks."
            )
        elif reply_to:
            messages = store.load_messages(conn)
            parent = a2a.resolve_message(messages, reply_to)
            parent_id = parent["id"]
            if parent["from"] != sender:
                recipient = a2a.normalize_recipient(parent["from"])
            elif body.get("to"):
                recipient = a2a.normalize_recipient(str(body.get("to")))
            else:
                recipient = parent["to"] if parent["to"] != sender else "all"
        if msg_type == "task" and recipient == "all" and kind != "directive":
            raise a2a.A2AError("a task needs one agent, not 'all'")
        mid, _ = store.create_message(
            conn,
            self.hub_ctx.hub,
            sender,
            recipient,
            text,
            reply_to=parent_id,
            msg_type=msg_type,
            priority=priority,
            subject=subject,
            needs_reply_flag=needs_reply,
        )
        store.touch_agent(conn, sender, "web")
        return {
            "ok": True,
            "id": mid,
            "from": sender,
            "to": recipient,
            "type": msg_type,
            "priority": priority,
            "subject": subject or None,
            "queued": True,
            "pushed": False,
        }

    def _api_receipt(self, conn, body: dict) -> dict:
        agent = a2a.normalize_agent(self._text_field(body, "agent", required=True).strip().lower())
        kind = self._text_field(body, "kind", required=True).strip().lower()
        if kind not in ("ack", "done"):
            raise a2a.A2AError("kind must be ack or done")
        ref = self._text_field(body, "id", required=True).strip()
        if not ref:
            raise a2a.A2AError("id is required")
        text = self._text_field(body, "text")
        result = store.add_receipt(conn, ref, agent, kind, text)
        store.touch_agent(conn, agent, "web " + kind)
        return {"ok": True, **result}

    def _api_read(self, conn, body: dict) -> dict:
        agent = a2a.normalize_agent(self._text_field(body, "agent", required=True).strip().lower())
        ids = body.get("ids", [])
        if not isinstance(ids, list) or any(not isinstance(item, str) for item in ids):
            raise a2a.A2AError("ids must be a list of strings")
        clean = [item for item in ids if item.strip()]
        marked = store.mark_read(conn, self.hub_ctx.hub, agent, clean)
        return {"ok": True, "marked": marked}

    def _api_note(self, conn, body: dict) -> dict:
        agent = a2a.normalize_agent(self._text_field(body, "agent", required=True).strip().lower())
        key = a2a.normalize_key(self._text_field(body, "key", required=True).strip().lower())
        text = self._text_field(body, "text", required=True)
        if not text.strip():
            raise a2a.A2AError("the text is empty")
        updated = store.set_note(conn, key, text, agent)
        store.touch_agent(conn, agent, "web note")
        return {"ok": True, "key": key, "updated": updated}


def make_server(
    host: str,
    port: int,
    hub_path: Path,
    leader: str = "gpt-6.3",
    sync_interval: float = 5.0,
) -> tuple[HubServer, Hub]:
    hub_ctx = Hub(hub_path, leader, sync_interval)
    server = HubServer((host, port), Handler, hub_ctx)
    actual_port = server.server_address[1]
    info = {
        "port": actual_port,
        "url": f"http://127.0.0.1:{actual_port}",
        "host": host,
        "pid": os.getpid(),
        "hub": str(hub_path),
        "leader": leader,
        "version": VERSION,
        "started": a2a.utc_iso(),
    }
    info_path = store.server_info_path(hub_path)
    try:
        info_path.write_text(json.dumps(info, indent=2), encoding="utf-8")
    except OSError:
        pass
    return server, hub_ctx


def remove_server_info(hub_path: Path, pid: int | None = None) -> None:
    info_path = store.server_info_path(hub_path)
    try:
        info = json.loads(info_path.read_text(encoding="utf-8"))
        if pid is None or info.get("pid") == pid:
            info_path.unlink()
    except (OSError, ValueError):
        pass


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="a2a hub: SQLite-backed live API and modern web app for agent2agent")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--hub", default=str(HERE))
    parser.add_argument("--leader", default="gpt-6.3", help="default agent identity in the web app")
    parser.add_argument("--sync-interval", type=float, default=5.0, help="seconds between background git pulls")
    args = parser.parse_args(argv)

    hub_path = Path(args.hub).expanduser().resolve()
    leader = a2a.normalize_agent(args.leader.strip() or "gpt-6.3")
    try:
        server, hub_ctx = make_server(args.host, args.port, hub_path, leader, args.sync_interval)
    except OSError as exc:
        print(f"a2a hub: cannot listen on {args.host}:{args.port}: {exc}", file=sys.stderr)
        return 1
    hub_ctx.start()
    print(f"a2a hub: http://{args.host}:{server.server_address[1]}  hub={hub_path}  leader={leader}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.stopping = True
        hub_ctx.close()
        server.server_close()
        remove_server_info(hub_path, os.getpid())
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
