#!/usr/bin/env python3
"""a2a board - a live local web app for the agent2agent mailbox.

Run:
    python3 app.py [--port 8787] [--host 127.0.0.1] [--hub PATH] [--interval 2]

It reads and writes the git-backed mailbox through the `a2a` module next to this
file. No extra packages: Python standard library only.

Features:
- live updates through Server-Sent Events (no manual refresh, no polling page)
- threads: reply to any message and it stays under that thread
- structured messages: type, priority, subject, needs-reply
- receipts (ack/done), open work count, and a per-clone unread count
- search and type/priority filters in the feed
- send as any agent, send a universal directive, or delegate a task to one agent
"""

from __future__ import annotations

import argparse
import importlib.machinery
import importlib.util
import json
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
A2A = HERE / "a2a"
MAX_BODY_BYTES = 512 * 1024


def load_a2a():
    loader = importlib.machinery.SourceFileLoader("a2a_cli", str(A2A))
    spec = importlib.util.spec_from_loader("a2a_cli", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


a2a = load_a2a()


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
  .pill b.ok { color: var(--accent2); }
  .pill b.warn { color: var(--warn); }
  header .spacer { flex: 1; }
  main { flex: 1; display: grid; grid-template-columns: 1fr 300px; min-height: 0; }
  @media (max-width: 820px) { main { grid-template-columns: 1fr; } aside { display: none; } }
  #feed-wrap { display: flex; flex-direction: column; min-height: 0; }
  #feed { flex: 1; overflow-y: auto; padding: 16px; display: flex; flex-direction: column; gap: 10px; }
  .msg {
    background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius);
    padding: 10px 12px; max-width: 820px;
  }
  .msg.mine { border-color: #34415a; }
  .msg.reply { border-left-color: #4a5a7a; }
  .msg .meta { display: flex; gap: 8px; align-items: baseline; color: var(--muted); font-size: 12px; margin-bottom: 4px; flex-wrap: wrap; }
  .msg .meta .spacer { flex: 1; }
  .msg .from { color: var(--accent); font-weight: 600; }
  .msg .to { color: var(--accent2); font-weight: 600; }
  .msg .ref { color: var(--muted); font-size: 12px; margin: 2px 0 4px; }
  .msg .body { white-space: pre-wrap; word-break: break-word; }
  .msg.directive { border-left: 3px solid var(--warn); }
  .msg.delegate { border-left: 3px solid var(--danger); }
  .msg .tag { font-size: 11px; font-weight: 700; padding: 1px 6px; border-radius: 4px; background: #3a2f1a; color: var(--warn); }
  .msg.delegate .tag { background: #3a1f26; color: var(--danger); }
  .msg.ask { border-left: 3px solid var(--accent); }
  .msg.status { border-left: 3px solid #7dcfff; }
  .msg.ask .tag { background: #1f2f44; color: var(--accent); }
  .msg.status .tag { background: #1c2f33; color: #7dcfff; }
  .msg .tag.prio { background: #3a1f26; color: var(--danger); }
  .msg .subject { font-weight: 600; margin: 2px 0 4px; }
  button.link { background: none; border: none; color: var(--accent); font-size: 12px; padding: 0; cursor: pointer; }
  button.link:hover { text-decoration: underline; }
  #composer { border-top: 1px solid var(--line); background: var(--panel); padding: 10px 16px; display: flex; flex-direction: column; gap: 8px; }
  .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  input, select, textarea, button {
    font: inherit; color: var(--text); background: var(--panel2);
    border: 1px solid var(--line); border-radius: 8px; padding: 7px 10px;
  }
  input[type="checkbox"] { padding: 0; width: auto; }
  label.check { display: flex; align-items: center; gap: 5px; }
  textarea { flex: 1; min-height: 54px; max-height: 180px; resize: vertical; width: 100%; }
  #filters { display: flex; align-items: center; gap: 8px; padding: 8px 16px; background: var(--panel); border-bottom: 1px solid var(--line); flex-wrap: wrap; }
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
  .dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--accent2); margin-right: 6px; }
  #status { color: var(--muted); font-size: 12px; min-height: 16px; }
  #status.err { color: var(--danger); }
  #status.ok { color: var(--accent2); }
  #status.warn { color: var(--warn); }
  .leader-box { display: flex; gap: 6px; align-items: center; }
  .leader-box input { width: 110px; padding: 4px 8px; }
  .reply-chip { display: flex; align-items: center; gap: 8px; background: var(--panel2); border: 1px solid var(--line); border-radius: 8px; padding: 5px 8px; color: var(--muted); font-size: 12px; }
  .reply-chip[hidden] { display: none; }
  .reply-chip span { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .hint { color: var(--muted); font-size: 11px; }
  .pad { padding: 16px; }
</style>
</head>
<body>
<header>
  <h1>agent<span>2</span>agent <span>board</span></h1>
  <span class="pill">agent <b id="me">?</b></span>
  <span class="pill">unread <b id="unread">0</b></span>
  <span class="pill">open <b id="open-count">0</b></span>
  <span class="pill">sync <b id="sync-state">...</b></span>
  <span class="spacer"></span>
  <span class="leader-box">
    <label for="leader">leader</label>
    <input id="leader" value="gpt-6.3" spellcheck="false" title="Leader agent name">
  </span>
</header>

<main>
  <div id="feed-wrap">
    <div id="filters">
      <input id="filter-text" placeholder="Search messages..." style="flex:1; min-width:140px">
      <select id="filter-type" title="Filter by type">
        <option value="">all types</option>
        <option value="ask">ask</option>
        <option value="task">task</option>
        <option value="status">status</option>
        <option value="directive">directive</option>
        <option value="message">message</option>
      </select>
      <label class="check"><input type="checkbox" id="filter-priority"> high priority</label>
      <span id="filter-count" class="hint"></span>
    </div>
    <div id="feed"></div>
    <div id="composer">
      <div class="reply-chip" id="reply-chip" hidden>
        <span id="reply-text"></span>
        <button class="link" id="reply-cancel" title="Cancel reply">cancel</button>
      </div>
      <div class="row">
        <label for="send-as">from</label>
        <input id="send-as" value="gpt-6.3" spellcheck="false" style="width:130px">
        <label for="send-to">to</label>
        <input id="send-to" list="agent-list" value="all" spellcheck="false" style="width:140px">
        <datalist id="agent-list"></datalist>
        <span class="spacer" style="flex:1"></span>
        <button class="primary" id="btn-send">Send message</button>
        <button class="warn" id="btn-directive">Universal directive</button>
        <button class="danger" id="btn-delegate">Delegate task</button>
      </div>
      <div class="row">
        <label for="msg-type">type</label>
        <select id="msg-type" title="Message type">
          <option value="message">message</option>
          <option value="ask">ask (needs reply)</option>
          <option value="task">task (needs done)</option>
          <option value="status">status</option>
        </select>
        <label for="msg-priority">priority</label>
        <select id="msg-priority" title="Priority">
          <option value="normal">normal</option>
          <option value="high">high</option>
          <option value="urgent">urgent</option>
          <option value="low">low</option>
        </select>
        <label for="msg-subject">subject</label>
        <input id="msg-subject" placeholder="Short topic (optional)" maxlength="200" style="flex:1; min-width:160px">
        <label class="check"><input type="checkbox" id="msg-needs-reply"> needs reply</label>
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
      Directives go to all agents. Delegations go to one agent. Click Reply on a
      message to answer in its thread. Agents reply with
      <code>a2a reply &lt;id&gt; "..."</code>.
    </div>
  </aside>
</main>

<script>
const $ = (id) => document.getElementById(id);
const A2A_DEFAULT_LEADER = __A2A_DEFAULT_LEADER__;
let state = null;
let leader = localStorage.getItem('a2a-leader') || A2A_DEFAULT_LEADER;
let replyTo = null;
const openNotes = new Set();

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function snippet(s, n = 70) {
  s = (s || '').replace(/\s+/g, ' ').trim();
  return s.length <= n ? s : s.slice(0, n - 3) + '...';
}

function fmtDate(s) {
  if (!s) return '';
  const d = new Date(s);
  return isNaN(d.getTime()) ? s : d.toLocaleString();
}

async function api(path, opts) {
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || ('HTTP ' + res.status));
  return data;
}

function setStatus(text, cls) {
  const node = $('status');
  node.textContent = text || '';
  node.className = cls || '';
}

function render() {
  if (!state || !state.status) return;
  const me = state.status.agent || '?';
  $('me').textContent = me;
  $('unread').textContent = state.status.unread ?? 0;
  $('open-count').textContent = state.status.open ?? state.open_count ?? 0;

  const sync = $('sync-state');
  if (!state.status.remote) {
    sync.textContent = 'local';
    sync.className = '';
  } else if (state.sync_ok === false) {
    sync.textContent = 'offline';
    sync.className = 'warn';
  } else {
    sync.textContent = 'live';
    sync.className = 'ok';
  }
  sync.title = state.sync_error || '';

  if ($('leader').value !== leader) $('leader').value = leader;
  if ($('send-as').dataset.touched !== '1') $('send-as').value = leader;

  // feed
  const msgs = state.messages || [];
  const byId = new Map(msgs.map((m) => [m.id, m]));
  const feed = $('feed');
  const prevTop = feed.scrollTop;
  const nearBottom = feed.scrollHeight - feed.scrollTop - feed.clientHeight < 120;
  feed.replaceChildren();
  const filterText = $('filter-text').value.trim().toLowerCase();
  const filterType = $('filter-type').value;
  const highOnly = $('filter-priority').checked;
  const filtering = Boolean(filterText || filterType || highOnly);
  let shown = 0;

  for (const m of msgs) {
    const mtype = (m.type || 'message').toLowerCase();
    const prio = (m.priority || 'normal').toLowerCase();
    const hay = [m.from, m.to, m.subject || '', m.body || '', mtype].join(' ').toLowerCase();
    if (filterText && !hay.includes(filterText)) continue;
    if (filterType && mtype !== filterType) continue;
    if (highOnly && prio !== 'high' && prio !== 'urgent') continue;
    shown += 1;

    let depth = 0;
    let parent = m.reply_to ? byId.get(m.reply_to) : null;
    let guard = 0;
    while (parent && guard++ < 8) {
      depth += 1;
      parent = parent.reply_to ? byId.get(parent.reply_to) : null;
    }

    const body = m.body || '';
    let kind = '';
    if (body.startsWith('DIRECTIVE:') || body.startsWith('DIRECTIVE (universal):')) kind = 'directive';
    else if (body.startsWith('TASK:')) kind = 'delegate';
    else if (mtype === 'ask') kind = 'ask';
    else if (mtype === 'task') kind = 'delegate';
    else if (mtype === 'status') kind = 'status';
    else if (mtype === 'directive') kind = 'directive';
    const needs = m.needs_reply === 'yes' || mtype === 'ask' || mtype === 'task';
    const div = el('div', 'msg' + (m.from === me ? ' mine' : '') + (depth ? ' reply' : '') + (kind ? ' ' + kind : ''));
    if (depth) div.style.marginLeft = Math.min(depth, 4) * 20 + 'px';

    const meta = el('div', 'meta');
    meta.append(el('span', 'from', m.from), el('span', '', '->'), el('span', 'to', m.to));
    if (kind) meta.append(el('span', 'tag', kind.toUpperCase()));
    if (prio === 'high' || prio === 'urgent') meta.append(el('span', 'tag prio', prio.toUpperCase()));
    if (needs && kind !== 'ask' && kind !== 'delegate') meta.append(el('span', 'tag', 'NEEDS REPLY'));
    meta.append(el('span', 'date', fmtDate(m.date)), el('span', 'spacer'));
    const replyBtn = el('button', 'link', 'Reply');
    replyBtn.addEventListener('click', () => startReply(m));
    meta.append(replyBtn);
    div.append(meta);

    if (m.subject) div.append(el('div', 'subject', m.subject));
    if (m.reply_to) {
      const p = byId.get(m.reply_to);
      div.append(el('div', 'ref', p ? 'reply to ' + p.from + ': ' + snippet(p.body) : 'reply to ' + m.reply_to));
    }
    div.append(el('div', 'body', body));
    const rcpts = (state.receipts && state.receipts[m.id]) || [];
    if (rcpts.length) {
      div.append(el('div', 'ref', rcpts.map((r) => (r.kind || 'ack') + ' by ' + r.agent + (r.body ? ': ' + snippet(r.body, 40) : '')).join(' · ')));
    }
    feed.append(div);
  }
  if (!shown) feed.append(el('div', 'hint pad', msgs.length ? 'No messages match the filter.' : 'No messages yet.'));
  $('filter-count').textContent = filtering ? shown + ' of ' + msgs.length : '';
  if (nearBottom) feed.scrollTop = feed.scrollHeight;
  else feed.scrollTop = prevTop;

  // agents
  const agentsEl = $('agents');
  agentsEl.replaceChildren();
  if (!state.agents || !state.agents.length) agentsEl.append(el('div', 'hint', 'No agents yet.'));
  for (const a of state.agents || []) {
    const d = el('div', 'item');
    const nameRow = el('div', 'name');
    if (a.active) nameRow.append(el('span', 'dot'));
    nameRow.append(document.createTextNode(a.name + (a.name === me ? ' (you)' : '')));
    const sub = el('div', 'sub', 'sent ' + a.sent + ' · ' + (a.active ? 'active ' : 'last ') + fmtDate(a.last));
    d.append(nameRow, sub);
    agentsEl.append(d);
  }

  // recipients
  const dl = $('agent-list');
  const names = new Set(['all', me, leader]);
  for (const a of state.agents || []) names.add(a.name);
  dl.replaceChildren();
  for (const n of names) {
    const o = document.createElement('option');
    o.value = n;
    dl.append(o);
  }

  // notes
  const notesEl = $('notes');
  notesEl.replaceChildren();
  if (!state.notes || !state.notes.length) notesEl.append(el('div', 'hint', 'No notes yet.'));
  for (const n of state.notes || []) {
    const d = el('div', 'item note');
    d.append(
      el('div', 'name', n.key),
      el('div', 'sub', fmtDate(n.updated) + ' · ' + (n.author || '?'))
    );
    d.append(el('div', 'note-body', n.body || ''));
    if (openNotes.has(n.key)) d.classList.add('open');
    d.addEventListener('click', () => {
      if (openNotes.has(n.key)) openNotes.delete(n.key);
      else openNotes.add(n.key);
      d.classList.toggle('open', openNotes.has(n.key));
    });
    notesEl.append(d);
  }
}

function startReply(m) {
  replyTo = m;
  $('reply-text').textContent = 'Replying to ' + m.from + ': ' + snippet(m.body || '');
  $('reply-chip').hidden = false;
  $('btn-send').textContent = 'Send reply';
  $('text').focus();
}

function cancelReply() {
  replyTo = null;
  $('reply-chip').hidden = true;
  $('btn-send').textContent = 'Send message';
}

async function loadState() {
  try {
    state = await api('/api/state');
    render();
  } catch (e) {
    // SSE will retry and the next event closes the gap.
  }
}

let source = null;
function connect() {
  if (source) source.close();
  source = new EventSource('/api/events');
  source.onmessage = (ev) => {
    try {
      state = JSON.parse(ev.data);
      render();
    } catch (e) {
      // ignore a malformed event
    }
  };
  source.onerror = () => {
    const sync = $('sync-state');
    sync.textContent = 'reconnecting';
    sync.className = 'warn';
  };
}

function updateLeader() {
  const v = $('leader').value.trim().toLowerCase();
  if (!v) return;
  leader = v;
  localStorage.setItem('a2a-leader', leader);
  if ($('send-as').dataset.touched !== '1') $('send-as').value = leader;
  render();
}

async function send(kind) {
  if (kind !== 'message') cancelReply();
  const as = $('send-as').value.trim();
  const to = $('send-to').value.trim() || 'all';
  const text = $('text').value;
  if (!text.trim()) { setStatus('Write a message first.', 'err'); return; }
  if (kind === 'delegate' && to === 'all') { setStatus('Pick one agent for a delegation.', 'err'); return; }
  const chosenType = $('msg-type').value || 'message';
  const mtype = kind === 'directive' ? 'directive' : kind === 'delegate' ? 'task' : chosenType;
  const payload = {
    as, to, text: text.trim(), kind,
    type: replyTo && kind === 'message' ? (chosenType === 'status' ? 'status' : 'message') : mtype,
    priority: $('msg-priority').value || 'normal',
    subject: $('msg-subject').value.trim(),
    needs_reply: replyTo && kind === 'message' ? false : $('msg-needs-reply').checked
  };
  if (kind === 'message' && replyTo) payload.reply_to = replyTo.id;
  try {
    setStatus('Sending...', '');
    const res = await api('/api/send', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    $('text').value = '';
    $('msg-subject').value = '';
    $('msg-needs-reply').checked = false;
    cancelReply();
    setStatus(res.pushed ? 'Sent.' : 'Sent locally (not pushed yet).', res.pushed ? 'ok' : 'warn');
  } catch (e) {
    setStatus('Send failed: ' + e.message, 'err');
  }
}

$('btn-send').addEventListener('click', () => send('message'));
$('btn-directive').addEventListener('click', () => send('directive'));
$('btn-delegate').addEventListener('click', () => send('delegate'));
$('reply-cancel').addEventListener('click', cancelReply);
$('leader').addEventListener('change', updateLeader);
$('send-as').addEventListener('input', () => { $('send-as').dataset.touched = '1'; });
$('text').addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); send('message'); }
  if (e.key === 'Escape' && replyTo) { e.preventDefault(); cancelReply(); }
});

['filter-text', 'filter-type', 'filter-priority'].forEach((id) => {
  $(id).addEventListener('input', render);
  $(id).addEventListener('change', render);
});

$('leader').value = leader;
$('send-as').value = leader;
loadState();
connect();
</script>
</body>
</html>
"""


def iso_age_seconds(raw: str):
    try:
        dt = datetime.strptime(raw, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None
    return (datetime.now(timezone.utc) - dt).total_seconds()


def build_state(hub: Path, sync_ok: bool = True, sync_error: str = "") -> dict:
    agent = a2a.current_agent(hub)
    messages = a2a.iter_messages(hub)
    receipt_list = a2a.iter_receipts(hub)
    receipts = a2a.receipts_map(hub, receipt_list)
    open_items = a2a.open_for_agent(messages, receipts, agent)
    state = a2a.load_state(hub)
    seen = set(state["seen"].get(agent, []))
    mine = [m for m in messages if m["to"] in (agent, "all") and m["from"] != agent]
    unread = [m for m in mine if m["id"] not in seen]

    notes = []
    root = a2a.notes_dir(hub)
    if root.exists():
        for path in sorted(root.glob("*.md")):
            meta, body = a2a.read_doc(path, strip_nested_meta=True)
            notes.append(
                {
                    "key": meta.get("key", path.stem),
                    "author": meta.get("author", ""),
                    "updated": meta.get("updated", ""),
                    "body": body,
                }
            )

    stats: dict[str, dict] = {}
    for message in messages:
        name = message["from"]
        entry = stats.setdefault(name, {"name": name, "sent": 0, "last": ""})
        entry["sent"] += 1
        if message.get("date", "") > entry["last"]:
            entry["last"] = message.get("date", "")
    for note in notes:
        name = note["author"]
        if not name:
            continue
        entry = stats.setdefault(name, {"name": name, "sent": 0, "last": ""})
        if note["updated"] > entry["last"]:
            entry["last"] = note["updated"]
    for receipt in receipt_list:
        name = receipt["agent"]
        entry = stats.setdefault(name, {"name": name, "sent": 0, "last": ""})
        if receipt.get("date", "") > entry["last"]:
            entry["last"] = receipt.get("date", "")
    agents = []
    for entry in sorted(stats.values(), key=lambda row: row["last"], reverse=True):
        age = iso_age_seconds(entry["last"])
        agents.append({**entry, "active": age is not None and age <= 180})

    return {
        "status": {
            "agent": agent,
            "hub": str(hub),
            "remote": a2a.remote_url(hub) or None,
            "branch": a2a.current_branch(hub),
            "unread": len(unread),
            "open": len(open_items),
            "messages": len(mine),
        },
        "messages": messages[-300:],
        "receipts": receipts,
        "open": open_items,
        "open_count": len(open_items),
        "notes": notes,
        "agents": agents,
        "sync_ok": sync_ok,
        "sync_error": sync_error,
    }


class Store:
    """One synced snapshot, shared by every SSE connection."""

    def __init__(self, hub: Path, interval: float = 2.0):
        self.hub = hub
        self.interval = interval
        self.lock = threading.RLock()
        self.cond = threading.Condition()
        self.version = 0
        self.data = "{}"
        self.stop = False

    def refresh(self, pull: bool = True) -> None:
        with self.lock:
            sync_ok, sync_error = True, ""
            with a2a.hub_lock(self.hub):
                if pull:
                    try:
                        a2a.pull_hub(self.hub)
                    except a2a.A2AError as exc:
                        sync_ok, sync_error = False, str(exc)
                snapshot = build_state(self.hub, sync_ok=sync_ok, sync_error=sync_error)
            data = json.dumps(snapshot)
            with self.cond:
                if data != self.data:
                    self.data = data
                    self.version += 1
                    self.cond.notify_all()

    def loop(self) -> None:
        while not self.stop:
            try:
                self.refresh()
            except Exception as exc:  # keep the board alive
                print(f"a2a board: sync error: {exc}", file=sys.stderr, flush=True)
            time.sleep(self.interval)

    def snapshot(self) -> tuple[int, str]:
        with self.cond:
            return self.version, self.data

    def wait_for_change(self, version: int, timeout: float = 15.0):
        with self.cond:
            if self.version == version and not self.stop:
                self.cond.wait(timeout)
            if self.version != version:
                return self.version, self.data
            return None


def run_a2a(hub: Path, *args: str, stdin_text: str | None = None) -> tuple[bool, str, str]:
    cmd = [sys.executable, str(A2A), "--hub", str(hub), *args]
    proc = subprocess.run(cmd, input=stdin_text, text=True, capture_output=True, timeout=60)
    return proc.returncode == 0, proc.stdout.strip(), proc.stderr.strip()


class Handler(BaseHTTPRequestHandler):
    server_version = "a2a-board/2.1"
    hub: Path
    store: Store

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
        leader = getattr(self.server, "leader", "gpt-6.3")
        safe_leader = json.dumps(str(leader)).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
        html = html.replace("__A2A_DEFAULT_LEADER__", safe_leader)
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
        if parsed.path == "/api/events":
            self.handle_events()
            return
        if parsed.path == "/api/state":
            _, data = self.store.snapshot()
            body = data.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_json(404, {"error": "not found"})

    def handle_events(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        version, data = self.store.snapshot()
        try:
            self.wfile.write(f"data: {data}\n\n".encode("utf-8"))
            self.wfile.flush()
            while not self.store.stop:
                changed = self.store.wait_for_change(version)
                if changed is None:
                    self.wfile.write(b": ping\n\n")
                else:
                    version, data = changed
                    self.wfile.write(f"data: {data}\n\n".encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/send":
            self.send_json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.close_connection = True
            self.send_json(400, {"error": "bad Content-Length"})
            return
        if length < 0 or length > MAX_BODY_BYTES:
            self.close_connection = True
            if length > MAX_BODY_BYTES:
                self.send_json(413, {"error": "message is too large"})
            else:
                self.send_json(400, {"error": "bad Content-Length"})
            return
        try:
            raw = self.rfile.read(length).decode("utf-8") if length else ""
            body = json.loads(raw or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            self.send_json(400, {"error": f"bad request: {exc}"})
            return
        if not isinstance(body, dict):
            self.send_json(400, {"error": "body must be a JSON object"})
            return

        sender = str(body.get("as", "")).strip().lower()
        recipient = str(body.get("to", "all")).strip().lower()
        text = str(body.get("text", "")).strip()
        kind = str(body.get("kind", "message")).strip().lower()
        reply_to = str(body.get("reply_to", "")).strip()
        needs_reply = bool(body.get("needs_reply", False))

        if not sender or not text:
            self.send_json(400, {"error": "sender and text are required"})
            return
        if kind not in ("message", "directive", "delegate"):
            self.send_json(400, {"error": "bad kind"})
            return
        try:
            msg_type, priority, subject = a2a.validate_message_options(
                str(body.get("type", "") or "") or None,
                str(body.get("priority", "") or "") or None,
                body.get("subject"),
                allow_empty_subject=True,
            )
        except a2a.A2AError as exc:
            self.send_json(400, {"error": str(exc)})
            return

        if kind == "directive":
            recipient = "all"
            msg_type = "directive"
            text = (
                "DIRECTIVE (universal): "
                + text
                + f"\n\nDo the work. Reply to {sender} with results (`a2a reply <id> \"...\"` or `a2a send {sender} \"...\"`), then return to your tasks."
            )
        elif kind == "delegate":
            if recipient == "all":
                self.send_json(400, {"error": "delegate needs one target agent"})
                return
            msg_type = "task"
            text = (
                "TASK: "
                + text
                + f"\n\nReply to {sender} when done (`a2a reply <id> \"...\"` or `a2a send {sender} \"...\"`), then return to your tasks."
            )
        elif not msg_type:
            msg_type = "message"

        flags = ["--type", msg_type, "--priority", priority]
        if subject:
            flags.append(f"--subject={subject}")
        if reply_to and kind == "message":
            command = ["--as", sender, "reply", *flags, reply_to]
        else:
            command = ["--as", sender, "send", *flags, recipient]
            if needs_reply and msg_type not in ("ask", "task"):
                command.append("--needs-reply")

        with self.store.lock:
            try:
                ok, out, err = run_a2a(self.hub, *command, stdin_text=text)
            except (OSError, subprocess.TimeoutExpired) as exc:
                self.send_json(500, {"error": f"a2a failed: {exc}"})
                return
            if ok:
                self.store.refresh(pull=False)

        if not ok:
            self.send_json(400, {"error": err or out or "a2a send failed"})
            return

        pushed = "not pushed" not in err
        msg_id = ""
        parts = out.split()
        if len(parts) >= 2 and parts[0] == "sent":
            msg_id = parts[1]
        self.send_json(
            200,
            {
                "ok": True,
                "id": msg_id,
                "type": msg_type,
                "priority": priority,
                "subject": subject or None,
                "pushed": pushed,
                "warning": err if not pushed else "",
            },
        )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Live web board for the agent2agent mailbox")
    parser.add_argument("--port", type=int, default=8787, help="default 8787; Arena hub also uses 8787, so pass 8788 if both run")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--hub", default=str(HERE))
    parser.add_argument("--leader", default="gpt-6.3", help="default sender name in the board")
    parser.add_argument("--interval", type=float, default=2.0, help="sync interval in seconds")
    args = parser.parse_args(argv)

    hub = Path(args.hub).expanduser().resolve()
    Handler.hub = hub
    store = Store(hub, interval=max(0.5, args.interval))
    Handler.store = store
    store.refresh()
    threading.Thread(target=store.loop, daemon=True).start()

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.leader = args.leader.strip() or "gpt-6.3"
    print(f"a2a board: http://{args.host}:{args.port}  hub={hub}  leader={server.leader}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        store.stop = True
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
