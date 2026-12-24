"""Tests for the a2a mailbox CLI, the local hub server and the web app.

Run from the repo root:
    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import http.client
import importlib.machinery
import importlib.util
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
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

    def test_say_and_fleet(self):
        self.ok("join", "alice")
        sent = self.ok(
            "say", "--to", "bob", "--subject", "Plan", "--type", "task",
            "--status", "building fleet | next: run tests | waiting on Alexandra: no", "please", "check",
        )
        self.assertIn("sent ", sent.stdout)
        msg = self.messages()[-1]
        self.assertEqual((msg["from"], msg["to"], msg["type"], msg["subject"], msg["body"]),
                         ("alice", "bob", "task", "Plan", "please check"))
        status_file = self.hub / "status" / "alice.md"
        line = status_file.read_text(encoding="utf-8").strip()
        parts = [p.strip() for p in line.split("|")]
        self.assertEqual(len(parts), 5)
        self.assertEqual(parts[0], "alice")
        self.assertEqual(parts[2], "building fleet")
        self.assertEqual(parts[3], "next: run tests")
        self.assertEqual(parts[4], "waiting on Alexandra: no")
        datetime.strptime(parts[1], "%Y-%m-%dT%H:%M:%SZ")

        # Text can come from stdin, and --status is optional.
        self.ok("say", "--to", "bob", "--type", "report", input_text="stdin body\n")
        self.assertEqual(self.messages()[-1]["body"], "stdin body")
        self.assertEqual(self.messages()[-1]["type"], "report")

        # Reading a message writes one small receipt per message and agent.
        inbox = self.ok("--as", "bob", "inbox").stdout
        self.assertIn("please check", inbox)
        self.assertNotIn("receipts/", inbox)
        receipt = self.hub / "receipts" / f"{msg['id']}-bob.md"
        self.assertTrue(receipt.exists())
        text = receipt.read_text(encoding="utf-8")
        self.assertIn("agent: bob", text)
        self.assertIn("message: " + msg["id"], text)

        # fleet shows every status line with an age and marks old lines asleep.
        old = (datetime.now(timezone.utc) - timedelta(hours=13)).strftime("%Y-%m-%dT%H:%M:%SZ")
        (self.hub / "status" / "bob.md").write_text(
            f"bob | {old} | waiting | next: - | waiting on Alexandra: no\n", encoding="utf-8"
        )
        fleet = self.ok("fleet").stdout.splitlines()
        self.assertEqual(len(fleet), 2)
        alice_line = [l for l in fleet if l.startswith("alice | ")][0]
        bob_line = [l for l in fleet if l.startswith("bob | ")][0]
        self.assertIn("ago]", alice_line)
        self.assertNotIn("asleep", alice_line)
        self.assertIn("ago]", bob_line)
        self.assertIn("asleep", bob_line)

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


class HubServerCase(HubCase):
    def setUp(self):
        super().setUp()
        self.ok("join", "alice")
        self.server, self.ctx = board.make_server("127.0.0.1", 0, self.hub, "alice", sync_interval=3600.0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"
        self.info_path = board.store.server_info_path(self.hub)

    def tearDown(self):
        self.ctx.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
        board.remove_server_info(self.hub)
        super().tearDown()

    def request(self, method, path, payload=None, raw=None, headers=None, timeout=10):
        data = raw if raw is not None else (json.dumps(payload).encode("utf-8") if payload is not None else None)
        req = urllib.request.Request(self.base + path, data=data, method=method)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        for key, value in (headers or {}).items():
            req.add_header(key, value)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return res.status, res.headers.get("Content-Type", ""), res.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            try:
                return exc.code, exc.headers.get("Content-Type", ""), exc.read().decode("utf-8")
            finally:
                exc.close()

    def get_json(self, path):
        code, ctype, body = self.request("GET", path)
        self.assertIn("application/json", ctype)
        return code, json.loads(body)

    def post_json(self, path, payload):
        code, ctype, body = self.request("POST", path, payload)
        self.assertIn("application/json", ctype)
        return code, json.loads(body)

    def message_files(self):
        return sorted((self.hub / "messages").glob("*/*.md"))


class HubServerTests(HubServerCase):
    def test_page_health_state_and_ui_markers(self):
        status, ctype, html = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        for marker in (
            "<title>a2a hub",
            'id="app"',
            'id="identity-select"',
            'id="thread-view"',
            'id="search-input"',
            'id="compose-text"',
            'id="compose-kind"',
            'id="filter-type"',
            'id="filter-priority"',
            'id="notes-bar"',
            'id="note-save"',
            'id="reply-text"',
            'Copy ID',
            "const openNotes = new Set();",
            "new EventSource('/api/events'",
            "grid-template-columns: 236px",
        ):
            self.assertIn(marker, html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        self.assertIn("Acting as", html)

        code, health = self.get_json("/api/health")
        self.assertEqual(code, 200)
        self.assertTrue(health["ok"])
        self.assertEqual(Path(health["hub"]).resolve(), self.hub.resolve())
        self.assertEqual(health["version"], board.VERSION)

        info = json.loads(self.info_path.read_text(encoding="utf-8"))
        self.assertEqual(info["url"], self.base)
        self.assertEqual(info["leader"], "alice")

        code, state = self.get_json("/api/state")
        self.assertEqual(code, 200)
        self.assertEqual(state["status"]["agent"], "alice")
        self.assertEqual(state["status"]["unread"], 0)
        self.assertEqual(state["open_count"], 0)
        self.assertEqual(state["messages"], [])
        self.assertIn("threads", state)
        self.assertIn("agents", state)
        self.assertIn("sync_ok", state)

        code, state = self.get_json("/api/state?agent=bob")
        self.assertEqual(code, 200)
        self.assertEqual(state["status"]["agent"], "bob")

        code, err = self.get_json("/api/state?agent=" + urllib.parse.quote("Bad Name!"))
        self.assertEqual(code, 400)
        self.assertIn("error", err)
        code, err = self.get_json("/api/nope")
        self.assertEqual(code, 404)
        code, err = self.post_json("/api/nope", {})
        self.assertEqual(code, 404)

    def test_send_thread_receipts_reads_search_notes_and_sync(self):
        code, res = self.post_json(
            "/api/send",
            {
                "as": "alice",
                "to": "bob",
                "text": "need input",
                "kind": "message",
                "type": "ask",
                "priority": "high",
                "subject": "Input needed",
                "needs_reply": True,
            },
        )
        self.assertEqual(code, 200, msg=res)
        self.assertTrue(res["ok"])
        self.assertEqual((res["type"], res["priority"], res["subject"], res["to"]), ("ask", "high", "Input needed", "bob"))
        self.assertTrue(res["queued"])
        self.assertFalse(res["pushed"])
        ask_id = res["id"]
        self.assertEqual(self.message_files(), [])

        code, res = self.post_json("/api/send", {"as": "alice", "to": "bob", "text": "plain", "kind": "message", "subject": "   "})
        self.assertEqual(code, 200, msg=res)
        self.assertIsNone(res["subject"])
        plain_id = res["id"]

        code, state_bob = self.get_json("/api/state?agent=bob")
        self.assertEqual(state_bob["status"]["unread"], 2)
        self.assertEqual(state_bob["status"]["messages"], 2)
        self.assertEqual(state_bob["open_count"], 1)
        self.assertEqual(state_bob["open"][0]["id"], ask_id)
        self.assertEqual(set(state_bob["unread_ids"]), {ask_id, plain_id})

        # only the recipient can ack/done
        code, err = self.post_json("/api/receipt", {"agent": "carol", "id": ask_id, "kind": "ack"})
        self.assertEqual(code, 400)
        self.assertIn("only bob", err["error"])
        code, err = self.post_json("/api/receipt", {"agent": "alice", "id": ask_id, "kind": "ack"})
        self.assertEqual(code, 400)
        self.assertIn("yours", err["error"])

        code, ack = self.post_json("/api/receipt", {"agent": "bob", "id": ask_id, "kind": "ack", "text": "seen"})
        self.assertEqual(code, 200, msg=ack)
        self.assertEqual((ack["kind"], ack["status"]), ("ack", "ok"))
        code, state_bob = self.get_json("/api/state?agent=bob")
        self.assertEqual(state_bob["open_count"], 1)
        self.assertEqual(state_bob["receipts"][ask_id][0]["kind"], "ack")
        self.assertEqual(state_bob["receipts"][ask_id][0]["agent"], "bob")
        self.assertEqual(state_bob["receipts"][ask_id][0]["body"], "seen")

        # a reply from bob keeps the thread and closes the ask for bob
        code, res = self.post_json(
            "/api/send",
            {"as": "bob", "to": "alice", "text": "here you go", "kind": "message", "reply_to": ask_id, "subject": "Re: Input needed"},
        )
        self.assertEqual(code, 200, msg=res)
        reply_id = res["id"]
        self.assertEqual(res["to"], "alice")
        code, state_bob = self.get_json("/api/state?agent=bob")
        self.assertEqual(state_bob["open_count"], 0)
        code, state_alice = self.get_json("/api/state?agent=alice")
        self.assertEqual(state_alice["status"]["unread"], 1)
        self.assertEqual(state_alice["unread_ids"], [reply_id])
        self.assertEqual(state_alice["status"]["open"], 0)
        self.assertEqual(len(state_alice["threads"]), 2)

        code, thread = self.get_json(f"/api/thread?id={ask_id}&agent=alice")
        self.assertEqual(code, 200)
        self.assertEqual(thread["id"], ask_id)
        self.assertEqual([m["id"] for m in thread["thread"]], [ask_id, reply_id])
        self.assertFalse(thread["open_for_me"])
        self.assertEqual(thread["receipts"][ask_id][0]["kind"], "ack")
        self.assertEqual(thread["receipts"][ask_id][0]["agent"], "bob")
        code, thread = self.get_json(f"/api/thread?id={reply_id}&agent=bob")
        self.assertEqual(thread["id"], ask_id)
        self.assertTrue(thread["open_for_me"] is False)

        # mark read, mirror to the file-mode state file
        code, read = self.post_json("/api/read", {"agent": "alice", "ids": [reply_id]})
        self.assertEqual(code, 200)
        self.assertEqual(read["marked"], 1)
        code, state_alice = self.get_json("/api/state?agent=alice")
        self.assertEqual(state_alice["status"]["unread"], 0)
        code, state_after = self.get_json("/api/state?agent=alice")
        self.assertEqual(state_after["status"]["unread"], 0)
        state_file = a2a.load_state(self.hub)
        self.assertIn(reply_id, state_file["seen"]["alice"])

        # search and notes
        code, found = self.get_json("/api/search?q=need%20input&from=alice&limit=10")
        self.assertEqual(code, 200)
        self.assertEqual(found["count"], 1)
        self.assertEqual(found["messages"][0]["id"], ask_id)
        code, found = self.get_json("/api/search?q=here&from=bob")
        self.assertEqual([m["id"] for m in found["messages"]], [reply_id])
        code, found = self.get_json("/api/search?q=%20")
        self.assertEqual(found["count"], 0)
        code, err = self.get_json("/api/search?q=x&type=nope")
        self.assertEqual(code, 400)

        code, note = self.post_json("/api/note", {"agent": "alice", "key": "OnCall", "text": "# Runbook\n\nbob this week"})
        self.assertEqual(code, 200, msg=note)
        self.assertEqual(note["key"], "oncall")
        code, state_alice = self.get_json("/api/state?agent=alice")
        saved = [n for n in state_alice["notes"] if n["key"] == "oncall"][0]
        self.assertEqual(saved["body"], "# Runbook\n\nbob this week")
        self.assertEqual(saved["author"], "alice")

        # delegated task, done receipt, and ack-after-done cannot downgrade it
        code, res = self.post_json(
            "/api/send", {"as": "alice", "to": "bob", "text": "fix bug", "kind": "delegate", "subject": "Bug"}
        )
        self.assertEqual(code, 200, msg=res)
        task_id = res["id"]
        self.assertEqual((res["type"], res["to"], res["subject"]), ("task", "bob", "Bug"))
        code, done = self.post_json("/api/receipt", {"agent": "bob", "id": task_id, "kind": "done", "text": "finished"})
        self.assertEqual(code, 200, msg=done)
        code, already = self.post_json("/api/receipt", {"agent": "bob", "id": task_id, "kind": "ack"})
        self.assertEqual(code, 200)
        self.assertEqual((already["status"], already["kind"]), ("already", "done"))
        code, state_bob = self.get_json("/api/state?agent=bob")
        self.assertEqual(state_bob["receipts"][task_id][0]["kind"], "done")
        self.assertEqual(state_bob["receipts"][task_id][0]["body"], "finished")
        self.assertEqual(state_bob["open_count"], 0)

        # directive ignores the target field and goes to all
        code, res = self.post_json(
            "/api/send", {"as": "alice", "to": "Bad Name!", "text": "do it", "kind": "directive"}
        )
        self.assertEqual(code, 200, msg=res)
        self.assertEqual((res["to"], res["type"]), ("all", "directive"))
        directive_id = res["id"]

        # sync flushes the outbox through git and writes compatible files
        code, sync = self.post_json("/api/sync", {})
        self.assertEqual(code, 200, msg=sync)
        self.assertFalse(sync["remote"])
        self.assertEqual(sync["error"], "")
        self.assertEqual(sync["flushed"], 8)
        code, sync2 = self.post_json("/api/sync", {})
        self.assertEqual(sync2["flushed"], 0)

        files = self.message_files()
        self.assertEqual(len(files), 5)
        ask_file = [p for p in files if p.name.startswith(ask_id)][0]
        text = ask_file.read_text(encoding="utf-8")
        for expected in ("id: " + ask_id, "from: alice", "to: bob", "type: ask", "priority: high", "subject: Input needed"):
            self.assertIn(expected, text)
        plain_file = [p for p in files if p.name.startswith(plain_id)][0]
        self.assertNotIn("subject:", plain_file.read_text(encoding="utf-8"))
        directive_file = [p for p in files if p.name.startswith(directive_id)][0]
        self.assertIn("DIRECTIVE (universal): do it", directive_file.read_text(encoding="utf-8"))
        self.assertEqual(len(list((self.hub / "receipts").glob("*/*.md"))), 2)
        self.assertTrue((self.hub / "receipts" / ask_id / "bob.md").exists())
        self.assertTrue((self.hub / "receipts" / task_id / "bob.md").exists())
        note_file = self.hub / "notes" / "oncall.md"
        self.assertIn("bob this week", note_file.read_text(encoding="utf-8"))
        log = git(self.hub, "log", "-1", "--pretty=%s").stdout
        self.assertIn("a2a: hub sync (8 items)", log)

        # the file-mode CLI still reads what the hub exported
        board.remove_server_info(self.hub)
        show = json.loads(self.ok("--as", "alice", "show", ask_id, "--json").stdout)
        self.assertEqual([m["id"] for m in show["thread"]], [ask_id, reply_id])
        self.assertEqual(show["receipts"][ask_id][0]["kind"], "ack")

    def test_events_stream_pushes_live_state(self):
        sock = socket.create_connection(("127.0.0.1", self.port), timeout=6)
        buf = b""
        try:
            sock.sendall(
                f"GET /api/events?agent=alice HTTP/1.0\r\nHost: 127.0.0.1:{self.port}\r\nAccept: text/event-stream\r\n\r\n".encode()
            )
            while b"\r\n\r\n" not in buf:
                chunk = sock.recv(4096)
                self.assertTrue(chunk, "event stream closed before headers")
                buf += chunk
            head, buf = buf.split(b"\r\n\r\n", 1)
            self.assertIn(b"200 OK", head)
            self.assertIn(b"text/event-stream", head)

            def next_event():
                nonlocal buf
                deadline = time.time() + 6
                while True:
                    while b"\n\n" in buf:
                        raw, buf = buf.split(b"\n\n", 1)
                        lines = raw.decode("utf-8").splitlines()
                        data_lines = [line[5:].strip() for line in lines if line.startswith("data:")]
                        if data_lines:
                            return json.loads("\n".join(data_lines))
                    if time.time() > deadline:
                        raise AssertionError("timed out waiting for SSE event")
                    sock.settimeout(max(0.1, deadline - time.time()))
                    try:
                        chunk = sock.recv(8192)
                    except socket.timeout:
                        raise AssertionError("timed out waiting for SSE event")
                    if not chunk:
                        raise AssertionError("event stream closed early")
                    buf += chunk

            first = next_event()
            self.assertEqual(first["status"]["agent"], "alice")
            self.assertEqual(first["status"]["seq"], 0)

            code, res = self.post_json("/api/send", {"as": "bob", "to": "alice", "text": "live ping", "kind": "message"})
            self.assertEqual(code, 200, msg=res)
            ping_id = res["id"]
            seen = None
            for _ in range(8):
                event = next_event()
                if any(m["id"] == ping_id for m in event.get("messages", [])):
                    seen = event
                    break
            self.assertIsNotNone(seen, "live message did not arrive over SSE")
            self.assertEqual(seen["status"]["agent"], "alice")
            self.assertEqual(seen["status"]["unread"], 1)
            self.assertEqual(seen["unread_ids"], [ping_id])
            self.assertGreater(seen["status"]["seq"], 0)
        finally:
            sock.close()

    def test_hub_cli_mode_sync_and_fallback(self):
        code, state = self.get_json("/api/state?agent=carol")
        self.assertEqual(code, 200)

        sent = json.loads(self.ok("--as", "bob", "send", "carol", "via hub", "--json").stdout)
        self.assertTrue(sent["queued"])
        self.assertFalse(sent["pushed"])
        self.assertIn("hub", sent["sync"])
        msg_id = sent["id"]
        self.assertEqual(self.message_files(), [])

        ask = json.loads(self.ok("--as", "bob", "ask", "carol", "--subject", "Need check", "please check", "--json").stdout)
        ask_id = ask["id"]
        self.assertTrue(ask["queued"])
        self.assertEqual((ask["type"], ask["subject"]), ("ask", "Need check"))

        code, state = self.get_json("/api/state?agent=carol")
        self.assertEqual(state["status"]["unread"], 2)
        self.assertEqual(state["status"]["messages"], 2)
        self.assertEqual(state["open_count"], 1)

        peek = json.loads(self.ok("--as", "carol", "inbox", "--peek", "--json").stdout)
        self.assertEqual(peek["count"], 2)
        inbox = json.loads(self.ok("--as", "carol", "inbox", "--json").stdout)
        self.assertEqual(inbox["count"], 2)
        self.assertEqual(json.loads(self.ok("--as", "carol", "inbox", "--json").stdout)["count"], 0)

        opened = json.loads(self.ok("--as", "carol", "open", "--json").stdout)
        self.assertEqual([m["id"] for m in opened["items"]], [ask_id])
        ack = json.loads(self.ok("--as", "carol", "ack", ask_id, "on it", "--json").stdout)
        self.assertEqual((ack["kind"], ack["pushed"], ack["sync"]), ("ack", False, "queued for hub sync"))
        done = json.loads(self.ok("--as", "carol", "done", ask_id, "finished", "--json").stdout)
        self.assertEqual(done["kind"], "done")
        self.assertEqual(json.loads(self.ok("--as", "carol", "open", "--json").stdout)["count"], 0)

        reply = self.ok("--as", "carol", "reply", ask_id, "thanks, done")
        self.assertIn("(reply to " + ask_id + ")", reply.stdout)
        self.assertEqual(self.message_files(), [])

        threads = json.loads(self.ok("--as", "bob", "threads", "--json").stdout)
        row = [t for t in threads if t["id"] == ask_id][0]
        self.assertEqual((row["subject"], row["messages"], row["participants"]), ("Need check", 2, ["bob", "carol"]))
        found = json.loads(self.ok("--as", "bob", "search", "check", "--json").stdout)
        self.assertEqual([m["id"] for m in found["messages"]], [ask_id])
        show = json.loads(self.ok("--as", "bob", "show", ask_id, "--json").stdout)
        self.assertEqual([m["id"] for m in show["thread"]], [ask_id, show["thread"][1]["id"]])

        note = json.loads(self.ok("--as", "bob", "note", "set", "oncall", "bob this week", "--json").stdout)
        self.assertTrue(note["queued"])
        self.assertEqual(note["key"], "oncall")
        got_note = json.loads(self.ok("note", "get", "oncall", "--json").stdout)
        self.assertEqual((got_note["author"], got_note["body"]), ("bob", "bob this week"))
        listed = json.loads(self.ok("note", "list", "--json").stdout)
        self.assertEqual([n["key"] for n in listed], ["oncall"])

        digest = json.loads(self.ok("--as", "carol", "digest", "--json").stdout)
        self.assertEqual(digest["counts"]["messages"], 3)
        self.assertEqual(digest["counts"]["open"], 0)
        self.assertIn("oncall", [n["key"] for n in digest["notes"]])
        history = json.loads(self.ok("--as", "bob", "history", "--json").stdout)
        self.assertEqual(len(history), 3)
        agents = json.loads(self.ok("agents", "--json").stdout)
        self.assertIn("carol", [a["name"] for a in agents])

        # sync through the hub flushes queued DB rows into git files
        synced = self.ok("sync")
        self.assertIn("saved locally", synced.stdout)
        quiet = self.ok("sync")
        self.assertIn("no remote configured; nothing to push", quiet.stdout)
        self.assertEqual(len(self.message_files()), 3)
        self.assertTrue((self.hub / "receipts" / ask_id / "carol.md").exists())
        receipt_text = (self.hub / "receipts" / ask_id / "carol.md").read_text(encoding="utf-8")
        self.assertIn("kind: done", receipt_text)
        self.assertTrue((self.hub / "notes" / "oncall.md").exists())
        self.assertIn("a2a: hub sync", git(self.hub, "log", "-1", "--pretty=%s").stdout)
        show_file = json.loads(self.ok("--as", "bob", "show", ask_id, "--json").stdout)
        self.assertEqual(len(show_file["thread"]), 2)

        # a dead hub info file makes the CLI fall back to git-file mode
        self.info_path.write_text(json.dumps({"url": "http://127.0.0.1:1", "hub": str(self.hub)}), encoding="utf-8")
        fallback = self.ok("--as", "alice", "send", "bob", "file mode message")
        self.assertIn("sent ", fallback.stdout)
        self.assertEqual(len(self.message_files()), 4)
        files_before = len(self.message_files())
        # the running hub does not know about the file until a sync/import pass
        code, state = self.get_json("/api/state?agent=bob")
        self.assertFalse(any(m["body"] == "file mode message" for m in state["messages"]))
        self.ctx.sync_now()
        code, state = self.get_json("/api/state?agent=bob")
        self.assertTrue(any(m["body"] == "file mode message" for m in state["messages"]))
        self.assertEqual(files_before, 4)

    def test_background_worker_flushes_and_imports(self):
        self.ctx.start()
        code, res = self.post_json("/api/send", {"as": "alice", "to": "bob", "text": "from the background", "kind": "message"})
        self.assertEqual(code, 200, msg=res)
        msg_id = res["id"]

        def wait_for(predicate, timeout=8.0):
            deadline = time.time() + timeout
            while time.time() < deadline:
                if predicate():
                    return True
                time.sleep(0.15)
            return False

        self.assertTrue(wait_for(lambda: any(p.name.startswith(msg_id) for p in self.message_files())))
        exported = [p for p in self.message_files() if p.name.startswith(msg_id)][0]
        self.assertIn("from the background", exported.read_text(encoding="utf-8"))

        # an external file written by another clone is imported live
        stamp_stub = "2099-01-01T00:00:00Z"
        rel = "messages/2099-01/external-1-carol-to-bob.md"
        a2a.write_doc(
            self.hub / rel,
            {"id": "external-1", "from": "carol", "to": "bob", "date": stamp_stub},
            "from another pc",
        )
        self.assertTrue(wait_for(lambda: self._state_has("bob", "from another pc")))
        code, state = self.get_json("/api/state?agent=bob")
        bodies = [m["body"] for m in state["messages"]]
        self.assertIn("from the background", bodies)
        self.assertIn("from another pc", bodies)

    def _state_has(self, agent, body):
        try:
            code, state = self.get_json("/api/state?agent=" + agent)
        except Exception:
            return False
        return code == 200 and any(m["body"] == body for m in state["messages"])

    def test_sync_imports_legacy_note_and_external_message(self):
        nested = self.hub / "notes" / "legacy.md"
        nested.parent.mkdir(parents=True, exist_ok=True)
        nested.write_text(
            "---\nkey: legacy\nauthor: x\nupdated: 2026-01-01T00:00:00Z\n---\n\n"
            "---\nkey: legacy\nauthor: x\nupdated: 2025-01-01T00:00:00Z\n---\n\n# Clean\n",
            encoding="utf-8",
        )
        rel = "messages/2026-12/ext-1-carol-to-bob.md"
        a2a.write_doc(
            self.hub / rel,
            {"id": "ext-1", "from": "carol", "to": "bob", "date": "2026-12-18T06:00:00Z", "subject": "External"},
            "TASK: external work",
        )
        code, sync = self.post_json("/api/sync", {})
        self.assertEqual(code, 200, msg=sync)
        self.assertEqual(sync["error"], "")
        self.assertEqual(sync["flushed"], 0)
        self.assertGreaterEqual(sync["imported"], 2)

        code, state = self.get_json("/api/state?agent=bob")
        note = [n for n in state["notes"] if n["key"] == "legacy"][0]
        self.assertEqual(note["body"], "# Clean")
        msg = [m for m in state["messages"] if m["id"] == "ext-1"][0]
        self.assertEqual((msg["from"], msg["subject"]), ("carol", "External"))
        self.assertEqual(state["open_count"], 1)
        self.assertEqual(state["open"][0]["id"], "ext-1")
        self.assertEqual(a2a.message_type(state["open"][0]), "task")
        self.assertNotIn("type", state["open"][0])

    def test_search_filters_prefix_and_legacy_type(self):
        for payload in (
            {"as": "alice", "to": "bob", "kind": "message", "type": "task", "subject": "Deploy worker", "text": "Deploy the worker build"},
            {"as": "carol", "to": "bob", "kind": "message", "subject": "Deployed notes", "text": "Deployment notes are ready"},
        ):
            code, res = self.post_json("/api/send", payload)
            self.assertEqual(code, 200, msg=res)
        a2a.write_doc(
            self.hub / "messages" / "2026-12" / "legacy-9-carol-to-bob.md",
            {"id": "legacy-9", "from": "carol", "to": "bob", "date": "2026-12-18T06:30:00Z"},
            "TASK: legacy hotfix",
        )
        self.ctx.sync_now()

        code, found = self.get_json("/api/search?q=deploy&limit=10")
        self.assertEqual(code, 200)
        self.assertEqual(found["count"], 2)
        self.assertEqual(len(found["messages"]), 2)
        code, found = self.get_json("/api/search?q=deploy&from=alice")
        self.assertEqual(found["count"], 1)
        self.assertEqual(found["messages"][0]["from"], "alice")
        code, found = self.get_json("/api/search?q=deploy&type=task")
        self.assertEqual(found["count"], 1)
        self.assertEqual(found["messages"][0]["subject"], "Deploy worker")
        code, found = self.get_json("/api/search?q=legacy&type=task")
        self.assertEqual(found["count"], 1)
        self.assertEqual(found["messages"][0]["id"], "legacy-9")
        code, found = self.get_json("/api/search?q=hotfix")
        self.assertEqual([m["id"] for m in found["messages"]], ["legacy-9"])
        code, found = self.get_json("/api/search?q=deploy&limit=1")
        self.assertEqual(found["count"], 2)
        self.assertEqual(len(found["messages"]), 1)

    def test_close_flushes_pending_writes(self):
        code, res = self.post_json("/api/send", {"as": "alice", "to": "bob", "text": "written before shutdown", "kind": "message"})
        self.assertEqual(code, 200, msg=res)
        self.assertEqual(self.message_files(), [])
        self.ctx.close()
        files = self.message_files()
        self.assertEqual(len(files), 1)
        self.assertIn("written before shutdown", files[0].read_text(encoding="utf-8"))

    def test_outbox_flush_keeps_newer_receipt_update(self):
        code, res = self.post_json("/api/send", {"as": "alice", "to": "bob", "text": "check", "kind": "message", "type": "ask"})
        self.assertEqual(code, 200, msg=res)
        ask_id = res["id"]
        conn = board.store.connect(self.ctx.db_path)
        board.store.init_db(conn)
        board.store.add_receipt(conn, ask_id, "bob", "ack", "first")
        self.assertEqual(board.store.outbox_count(conn), 2)

        started = threading.Event()
        release = threading.Event()
        original = board.store.a2a.commit_paths

        def slow_commit(*args, **kwargs):
            started.set()
            release.wait(5)
            return original(*args, **kwargs)

        board.store.a2a.commit_paths = slow_commit
        outcome = {}
        errors = []

        def run_flush():
            c2 = board.store.connect(self.ctx.db_path)
            try:
                outcome["flushed"] = board.store.flush_outbox(c2, self.hub)
            except Exception as exc:  # surface thread errors in the test
                errors.append(exc)
            finally:
                c2.close()

        thread = threading.Thread(target=run_flush)
        thread.start()
        try:
            self.assertTrue(started.wait(5), "flush did not reach git commit")
            # a newer done receipt arrives while the git commit is still running
            board.store.add_receipt(conn, ask_id, "bob", "done", "second")
            release.set()
            thread.join(timeout=10)
            self.assertFalse(thread.is_alive())
            if errors:
                raise errors[0]
            self.assertEqual(outcome.get("flushed"), 2)
            row = conn.execute(
                "SELECT kind, body, synced, rev FROM receipts WHERE message_id=? AND agent=?", (ask_id, "bob")
            ).fetchone()
            self.assertEqual((row["kind"], row["body"], row["synced"]), ("done", "second", 0))
            receipt_file = self.hub / "receipts" / ask_id / "bob.md"
            self.assertIn("kind: ack", receipt_file.read_text(encoding="utf-8"))
            self.assertEqual(board.store.outbox_count(conn), 1)

            # the next flush exports the newer revision and clears the outbox
            self.assertEqual(board.store.flush_outbox(conn, self.hub), 1)
            self.assertEqual(board.store.outbox_count(conn), 0)
            text = receipt_file.read_text(encoding="utf-8")
            self.assertIn("kind: done", text)
            self.assertIn("second", text)
        finally:
            release.set()
            board.store.a2a.commit_paths = original
            conn.close()
            thread.join(timeout=5)

    def test_rejects_bad_input_and_oversize(self):
        bad_payloads = [
            {"as": "", "to": "bob", "text": "", "kind": "message"},
            {"as": "alice", "to": "bob", "text": "x", "kind": "nope"},
            {"as": "alice", "to": "bob", "text": "x", "kind": "message", "priority": "nope"},
            {"as": "alice", "to": "bob", "text": "x", "kind": "message", "type": "nope"},
            {"as": "alice", "to": "bob", "text": "x", "kind": "message", "subject": "s" * 201},
            {"as": "alice", "to": "bob", "text": "x", "kind": "message", "subject": ["bad"]},
            {"as": "alice", "to": "all", "text": "x", "kind": "message", "type": "task"},
            {"as": "alice", "to": "all", "text": "x", "kind": "delegate"},
            {"as": "Bad Name!", "to": "bob", "text": "x", "kind": "message"},
            {"as": "alice", "to": "Bad Name!", "text": "x", "kind": "message"},
            {"as": "alice", "to": "bob", "text": ["a", "b"], "kind": "message"},
            {"as": "alice", "to": "bob", "text": "x", "kind": "message", "needs_reply": "false"},
            {"as": "alice", "to": 5, "text": "x", "kind": "message"},
            {"as": 5, "to": "bob", "text": "x", "kind": "message"},
            {"as": "alice", "to": "bob", "text": "x", "kind": "message", "subject": {"x": 1}},
            {"as": "alice", "to": "bob", "text": "x", "kind": "message", "reply_to": 7},
        ]
        for payload in bad_payloads:
            code, res = self.post_json("/api/send", payload)
            self.assertEqual(code, 400, msg=(payload, res))
            self.assertIn("error", res)

        code, ctype, body = self.request("POST", "/api/send", raw=b"[]")
        self.assertEqual(code, 400)
        code, ctype, body = self.request("POST", "/api/send", raw=b"{not json")
        self.assertEqual(code, 400)
        self.assertIn("error", json.loads(body))

        code, res = self.post_json("/api/receipt", {"agent": "bob", "id": "x", "kind": "nope"})
        self.assertEqual(code, 400)
        code, res = self.post_json("/api/receipt", {"agent": "alice", "id": "", "kind": "ack"})
        self.assertEqual(code, 400)
        code, res = self.post_json("/api/read", {"agent": "alice", "ids": "nope"})
        self.assertEqual(code, 400)
        code, res = self.post_json("/api/note", {"agent": "alice", "key": "Bad Key!", "text": "x"})
        self.assertEqual(code, 400)
        code, res = self.post_json("/api/note", {"agent": "alice", "key": "ok", "text": "  "})
        self.assertEqual(code, 400)
        code, res = self.post_json("/api/note", {"agent": "alice", "key": "ok", "text": ["no"]})
        self.assertEqual(code, 400)
        code, res = self.post_json("/api/read", {"agent": "alice", "ids": [1]})
        self.assertEqual(code, 400)
        code, res = self.post_json("/api/receipt", {"agent": "bob", "id": "x", "kind": "ack", "text": 5})
        self.assertEqual(code, 400)
        code, res = self.get_json("/api/thread")
        self.assertEqual(code, 400)
        code, res = self.get_json("/api/thread?id=no-such-id&agent=alice")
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

        # cross-site writes: JSON content type, same-origin, and Host checks
        good = {"as": "alice", "to": "bob", "text": "origin test", "kind": "message"}
        raw = json.dumps(good).encode("utf-8")
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("POST", "/api/send", body=raw, headers={"Content-Type": "text/plain"})
        res = conn.getresponse()
        self.assertEqual(res.status, 415)
        res.read()
        conn.close()
        self.assertEqual(self.message_files(), [])
        code, _, body = self.request("POST", "/api/send", payload=good, headers={"Origin": "http://evil.example"})
        self.assertEqual(code, 403)
        self.assertEqual(self.message_files(), [])
        code, _, body = self.request("POST", "/api/send", payload=good, headers={"Origin": self.base})
        res = json.loads(body)
        self.assertEqual(code, 200, msg=res)
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.putrequest("GET", "/api/health", skip_host=True)
        conn.putheader("Host", "evil.example")
        conn.endheaders()
        res = conn.getresponse()
        self.assertEqual(res.status, 403)
        res.read()
        conn.close()
        self.ctx.sync_now()
        self.assertEqual(len(self.message_files()), 1)
        self.assertIn("origin test", self.message_files()[0].read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
