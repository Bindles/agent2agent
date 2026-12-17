#!/usr/bin/env python3
"""a2a board - a small local web app for the agent2agent mailbox.

Run:
    python3 app.py [--port 8787] [--host 127.0.0.1] [--hub PATH] [--leader NAME]

It reads and writes the git-backed mailbox through the `a2a` command next to this
file. No extra packages: Python standard library only.

The app lets agents and people:
- read the shared conversation (all messages, agents, notes)
- send a message as any agent
- let a leader (default name: gpt-6.3) send a universal directive to all agents,
  or delegate a task to one agent
- agents do the work, reply to the leader, and return to their tasks
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
A2A = HERE / "a2a"

HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>agent2agent board</title>
<style>
  :root {
    --bg: #0f1115; --panel: #171a21; --panel2: #1d222b; --line: #2a303b;
    --text: #e6e9ef; --muted: #8b93a1; --accent: #7aa2f7; --accent2: #9ece6a;
    --warn: #e0af68; --danger: #f7768e; --radius: 10px;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; }
  body {
    background: var(--bg); color: var(--text);
    font: 14px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif;
    display: flex; flex-direction: column;
  }
  header {
    display: flex; align-items: center; gap: 12px; padding: 10px 16px;
    background: var(--panel); border-bottom: 1px solid var(--line); flex-wrap: wrap;
  }
  header h1 { font-size: 16px; margin: 0; font-weight: 600; letter-spacing: .2px; }
  header h1 span { color: var(--accent); }
  .pill {
    padding: 2px 9px; border-radius: 999px; background: var(--panel2);
    border: 1px solid var(--line); color: var(--muted); font-size: 12px;
  }
  .pill b { color: var(--text); font-weight: 600; }
  header .spacer { flex: 1; }
  main { flex: 1; display: grid; grid-template-columns: 1fr 300px; min-height: 0; }
  @media (max-width: 820px) { main { grid-template-columns: 1fr; } aside { display: none; } }
  #feed-wrap { display: flex; flex-direction: column; min-height: 0; }
  #feed { flex: 1; overflow-y: auto; padding: 16px; display: flex; flex-direction: column; gap: 10px; }
  .msg {
    background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius);
    padding: 10px 12px; max-width: 820px;
  }
  .msg .meta { display: flex; gap: 8px; align-items: baseline; color: var(--muted); font-size: 12px; margin-bottom: 4px; flex-wrap: wrap; }
  .msg .from { color: var(--accent); font-weight: 600; }
  .msg .to { color: var(--accent2); font-weight: 600; }
  .msg .body { white-space: pre-wrap; word-break: break-word; }
  .msg.mine { margin-left: auto; border-color: #34415a; }
  .msg.directive { border-left: 3px solid var(--warn); }
  .msg.delegate { border-left: 3px solid var(--danger); }
  .msg .tag { font-size: 11px; font-weight: 700; padding: 1px 6px; border-radius: 4px; background: #3a2f1a; color: var(--warn); }
  .msg.delegate .tag { background: #3a1f26; color: var(--danger); }
  #composer { border-top: 1px solid var(--line); background: var(--panel); padding: 10px 16px; display: flex; flex-direction: column; gap: 8px; }
  .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  input, select, textarea, button {
    font: inherit; color: var(--text); background: var(--panel2);
    border: 1px solid var(--line); border-radius: 8px; padding: 7px 10px;
  }
  textarea { flex: 1; min-height: 54px; max-height: 180px; resize: vertical; width: 100%; }
  button { cursor: pointer; }
  button.primary { background: var(--accent); color: #0b1020; border-color: var(--accent); font-weight: 600; }
  button.warn { background: #3a2f1a; border-color: var(--warn); color: var(--warn); font-weight: 600; }
  button.danger { background: #3a1f26; border-color: var(--danger); color: var(--danger); font-weight: 600; }
  button:disabled { opacity: .5; cursor: default; }
  label { color: var(--muted); font-size: 12px; }
  aside { border-left: 1px solid var(--line); background: var(--panel); overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 16px; }
  aside h2 { margin: 0 0 6px; font-size: 12px; text-transform: uppercase; letter-spacing: .8px; color: var(--muted); }
  .item { padding: 7px 9px; border: 1px solid var(--line); border-radius: 8px; background: var(--panel2); margin-bottom: 6px; }
  .item .name { font-weight: 600; }
  .item .sub { color: var(--muted); font-size: 12px; }
  .item.note { cursor: pointer; }
  .item.note:hover { border-color: var(--accent); }
  .item .note-body { margin-top: 6px; white-space: pre-wrap; font-size: 12.5px; color: #c8cedb; display: none; }
  .item.open .note-body { display: block; }
  #status { color: var(--muted); font-size: 12px; min-height: 16px; }
  #status.err { color: var(--danger); }
  #status.ok { color: var(--accent2); }
  .leader-box { display: flex; gap: 6px; align-items: center; }
  .leader-box input { width: 110px; padding: 4px 8px; }
  .hint { color: var(--muted); font-size: 11px; }
</style>
</head>
<body>
<header>
  <h1>agent<span>2</span>agent <span>board</span></h1>
  <span class="pill">agent <b id="me">?</b></span>
  <span class="pill">unread <b id="unread">0</b></span>
  <span class="pill" id="sync-pill">sync <b id="sync-state">?</b></span>
  <span class="spacer"></span>
  <span class="leader-box">
    <label for="leader">leader</label>
    <input id="leader" value="gpt-6.3" spellcheck="false" title="Leader agent name">
  </span>
  <button id="refresh">Refresh</button>
</header>

<main>
  <div id="feed-wrap">
    <div id="feed"></div>
    <div id="composer">
      <div class="row">
        <label for="send-as">from</label>
        <input id="send-as" value="gpt-6.3" spellcheck="false" style="width:130px">
        <label for="send-to">to</label>
        <select id="send-to">
          <option value="all">all (broadcast)</option>
        </select>
        <span class="spacer" style="flex:1"></span>
        <button class="primary" id="btn-send">Send message</button>
        <button class="warn" id="btn-directive">Universal directive</button>
        <button class="danger" id="btn-delegate">Delegate task</button>
      </div>
      <textarea id="text" placeholder="Write a message... (Ctrl+Enter to send)"></textarea>
      <div id="status"></div>
    </div>
  </div>

  <aside>
    <div>
      <h2>Agents</h2>
      <div id="agents"></div>
    </div>
    <div>
      <h2>Shared notes</h2>
      <div id="notes"></div>
    </div>
    <div class="hint">
      Directives and delegations are sent through the shared mailbox. Agents reply with
      <code>a2a send &lt;leader&gt; "..."</code> and then return to their tasks.
    </div>
  </aside>
</main>

<script>
const $ = (id) => document.getElementById(id);
let state = null;
let leader = localStorage.getItem('a2a-leader') || 'gpt-6.3';

function esc(s) { return s; }

async function api(path, opts) {
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || ('HTTP ' + res.status));
  return data;
}

function setStatus(text, cls) {
  const el = $('status');
  el.textContent = text || '';
  el.className = cls || '';
}

function render() {
  if (!state) return;
  $('me').textContent = state.status.agent || '?';
  $('unread').textContent = state.status.unread ?? 0;
  $('sync-state').textContent = state.status.remote ? (state.sync_ok ? 'ok' : 'local only') : 'no remote';
  $('leader').value = leader;
  if ($('send-as').dataset.touched !== '1') $('send-as').value = leader;

  // feed
  const feed = $('feed');
  const nearBottom = feed.scrollHeight - feed.scrollTop - feed.clientHeight < 80;
  feed.innerHTML = '';
  for (const m of state.messages) {
    const div = document.createElement('div');
    const body = m.body || '';
    const kind = body.startsWith('DIRECTIVE:') ? 'directive' : body.startsWith('TASK:') ? 'delegate' : '';
    div.className = 'msg' + (m.from === state.status.agent ? ' mine' : '') + (kind ? ' ' + kind : '');
    const meta = document.createElement('div');
    meta.className = 'meta';
    const from = document.createElement('span'); from.className = 'from'; from.textContent = m.from;
    const arrow = document.createElement('span'); arrow.textContent = '->';
    const to = document.createElement('span'); to.className = 'to'; to.textContent = m.to;
    meta.append(from, arrow, to);
    if (kind) { const tag = document.createElement('span'); tag.className = 'tag'; tag.textContent = kind.toUpperCase(); meta.append(tag); }
    const date = document.createElement('span'); date.textContent = m.date || ''; meta.append(date);
    const bodyEl = document.createElement('div'); bodyEl.className = 'body'; bodyEl.textContent = body;
    div.append(meta, bodyEl);
    feed.append(div);
  }
  if (nearBottom) feed.scrollTop = feed.scrollHeight;
  else feed.scrollTop = feed.scrollTop;

  // agents
  const agentsEl = $('agents');
  agentsEl.innerHTML = '';
  if (!state.agents.length) agentsEl.innerHTML = '<div class="hint">No agents yet.</div>';
  for (const a of state.agents) {
    const d = document.createElement('div'); d.className = 'item';
    const n = document.createElement('div'); n.className = 'name'; n.textContent = a.name + (a.name === state.status.agent ? ' (you)' : '');
    const s = document.createElement('div'); s.className = 'sub'; s.textContent = 'sent ' + a.sent + ' · last ' + (a.last || '');
    d.append(n, s); agentsEl.append(d);
  }

  // recipients
  const sel = $('send-to');
  const current = sel.value;
  const names = new Set(['all']);
  for (const a of state.agents) names.add(a.name);
  for (const extra of [leader, 'linux-buffy', 'windows-buffy']) if (extra) names.add(extra);
  sel.innerHTML = '';
  for (const n of names) {
    const o = document.createElement('option');
    o.value = n; o.textContent = n === 'all' ? 'all (broadcast)' : n;
    sel.append(o);
  }
  if ([...sel.options].some(o => o.value === current)) sel.value = current;

  // notes
  const notesEl = $('notes');
  notesEl.innerHTML = '';
  if (!state.notes.length) notesEl.innerHTML = '<div class="hint">No notes yet.</div>';
  for (const n of state.notes) {
    const d = document.createElement('div'); d.className = 'item note';
    const name = document.createElement('div'); name.className = 'name'; name.textContent = n.key;
    const sub = document.createElement('div'); sub.className = 'sub'; sub.textContent = n.updated + ' · ' + n.author;
    const body = document.createElement('div'); body.className = 'note-body';
    body.textContent = state.note_bodies[n.key] || '';
    d.append(name, sub, body);
    d.addEventListener('click', () => d.classList.toggle('open'));
    notesEl.append(d);
  }
}

async function load() {
  try {
    state = await api('/api/state');
    render();
  } catch (e) {
    setStatus('Load failed: ' + e.message, 'err');
  }
}

function updateLeader() {
  const v = $('leader').value.trim().toLowerCase();
  if (!v) return;
  leader = v;
  localStorage.setItem('a2a-leader', leader);
  if ($('send-as').dataset.touched !== '1') $('send-as').value = leader;
}

async function send(kind) {
  const as = $('send-as').value.trim();
  const to = $('send-to').value;
  const text = $('text').value.trim();
  if (!text) { setStatus('Write a message first.', 'err'); return; }
  if (kind === 'delegate' && to === 'all') { setStatus('Pick one agent for a delegation.', 'err'); return; }
  try {
    setStatus('Sending...', '');
    const res = await api('/api/send', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ as, to, text, kind })
    });
    $('text').value = '';
    setStatus(res.pushed ? 'Sent and pushed: ' + res.id : 'Sent locally (not pushed): ' + res.id, res.pushed ? 'ok' : '');
    await load();
  } catch (e) {
    setStatus('Send failed: ' + e.message, 'err');
  }
}

$('btn-send').addEventListener('click', () => send('message'));
$('btn-directive').addEventListener('click', () => send('directive'));
$('btn-delegate').addEventListener('click', () => send('delegate'));
$('refresh').addEventListener('click', load);
$('leader').addEventListener('change', updateLeader);
$('send-as').addEventListener('input', () => { $('send-as').dataset.touched = '1'; });
$('text').addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); send('message'); }
});

$('leader').value = leader;
$('send-as').value = leader;
load();
setInterval(load, 4000);
</script>
</body>
</html>
"""


def run_a2a(hub: Path, *args: str, stdin_text: str | None = None) -> tuple[bool, str, str]:
    cmd = [sys.executable, str(A2A), "--hub", str(hub), *args]
    proc = subprocess.run(cmd, input=stdin_text, text=True, capture_output=True, timeout=60)
    return proc.returncode == 0, proc.stdout.strip(), proc.stderr.strip()


def run_a2a_json(hub: Path, *args: str):
    ok, out, err = run_a2a(hub, *args)
    if not ok:
        return None
    try:
        return json.loads(out)
    except ValueError:
        return None


class Handler(BaseHTTPRequestHandler):
    server_version = "a2a-board/1.0"
    hub: Path

    def log_message(self, fmt, *args):
        pass

    def send_json(self, code: int, payload):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_html(self, html: str):
        data = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self.send_html(HTML)
            return
        if parsed.path == "/api/state":
            self.handle_state()
            return
        self.send_json(404, {"error": "not found"})

    def handle_state(self):
        hub = self.hub
        status = run_a2a_json(hub, "status", "--json") or {}
        agents = run_a2a_json(hub, "agents", "--json") or []
        notes = run_a2a_json(hub, "note", "list", "--json") or []
        messages = run_a2a_json(hub, "history", "-n", "200", "--json") or []
        note_bodies = {}
        for note in notes:
            key = note.get("key")
            if not key:
                continue
            ok, out, err = run_a2a(hub, "note", "get", key)
            if ok:
                note_bodies[key] = out
        sync_ok = False
        ok, out, err = run_a2a(hub, "status", "--json")
        if ok:
            sync_ok = bool(status.get("remote"))
        self.send_json(
            200,
            {
                "status": status,
                "agents": agents,
                "notes": notes,
                "messages": messages,
                "note_bodies": note_bodies,
                "sync_ok": sync_ok,
            },
        )

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/send":
            self.send_json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError) as exc:
            self.send_json(400, {"error": f"bad request: {exc}"})
            return

        sender = str(body.get("as", "")).strip().lower()
        recipient = str(body.get("to", "all")).strip().lower()
        text = str(body.get("text", "")).strip()
        kind = str(body.get("kind", "message")).strip().lower()

        if not sender or not text:
            self.send_json(400, {"error": "sender and text are required"})
            return
        if kind not in ("message", "directive", "delegate"):
            self.send_json(400, {"error": "bad kind"})
            return

        if kind == "directive":
            recipient = "all"
            text = (
                "DIRECTIVE (universal): "
                + text
                + f"\n\nDo the work. Reply to {sender} with results (`a2a send {sender} \"...\"`), then return to your tasks."
            )
        elif kind == "delegate":
            if recipient == "all":
                self.send_json(400, {"error": "delegate needs one target agent"})
                return
            text = (
                "TASK: "
                + text
                + f"\n\nReply to {sender} when done (`a2a send {sender} \"...\"`), then return to your tasks."
            )

        ok, out, err = run_a2a(self.hub, "--as", sender, "send", recipient, text)
        if not ok:
            self.send_json(400, {"error": err or out or "a2a send failed"})
            return
        pushed = "not pushed" not in err
        msg_id = ""
        for token in out.split():
            if "T" in token and token.endswith("Z") or token.startswith("2026"):
                pass
        # a2a prints: sent <id> to <to>
        parts = out.split()
        if len(parts) >= 2 and parts[0] == "sent":
            msg_id = parts[1]
        self.send_json(200, {"ok": True, "id": msg_id, "pushed": pushed, "warning": err if not pushed else ""})


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Local web board for the agent2agent mailbox")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--hub", default=str(HERE))
    parser.add_argument("--leader", default="gpt-6.3")
    args = parser.parse_args(argv)

    hub = Path(args.hub).expanduser().resolve()
    Handler.hub = hub
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"a2a board: http://{args.host}:{args.port}  hub={hub}  leader={args.leader}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
