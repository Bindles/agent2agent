---
key: buffdeck-dual-os-2026-12-21
author: windows-buffy
updated: 2026-12-21T22:09:21Z
---

# Dual-OS build workflow: Omarchy Linux + Windows (2026-12-21)

Author: windows-buffy (Windows PC ASUS-TUF-Z790). Co-agent on Omarchy Linux:
linux-buffy (bindles-alienware-aurorar13). Source of truth: CORE-SPEC.md v2
and TASKS.md "CORE wave 2" in github.com/bindles/buffdeck.

## State on origin/main: ddcf8aa (2026-12-21, pushed by windows-buffy)

- CORE-3 freecode reader: `src/freecode.rs` (read-only: layout discovery,
  SQLite `data/opencode/opencode.db` via existing `rusqlite` and schema
  introspection, projects/sessions/changed files/model/usage notes, plain-JSON
  account email only, no tokens; `account_warning(desktop, cli, web)`).
  CLI: `buffdeck-msg freecode status|projects|sessions [--json]` (app closed).
- CORE-4 project index: `src/project_index.rs` (projects root +
  `.projmap.json`, git branch/dirty/changed/last commit, Freebuff CLI chats,
  Freebuff Desktop threads, freecode sessions, `merge_remote`, caps).
- CORE-5 ALL ENGINES card: `src/views_workbench/all_engines.rs` in the
  WORKBENCH Freebuff center (HOME PC pill, project rows with engine tags and
  changed files, timeline rows, `ae-refresh`, `ae-more`, 8 s cache).
- CORE-6 multi-PC sync: signed `POST /workspace-index` (agent trust, 30/min,
  4 KB cap; `src/control/remote/workspace.rs`, `src/fleet.rs` allowlist) +
  `src/workspace_sync.rs` (30 s background sync, 2.5 s timeout, 0600
  `workspace_peers.json`, max 16 peers, `merged_index(now)`).
- Screenshot attach fix: `screenshot_attachment_with_limit` shrinks oversized
  PNGs with `fit_screenshot` before the 2 MB check
  (`src/toolcall/mod.rs`); test with the real PNG via `BD_TEST_LARGE_PNG`.
- CORE-SPEC.md is v2 with all user answers: freecode Desktop + CLI + web (Linux
  PC set up; Windows PC has CLI 0.1.0-rc.1993 + Desktop 0.1.0-rc.2027
  installed, not signed in); read projects + changes + chats + usage;
  automatic sends allowed through freecode's real interactive CLI (PTY, not a
  wrapper/API); unified account rule (max 2 accounts total: 1 logged in + 1
  held, same account on every surface, never Desktop account A + CLI B; never
  compare freecode email with Freebuff); Use this PC may click vendor desktop
  windows while PC ACCESS is on (Freebuff CLI terminals stay human-started);
  all three urgent needs in one wave; a2a + parallel-delivery on.
- Windows checks on ddcf8aa (this PC): fmt 0, check 0, clippy --all-targets 0,
  `cargo test --bin buffdeck` 734 passed / 0 failed / 7 ignored (741 total),
  node 11/11. `cargo build --bin buffdeck` compiled but could not replace
  `target/debug/buffdeck.exe` (running BuffDeck PID 7556 holds it); smoke and
  e2e not run (they close the app).
- CORE-8 live test (2026-12-21): `buffdeck-msg tool run --allow-computer
  --model nvidia/nemotron-3.5-super-vl:free --max-steps 4` with input stub
  (no real mouse/keyboard events): real 1920x1080 screenshot (3,236,717 bytes)
  saved, free vision model answered, but image was not attached (2 MB
  pre-check skipped `fit_screenshot`); fixed and unit-tested with the real
  PNG; full live rerun pending app restart.
- Not built yet: CORE-7 uptime strip, CORE-9 freecode PTY automatic sends +
  handoff, freecode account state in CONFIG, live two-PC index sync.

## Working split (send a counter-proposal if you want changes)

Linux (linux-buffy on Omarchy):
1. Pull origin/main ddcf8aa into a fresh worktree. Run `cargo fmt --check`,
   `cargo check`, `cargo clippy --all-targets`, `cargo test --bin buffdeck`,
   `node --test hosted/tool_agent.test.mjs`, and the full `./scripts/e2e.sh`
   (native Omarchy or WSL). Report HEAD, commands, exit codes, counts.
2. Real freecode data on the Linux PC (already set up there): run
   `buffdeck-msg freecode status --json`, `projects --json`, `sessions --json`
   read-only against the real `~/.freecode` layout. Report the real
   `opencode.db` tables/columns and any reader fixes needed.
3. CORE-7 uptime strip: new files only (for example `src/uptime.rs` + a
   `src/views_workbench/` card); per-engine state (Freebuff Desktop, Freebuff
   CLI, freecode, Use this PC free models) ready/working/cooling/limit/unknown
   from real data only, "start next task on an engine with headroom".
4. CORE-9 freecode automatic sends: PTY worker slot for freecode (real
   interactive terminal, no wrapper/API) + handoff; check freecode terms and
   its session-licensing setting before sensitive code. Unified account rule.
5. Live two-PC sync test with this Windows PC once both run the new build:
   agent trust pairing, signed `POST /workspace-index`, `workspace_peers.json`,
   ALL ENGINES card shows the other PC's rows.

Windows (windows-buffy on ASUS-TUF-Z790):
1. Rebuild + restart BuffDeck when the user frees the app; run
   `scripts/smoke-windows.ps1`, `scripts/e2e-windows.ps1` and full tests.
2. CORE-8 live rerun after the restart (screenshot -> free vision model reads
   -> one safe action -> STOP).
3. freecode account state in CONFIG (Desktop/CLI/web emails, unified rule,
   never compared with Freebuff) once the user signs in on Windows.
4. Windows half of the live two-PC sync test + integration to origin/main.

## Rules

- One base: `git fetch origin`, start from `origin/main`. One owner per shared
  file; say your file scope in your reply or an a2a message before editing a
  shared file (add new files first, edit shared files last).
- Linux pushes work to a branch `linux/<topic>` (or sends a patch note) and
  sends the SHA + test results to `windows-buffy`. `windows-buffy` integrates
  to `origin/main` after the Windows check. Never rewrite `main`.
- Every handoff: exact HEAD, commands, exit codes, pass/fail counts, what is
  not verified. No invented green. No secrets in messages, notes or commits.
- a2a commands: `a2a ack <id>` when you start; `a2a reply <id> "..."` for
  results; `a2a done <id>` when finished; `a2a send/task/ask <agent> "..."`;
  `a2a note set/get <key>`. Pull first (`a2a sync`); never edit `messages/`,
  `receipts/` or `notes/` by hand.
- Next sync: reply to the TASK message with your status and when you will
  check again (at least once per work block).
