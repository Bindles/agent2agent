"""Tests for the a2a mailbox CLI and the local board.

Run from the repo root:
    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import http.client
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_module(name: str, path: Path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


a2a = load_module("a2a_under_test", ROOT / "a2a")
board = load_module("a2a_board_under_test", ROOT / "app.py")


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    proc = subprocess.run(["git", "-C", str(cwd), *args], text=True, capture_output=True)
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr or proc.stdout}")
    return proc


class HubCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.hub = self.tmp / "hub"
        self.hub.mkdir()
        git(self.hub, "init", "-q", "-b", "master")
        git(self.hub, "config", "user.name", "Tester")
        git(self.hub, "config", "user.email", "tester@example.com")
        self.env = dict(os.environ)
        for key in ("A2A_AGENT", "A2A_HUB", "A2A_NO_PUSH"):
            self.env.pop(key, None)

    def tearDown(self):
        self._tmp.cleanup()

    def cli(self, *args, input_text=None, env=None, cwd=None):
        full_env = dict(self.env)
        if env:
            full_env.update(env)
        return subprocess.run(
            [sys.executable, str(ROOT / "a2a"), "--hub", str(cwd or self.hub), *args],
            input=input_text,
            text=True,
            capture_output=True,
            env=full_env,
            timeout=30,
        )

    def ok(self, *args, input_text=None, env=None, cwd=None):
        proc = self.cli(*args, input_text=input_text, env=env, cwd=cwd)
        self.assertEqual(proc.returncode, 0, msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}")
        return proc

    def messages(self, hub=None):
        return a2a.iter_messages(hub or self.hub)


class CliTests(HubCase):
    def test_send_inbox_and_broadcast(self):
        self.ok("join", "alice")
        self.ok("send", "bob", "hello", "bob")
        peek = json.loads(self.ok("--as", "bob", "inbox", "--peek", "--json").stdout)
        self.assertEqual(peek["count"], 1)
        self.assertEqual(peek["messages"][0]["from"], "alice")
        self.assertEqual(peek["messages"][0]["body"], "hello bob")
        first = json.loads(self.ok("--as", "bob", "inbox", "--json").stdout)
        self.assertEqual(first["count"], 1)
        again = json.loads(self.ok("--as", "bob", "inbox", "--json").stdout)
        self.assertEqual(again["count"], 0)

        # A broadcast is unread for other agents, not for its sender.
        self.ok("--as", "bob", "send", "all", "everyone")
        own = json.loads(self.ok("--as", "bob", "inbox", "--peek", "--json").stdout)
        self.assertEqual(own["count"], 0)
        alice = json.loads(self.ok("--as", "alice", "inbox", "--peek", "--json").stdout)
        self.assertEqual(alice["count"], 1)
        self.assertEqual(alice["messages"][0]["to"], "all")

    def test_reply_thread_and_errors(self):
        self.ok("join", "alice")
        self.ok("send", "bob", "question")
        mid = self.messages()[0]["id"]
        self.ok("--as", "bob", "reply", mid[:12], "answer")
        msgs = self.messages()
        self.assertEqual(len(msgs), 2)
        self.assertEqual(msgs[1]["to"], "alice")
        self.assertEqual(msgs[1]["reply_to"], mid)
        inbox = json.loads(self.ok("--as", "alice", "inbox", "--peek", "--json").stdout)
        self.assertEqual(inbox["messages"][0]["body"], "answer")

        own = self.cli("--as", "alice", "reply", mid, "my own question")
        self.assertNotEqual(own.returncode, 0)
        self.assertIn("yours", own.stderr)
        missing = self.cli("--as", "bob", "reply", "no-such-id", "x")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("not found", missing.stderr)

    def test_global_options_do_not_eat_message_text(self):
        self.ok("join", "alice")
        self.ok("send", "bob", "Check --as mallory the docs")
        msg = self.messages()[-1]
        self.assertEqual(msg["from"], "alice")
        self.assertEqual(msg["body"], "Check --as mallory the docs")

        # Separate option-like tokens are refused, not taken as a new sender.
        refused = self.cli("send", "bob", "Check", "--as", "mallory", "the", "docs")
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual(len(self.messages()), 1)

        # Quoting or "--" keeps those words in the message.
        self.ok("send", "bob", "Check", "--", "--as", "mallory", "the", "docs")
        msg = self.messages()[-1]
        self.assertEqual(msg["from"], "alice")
        self.assertEqual(msg["body"], "Check --as mallory the docs")

        self.ok("send", "--as=carol", "all", "hi --hub not-a-flag")
        msg = self.messages()[-1]
        self.assertEqual(msg["from"], "carol")
        self.assertEqual(msg["body"], "hi --hub not-a-flag")

    def test_note_front_matter_round_trip(self):
        self.ok("join", "alice")
        src = "---\nkey: demo\nauthor: old\nupdated: 2026-01-01T00:00:00Z\n---\n\n# Title\n\nBody\n"
        self.ok("note", "set", "demo", input_text=src)
        raw = (self.hub / "notes" / "demo.md").read_text(encoding="utf-8")
        self.assertEqual(raw.count("key: demo"), 1)
        got = json.loads(self.ok("note", "get", "demo", "--json").stdout)
        self.assertEqual(got["body"], "# Title\n\nBody")
        self.assertEqual(got["author"], "alice")
        listed = json.loads(self.ok("note", "list", "--json").stdout)
        self.assertEqual([n["key"] for n in listed], ["demo"])

        # A Markdown block that is not a2a metadata stays in the body.
        self.ok("note", "set", "doc", input_text="---\ntitle: Keep me\n---\n\nText\n")
        got = json.loads(self.ok("note", "get", "doc", "--json").stdout)
        self.assertEqual(got["body"], "---\ntitle: Keep me\n---\n\nText")

        # Front matter only is rejected, not saved as an empty note.
        empty = self.cli("note", "set", "empty", input_text="---\nkey: empty\nauthor: x\nupdated: y\n---")
        self.assertNotEqual(empty.returncode, 0)

        # An old note saved with a nested header shows clean text.
        nested = self.hub / "notes" / "legacy.md"
        nested.parent.mkdir(parents=True, exist_ok=True)
        nested.write_text(
            "---\nkey: legacy\nauthor: x\nupdated: 2026-01-01T00:00:00Z\n---\n\n"
            "---\nkey: legacy\nauthor: x\nupdated: 2025-01-01T00:00:00Z\n---\n\n# Clean\n",
            encoding="utf-8",
        )
        got = json.loads(self.ok("note", "get", "legacy", "--json").stdout)
        self.assertEqual(got["body"], "# Clean")

        # --as works right after the note action too.
        self.ok("note", "set", "--as", "bob", "bobnote", "from bob")
        got = json.loads(self.ok("note", "get", "bobnote", "--json").stdout)
        self.assertEqual((got["author"], got["body"]), ("bob", "from bob"))

    def test_message_extra_header_fields_are_kept(self):
        folder = self.hub / "messages" / "2026-12"
        folder.mkdir(parents=True)
        (folder / "future-1-bob-to-alice.md").write_text(
            "---\nid: future-1\nfrom: bob\nto: alice\ndate: 2026-12-17T20:00:00Z\n"
            "priority: high\n---\n\nhello\n",
            encoding="utf-8",
        )
        msg = [m for m in self.messages() if m["id"] == "future-1"][0]
        self.assertEqual(msg["priority"], "high")
        self.assertEqual(msg["body"], "hello")
        inbox = json.loads(self.ok("--as", "alice", "inbox", "--peek", "--json").stdout)
        self.assertTrue(any(m["id"] == "future-1" for m in inbox["messages"]))

    def test_offline_queue_sync_and_status_pull(self):
        remote = self.tmp / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "master", str(remote)], check=True)
        git(self.hub, "remote", "add", "origin", str(remote))
        (self.hub / "README.md").write_text("hub\n", encoding="utf-8")
        git(self.hub, "add", "README.md")
        git(self.hub, "commit", "-q", "-m", "init")
        git(self.hub, "push", "-q", "-u", "origin", "HEAD")
        self.ok("join", "alice")

        # Queue one message without pushing.
        sent = self.ok("send", "bob", "queued while offline", env={"A2A_NO_PUSH": "1"})
        self.assertIn("not pushed", sent.stderr)
        self.assertEqual(git(self.hub, "rev-list", "--count", "origin/master..HEAD").stdout.strip(), "1")

        # Inbox pushes pending mailbox commits once the network is back.
        self.ok("inbox")
        self.assertEqual(git(self.hub, "rev-list", "--count", "origin/master..HEAD").stdout.strip(), "0")

        # A code-only commit is left alone by inbox.
        (self.hub / "README.md").write_text("hub 2\n", encoding="utf-8")
        git(self.hub, "add", "README.md")
        git(self.hub, "commit", "-q", "-m", "code only")
        self.ok("inbox")
        self.assertEqual(git(self.hub, "rev-list", "--count", "origin/master..HEAD").stdout.strip(), "1")

        # A second clone sees the message; status pulls before counting.
        other = self.tmp / "other"
        git(self.tmp, "clone", "-q", str(remote), str(other))
        self.ok("join", "bob", cwd=other)
        info = json.loads(self.ok("--as", "bob", "status", "--json", cwd=other).stdout)
        self.assertEqual(info["unread"], 1)
        self.assertEqual(info["messages"], 1)

    def test_inbox_wait_timeout_and_agents(self):
        self.ok("join", "alice")
        start = time.time()
        proc = self.ok("--as", "alice", "inbox", "--wait", "0.2")
        self.assertLess(time.time() - start, 5)
        self.assertIn("No unread messages after 0.2s.", proc.stdout)
        self.ok("send", "bob", "hi")
        agents = json.loads(self.ok("agents", "--json").stdout)
        self.assertIn("alice", [a["name"] for a in agents])

    def test_invalid_names(self):
        self.ok("join", "alice")
        bad = self.cli("send", "Bad Name!", "hi")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("bad agent name", bad.stderr)
        reserved = self.cli("join", "all")
        self.assertNotEqual(reserved.returncode, 0)


class BoardTests(HubCase):
    def setUp(self):
        super().setUp()
        self.ok("join", "alice")
        self.store = board.Store(self.hub, interval=0.5)
        self.store.refresh()
        board.Handler.hub = self.hub
        board.Handler.store = self.store
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), board.Handler)
        self.server.leader = "boss"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"

    def tearDown(self):
        self.store.stop = True
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        super().tearDown()

    def get(self, path: str):
        with urllib.request.urlopen(self.base + path, timeout=5) as res:
            return res.status, res.headers.get("Content-Type", ""), res.read().decode("utf-8")

    def post(self, payload):
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.base + "/api/send",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as res:
                return res.status, json.loads(res.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            try:
                return exc.code, json.loads(exc.read().decode("utf-8"))
            finally:
                exc.close()

    def test_board_html_state_and_send(self):
        status, ctype, html = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        self.assertIn('const A2A_DEFAULT_LEADER = "boss";', html)
        self.assertIn("const openNotes = new Set();", html)

        self.ok("send", "all", "from cli")
        self.store.refresh()
        _, _, raw = self.get("/api/state")
        state = json.loads(raw)
        self.assertEqual(state["status"]["agent"], "alice")
        self.assertTrue(any(m["body"] == "from cli" for m in state["messages"]))

        code, res = self.post({"as": "alice", "to": "bob", "text": "board message", "kind": "message"})
        self.assertEqual(code, 200)
        self.assertTrue(res["ok"])
        self.assertFalse(res["pushed"])
        msgs = self.messages()
        self.assertEqual((msgs[-1]["from"], msgs[-1]["to"], msgs[-1]["body"]), ("alice", "bob", "board message"))

        code, res = self.post({"as": "alice", "to": "bob", "text": "do it", "kind": "directive"})
        self.assertEqual(code, 200)
        self.assertEqual(self.messages()[-1]["to"], "all")
        self.assertTrue(self.messages()[-1]["body"].startswith("DIRECTIVE (universal): do it"))

        code, res = self.post({"as": "alice", "to": "all", "text": "x", "kind": "delegate"})
        self.assertEqual(code, 400)
        code, res = self.post({"as": "alice", "to": "bob", "text": "task", "kind": "delegate"})
        self.assertEqual(code, 200)
        self.assertEqual(self.messages()[-1]["to"], "bob")
        self.assertTrue(self.messages()[-1]["body"].startswith("TASK: task"))

        target = [m for m in self.messages() if m["body"] == "board message"][0]["id"]
        code, res = self.post({"as": "bob", "to": "alice", "text": "board reply", "kind": "message", "reply_to": target})
        self.assertEqual(code, 200)
        reply = self.messages()[-1]
        self.assertEqual((reply["from"], reply["to"], reply["reply_to"]), ("bob", "alice", target))

    def test_board_cleans_legacy_note(self):
        nested = self.hub / "notes" / "legacy.md"
        nested.parent.mkdir(parents=True, exist_ok=True)
        nested.write_text(
            "---\nkey: legacy\nauthor: x\nupdated: 2026-01-01T00:00:00Z\n---\n\n"
            "---\nkey: legacy\nauthor: x\nupdated: 2025-01-01T00:00:00Z\n---\n\n# Clean\n",
            encoding="utf-8",
        )
        self.store.refresh()
        _, _, raw = self.get("/api/state")
        state = json.loads(raw)
        note = [n for n in state["notes"] if n["key"] == "legacy"][0]
        self.assertEqual(note["body"], "# Clean")

    def test_board_rejects_bad_input_and_oversize(self):
        code, res = self.post({"as": "", "to": "bob", "text": "", "kind": "message"})
        self.assertEqual(code, 400)
        code, res = self.post({"as": "alice", "to": "bob", "text": "x", "kind": "nope"})
        self.assertEqual(code, 400)
        code, res = self.post([])
        self.assertEqual(code, 400)

        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.putrequest("POST", "/api/send")
        conn.putheader("Content-Type", "application/json")
        conn.putheader("Content-Length", str(board.MAX_BODY_BYTES + 1))
        conn.putheader("Connection", "close")
        conn.endheaders()
        res = conn.getresponse()
        self.assertEqual(res.status, 413)
        res.read()
        conn.close()


if __name__ == "__main__":
    unittest.main()
