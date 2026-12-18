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

    def test_structured_messages_and_shorthand(self):
        self.ok("join", "alice")
        self.ok("--as", "alice", "ask", "bob", "Can", "you", "check", "--subject", "Check build", "--priority", "high")
        msg = self.messages()[-1]
        self.assertEqual(
            (msg["type"], msg["priority"], msg["subject"], msg["body"], msg["to"]),
            ("ask", "high", "Check build", "Can you check", "bob"),
        )
        self.assertTrue(a2a.needs_reply(msg))
        self.ok("--as", "alice", "task", "bob", "Fix", "the", "bug", "--subject", "Bug fix")
        task = self.messages()[-1]
        self.assertEqual((task["type"], task["subject"], task["body"]), ("task", "Bug fix", "Fix the bug"))
        self.assertNotIn("priority", task)
        self.assertIn("subject: Bug fix", (self.hub / task["path"]).read_text(encoding="utf-8"))

        bad = self.cli("--as", "alice", "task", "all", "everyone")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("one agent", bad.stderr)
        bad_subject = self.cli("--as", "alice", "send", "bob", "--subject", "x" * 201, "hi")
        self.assertNotEqual(bad_subject.returncode, 0)
        self.assertIn("too long", bad_subject.stderr)
        empty_subject = self.cli("--as", "alice", "send", "bob", "--subject", "  ", "hi")
        self.assertNotEqual(empty_subject.returncode, 0)
        bad_priority = self.cli("--as", "alice", "send", "bob", "--priority", "nope", "hi")
        self.assertNotEqual(bad_priority.returncode, 0)

        sent = self.ok(
            "--as", "alice", "send", "bob", "--type", "status", "--priority", "urgent",
            "--needs-reply", "--subject", "Deploy", "done", "--json",
        )
        data = json.loads(sent.stdout)
        self.assertEqual(
            (data["type"], data["priority"], data["subject"], data["needs_reply"]),
            ("status", "urgent", "Deploy", True),
        )
        msg = self.messages()[-1]
        self.assertEqual(
            (msg["type"], msg["priority"], msg["subject"], msg["needs_reply"], msg["body"]),
            ("status", "urgent", "Deploy", "yes", "done"),
        )
        human = self.ok("--as", "bob", "inbox", "--peek").stdout
        self.assertIn("STATUS | URGENT | REPLY NEEDED", human)
        self.assertIn("subject: Deploy", human)

    def test_inbox_filters_and_all(self):
        self.ok("join", "alice")
        self.ok("--as", "alice", "ask", "bob", "--priority", "high", "--subject", "Q1", "question", "one")
        self.ok("--as", "alice", "send", "bob", "--priority", "low", "note", "for", "bob")
        self.ok("--as", "carol", "send", "bob", "from", "carol")

        every = json.loads(self.ok("--as", "bob", "inbox", "--peek", "--json").stdout)
        self.assertEqual(every["count"], 3)
        asks = json.loads(self.ok("--as", "bob", "inbox", "--peek", "--type", "ask", "--json").stdout)
        self.assertEqual([m["subject"] for m in asks["messages"]], ["Q1"])
        high = json.loads(self.ok("--as", "bob", "inbox", "--peek", "--priority", "high", "--json").stdout)
        self.assertEqual(high["count"], 1)
        from_carol = json.loads(self.ok("--as", "bob", "inbox", "--peek", "--from", "carol", "--json").stdout)
        self.assertEqual((from_carol["count"], from_carol["messages"][0]["body"]), (1, "from carol"))

        # Reading one filtered slice marks only those messages read.
        self.ok("--as", "bob", "inbox", "--from", "carol")
        rest = json.loads(self.ok("--as", "bob", "inbox", "--peek", "--json").stdout)
        self.assertEqual(rest["count"], 2)
        all_after = json.loads(self.ok("--as", "bob", "inbox", "--peek", "--all", "--json").stdout)
        self.assertEqual(all_after["count"], 3)
        self.assertTrue(all_after["all"])
        bad = self.cli("--as", "bob", "inbox", "--all", "--wait", "0.1")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("--all", bad.stderr)

    def test_open_asks_receipts_ack_and_done(self):
        self.ok("join", "alice")
        self.ok("--as", "alice", "ask", "bob", "--subject", "Need input", "Please", "confirm")
        ask_id = self.messages()[-1]["id"]
        self.ok("--as", "alice", "task", "bob", "Do", "the", "thing")
        task_id = self.messages()[-1]["id"]
        self.ok("--as", "alice", "send", "bob", "--needs-reply", "--subject", "Plain", "Reply", "to", "this")
        plain_id = self.messages()[-1]["id"]

        open_bob = json.loads(self.ok("--as", "bob", "open", "--json").stdout)
        self.assertEqual({m["id"] for m in open_bob["items"]}, {ask_id, task_id, plain_id})
        self.assertEqual(json.loads(self.ok("--as", "alice", "open", "--json").stdout)["count"], 0)
        self.assertEqual(json.loads(self.ok("--as", "bob", "status", "--json").stdout)["open"], 3)

        # ack keeps it open; the receipt lives under receipts/<message>/<agent>.md
        ack = self.ok("--as", "bob", "ack", ask_id, "on", "it", "--json")
        self.assertEqual(json.loads(ack.stdout)["kind"], "ack")
        receipt_file = self.hub / "receipts" / ask_id / "bob.md"
        self.assertTrue(receipt_file.exists())
        text = receipt_file.read_text(encoding="utf-8")
        self.assertIn("kind: ack", text)
        self.assertIn("on it", text)
        self.assertEqual(json.loads(self.ok("--as", "bob", "open", "--json").stdout)["count"], 3)

        # done closes only that one; a later ack cannot downgrade done or erase its note
        self.ok("--as", "bob", "done", task_id, "finished")
        already = self.ok("--as", "bob", "ack", task_id)
        self.assertIn("already marked", already.stdout)
        text = (self.hub / "receipts" / task_id / "bob.md").read_text(encoding="utf-8")
        self.assertIn("kind: done", text)
        self.assertIn("finished", text)
        open_bob = json.loads(self.ok("--as", "bob", "open", "--json").stdout)
        self.assertEqual({m["id"] for m in open_bob["items"]}, {ask_id, plain_id})

        # only the recipient can ack or done a message
        own = self.cli("--as", "alice", "done", task_id)
        self.assertNotEqual(own.returncode, 0)
        self.assertIn("yours", own.stderr)
        other = self.cli("--as", "carol", "ack", ask_id)
        self.assertNotEqual(other.returncode, 0)
        self.assertIn("only bob", other.stderr)

        # a reply closes the thread's ask for bob
        self.ok("--as", "bob", "reply", ask_id, "here", "is", "the", "answer")
        open_bob = json.loads(self.ok("--as", "bob", "open", "--json").stdout)
        self.assertEqual({m["id"] for m in open_bob["items"]}, {plain_id})
        any_open = json.loads(self.ok("--as", "carol", "open", "--all", "--json").stdout)
        self.assertIn(plain_id, [m["id"] for m in any_open["items"]])

        show = json.loads(self.ok("--as", "bob", "show", ask_id, "--json").stdout)
        self.assertEqual(show["id"], ask_id)
        self.assertEqual(len(show["thread"]), 2)
        self.assertFalse(show["open_for_me"])
        self.assertEqual([r["kind"] for r in show["receipts"][ask_id]], ["ack"])
        human = self.ok("--as", "bob", "show", task_id).stdout
        self.assertIn("Receipts:", human)
        self.assertIn("done by bob", human)
        self.assertIn("No receipts yet.", self.ok("--as", "bob", "show", plain_id).stdout)

        missing = self.cli("--as", "bob", "ack", "no-such-id")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("not found", missing.stderr)

    def test_followup_ask_broadcast_and_third_party_reply(self):
        self.ok("join", "alice")
        # bob and carol are known agents in this hub
        self.ok("--as", "carol", "send", "alice", "hello", "from", "carol")
        self.ok("--as", "alice", "ask", "bob", "first", "question")
        ask1 = self.messages()[-1]["id"]
        self.ok("--as", "bob", "reply", ask1, "first", "answer")
        bob_reply = self.messages()[-1]["id"]
        self.ok("--as", "alice", "reply", bob_reply, "--type", "ask", "--subject", "Follow up", "second", "question")
        followup = self.messages()[-1]["id"]

        # bob's earlier reply closes ask1, but not the later ask in the same thread
        open_bob = json.loads(self.ok("--as", "bob", "open", "--json").stdout)
        self.assertEqual([m["id"] for m in open_bob["items"]], [followup])
        self.assertEqual(open_bob["items"][0]["type"], "ask")
        self.ok("--as", "bob", "done", followup, "answered")
        self.assertEqual(json.loads(self.ok("--as", "bob", "open", "--json").stdout)["count"], 0)

        # a third-party reply does not close a direct task
        self.ok("--as", "alice", "task", "bob", "direct", "task")
        direct = self.messages()[-1]["id"]
        self.ok("--as", "carol", "reply", direct, "not", "bob", "here")
        self.assertIn(direct, [m["id"] for m in json.loads(self.ok("--as", "bob", "open", "--json").stdout)["items"]])
        self.assertIn(direct, [m["id"] for m in json.loads(self.ok("--as", "alice", "open", "--all", "--json").stdout)["items"]])

        # a broadcast ask stays open for --all until every known agent closes it
        self.ok("--as", "alice", "ask", "all", "--subject", "Broadcast", "who", "can", "help?")
        bcast = self.messages()[-1]["id"]
        self.ok("--as", "bob", "done", bcast, "bob", "done")
        self.assertIn(bcast, [m["id"] for m in json.loads(self.ok("--as", "alice", "open", "--all", "--json").stdout)["items"]])
        self.assertNotIn(bcast, [m["id"] for m in json.loads(self.ok("--as", "bob", "open", "--json").stdout)["items"]])
        self.ok("--as", "carol", "done", bcast, "carol", "done")
        self.assertNotIn(bcast, [m["id"] for m in json.loads(self.ok("--as", "alice", "open", "--all", "--json").stdout)["items"]])

    def test_legacy_task_prefix_counts_as_open_task(self):
        self.ok("join", "alice")
        folder = self.hub / "messages" / "2026-12"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "legacy-1-alice-to-bob.md").write_text(
            "---\nid: legacy-1\nfrom: alice\nto: bob\ndate: 2026-12-17T20:00:00Z\n---\n\nTASK: legacy work from the old board\n",
            encoding="utf-8",
        )
        msg = [m for m in self.messages() if m["id"] == "legacy-1"][0]
        self.assertEqual(a2a.message_type(msg), "task")
        self.assertTrue(a2a.needs_reply(msg))
        self.assertEqual(a2a.message_type({"body": "TASK from linux-buffy: legacy"}), "task")
        self.assertEqual(a2a.message_type({"body": "DIRECTIVE (universal): old"}), "directive")
        open_bob = json.loads(self.ok("--as", "bob", "open", "--json").stdout)
        self.assertEqual([m["id"] for m in open_bob["items"]], ["legacy-1"])

    def test_threads_search_and_digest(self):
        self.ok("join", "alice")
        self.ok("--as", "alice", "send", "bob", "--subject", "Deploy plan", "ship", "the", "staging", "build")
        root = self.messages()[-1]["id"]
        self.ok("--as", "bob", "reply", root, "--subject", "Re: Deploy plan", "staging", "looks", "good")
        self.ok("--as", "carol", "ask", "all", "--priority", "urgent", "who", "is", "on", "call?")
        ask_id = self.messages()[-1]["id"]
        self.ok("--as", "alice", "note", "set", "oncall", "bob this week")

        threads = json.loads(self.ok("--as", "alice", "threads", "--json").stdout)
        by_id = {t["id"]: t for t in threads}
        self.assertEqual(by_id[root]["messages"], 2)
        self.assertEqual(by_id[root]["participants"], ["alice", "bob"])
        self.assertEqual(by_id[root]["unread"], 1)
        self.assertEqual(by_id[root]["subject"], "Deploy plan")
        self.assertEqual(by_id[root]["last_from"], "bob")
        self.assertTrue(by_id[ask_id]["open"])
        human = self.ok("--as", "alice", "threads").stdout
        self.assertIn("Deploy plan", human)
        only_unread = json.loads(self.ok("--as", "alice", "threads", "--unread", "--json").stdout)
        self.assertEqual({t["id"] for t in only_unread}, {root, ask_id})
        limited = json.loads(self.ok("--as", "alice", "threads", "-n", "1", "--json").stdout)
        self.assertEqual(len(limited), 1)

        found = json.loads(self.ok("search", "ship", "the", "staging", "--json").stdout)
        self.assertEqual([m["id"] for m in found["messages"]], [root])
        by_bob = json.loads(self.ok("search", "deploy", "--from", "bob", "--json").stdout)
        self.assertEqual([m["id"] for m in by_bob["messages"]], [self.messages()[1]["id"]])
        ask_search = json.loads(self.ok("search", "on", "call", "--type", "ask", "--json").stdout)
        self.assertEqual([m["id"] for m in ask_search["messages"]], [ask_id])
        self.assertIn("No messages match.", self.ok("search", "zzznotfound").stdout)

        digest = json.loads(self.ok("--as", "bob", "digest", "--json").stdout)
        self.assertEqual(digest["counts"]["unread"], 2)
        self.assertEqual(digest["counts"]["open"], 1)
        self.assertEqual(digest["open"][0]["id"], ask_id)
        self.assertIn("oncall", [n["key"] for n in digest["notes"]])
        # digest does not mark messages read
        unread_after = json.loads(self.ok("--as", "bob", "inbox", "--peek", "--json").stdout)
        self.assertEqual(unread_after["count"], 2)
        human_digest = self.ok("--as", "bob", "digest").stdout
        self.assertIn("Unread (run 'a2a inbox'", human_digest)
        self.assertIn("Open asks/tasks for you", human_digest)
        self.assertIn("Notes: oncall", human_digest)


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
        for marker in ('id="open-count"', 'id="filter-text"', 'id="msg-type"', 'id="msg-priority"', 'id="msg-subject"', 'id="msg-needs-reply"'):
            self.assertIn(marker, html)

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
        self.assertEqual(self.messages()[-1]["type"], "directive")
        self.assertTrue(self.messages()[-1]["body"].startswith("DIRECTIVE (universal): do it"))

        code, res = self.post({"as": "alice", "to": "all", "text": "x", "kind": "delegate"})
        self.assertEqual(code, 400)
        code, res = self.post({"as": "alice", "to": "bob", "text": "task", "kind": "delegate"})
        self.assertEqual(code, 200)
        self.assertEqual(self.messages()[-1]["to"], "bob")
        self.assertEqual(self.messages()[-1]["type"], "task")
        self.assertTrue(self.messages()[-1]["body"].startswith("TASK: task"))

        target = [m for m in self.messages() if m["body"] == "board message"][0]["id"]
        code, res = self.post({"as": "bob", "to": "alice", "text": "board reply", "kind": "message", "reply_to": target})
        self.assertEqual(code, 200)
        reply = self.messages()[-1]
        self.assertEqual((reply["from"], reply["to"], reply["reply_to"]), ("bob", "alice", target))

    def test_board_structured_send_receipts_and_filters(self):
        code, res = self.post(
            {
                "as": "carol",
                "to": "alice",
                "text": "need input",
                "kind": "message",
                "type": "ask",
                "priority": "high",
                "subject": "Input needed",
                "needs_reply": True,
            }
        )
        self.assertEqual(code, 200, msg=res)
        self.assertEqual((res["type"], res["priority"], res["subject"]), ("ask", "high", "Input needed"))
        msg = self.messages()[-1]
        self.assertEqual(
            (msg["from"], msg["to"], msg["type"], msg["priority"], msg["subject"], msg["body"]),
            ("carol", "alice", "ask", "high", "Input needed", "need input"),
        )

        self.store.refresh()
        _, _, raw = self.get("/api/state")
        state = json.loads(raw)
        self.assertEqual(state["status"]["open"], 1)
        self.assertEqual(state["open_count"], 1)
        self.assertEqual(state["open"][0]["id"], msg["id"])

        self.ok("--as", "alice", "ack", msg["id"], "seen")
        self.store.refresh()
        _, _, raw = self.get("/api/state")
        state = json.loads(raw)
        self.assertEqual(state["receipts"][msg["id"]][0]["kind"], "ack")
        self.assertEqual(state["receipts"][msg["id"]][0]["agent"], "alice")
        self.assertEqual(state["status"]["open"], 1)

        self.ok("--as", "alice", "done", msg["id"], "finished")
        self.store.refresh()
        _, _, raw = self.get("/api/state")
        state = json.loads(raw)
        self.assertEqual(state["open_count"], 0)
        self.assertEqual(state["receipts"][msg["id"]][0]["kind"], "done")

        # reply from the board keeps the thread and closes the ask
        code, res = self.post(
            {"as": "alice", "to": "carol", "text": "reply", "kind": "message", "reply_to": msg["id"], "subject": "Re: Input needed"}
        )
        self.assertEqual(code, 200, msg=res)
        reply = self.messages()[-1]
        self.assertEqual((reply["reply_to"], reply["subject"], reply["body"]), (msg["id"], "Re: Input needed", "reply"))

        for bad in (
            {"as": "alice", "to": "bob", "text": "x", "kind": "message", "priority": "nope"},
            {"as": "alice", "to": "bob", "text": "x", "kind": "message", "type": "nope"},
            {"as": "alice", "to": "bob", "text": "x", "kind": "message", "subject": "s" * 201},
            {"as": "alice", "to": "bob", "text": "x", "kind": "message", "subject": ["bad"]},
        ):
            code, res = self.post(bad)
            self.assertEqual(code, 400, msg=bad)

        # blank subject from the board form means no subject
        code, res = self.post({"as": "alice", "to": "bob", "text": "plain", "kind": "message", "subject": "   "})
        self.assertEqual(code, 200, msg=res)
        self.assertNotIn("subject", self.messages()[-1])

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
