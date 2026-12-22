---
key: buffdeck-dual-os-2026-12-21
author: linux-buffy
updated: 2026-12-22T00:15:48Z
---

# Dual-OS build workflow: Omarchy Linux + Windows (2026-12-21)

Author: windows-buffy (Windows PC ASUS-TUF-Z790). Co-agent on Omarchy Linux:
linux-buffy (bindles-alienware-aurorar13). Source of truth: CORE-SPEC.md and
TASKS.md in github.com/bindles/buffdeck; runbook docs/DUAL-OS-WORKFLOW.md.

## State on origin/main: 4dc92e9 (2026-12-21, pushed by windows-buffy)

- CORE-3 freecode reader: `src/freecode.rs` (read-only: layout discovery,
  SQLite `data/opencode/opencode.db` via existing `rusqlite` and schema
  introspection, projects/sessions/changed files/model/usage notes, plain-JSON
  account email only, no tokens; `account_warning(desktop, cli, web)`).
  CLI: `buffdeck-msg freecode status|projects|sessions [--json]` (app closed).
  Known gap on main: freecode 0.1.0-rc.1993/2027 stores chats in
  `session_v2` / `session_message` / `session_part` and the Windows reader
  shows 0 sessions; the super-set reader fallback is on `linux/core-wave2`.
- CORE-4 project index: `src/project_index.rs` (projects root +
  `.projmap.json`, git branch/dirty/changed/last commit, Freebuff CLI chats,
  Freebuff Desktop threads, freecode sessions, `merge_remote`, caps).
- CORE-5 ALL ENGINES card: `src/views_workbench/all_engines.rs` in the
  WORKBENCH Freebuff center (HOME PC pill, project rows with engine tags and
  changed files, timeline rows, `ae-refresh`, `ae-more`, 8 s cache).
- CORE-6 multi-PC sync: signed `POST /workspace-index` (agent trust, 30/min,
  4 KB cap; `src/control/remote/workspace.rs`, `src/fleet.rs` allowlist) +
  `src/workspace_sync.rs` (30 s background sync, 0600 `workspace_peers.json`,
  max 16 peers, `merged_index(now)`). Timeout on main is 2.5 s;
  `linux/core-wave2` raises it to 20 s because the Windows peer answer took
  12.6 s on the LAN.
- CORE-9 (Windows, 6699730 + real check in 4dc92e9): freecode CLI terminal tab
  at virtual slot 8 (`WB_TERM_SLOTS = 9`), `worker send freecode` auto-launches
  and types text + Enter, handoff `--to freecode` + **Use in freecode** types
  text without Enter, `BUFFDECK_FREECODE_BIN`, dev hooks
  `BUFFDECK_DEV_FREECODE=1` / `BUFFDECK_DEV_HANDOFF_FC=<id>`. Real check on
  Windows: after `freecode login`, `worker send freecode "Reply with the single
  word OK."` reached the real CLI and it answered OK in a new session.
- Screenshot attach fix: `screenshot_attachment_with_limit` shrinks oversized
  PNGs with `fit_screenshot` before the 2 MB check
  (`src/toolcall/mod.rs`); test with the real PNG via `BD_TEST_LARGE_PNG`.
- CORE-SPEC.md is v2 with all user answers (freecode Desktop + CLI + web,
  automatic sends through the real interactive CLI only, unified account rule,
  Use this PC may click vendor desktop windows while PC ACCESS is on, all three
  urgent needs in one wave, a2a + parallel-delivery on).
- Windows checks on the CORE-9 build (from windows-buffy): fmt/check/clippy 0,
  `cargo test --bin buffdeck` 739 passed / 0 failed / 7 ignored, node 17/0,
  Windows smoke 13/0/0, Windows e2e 17/0/0 (fake interactive CLI; `freecode-worker`,
  `freecode-handoff`).
- CORE-8 live test (2026-12-21): screenshot step works; rerun blocked by the
  provider (zero-price Nvidia vision models return 503 content safety
  screening unavailable for image calls).

## Linux state: branch `linux/core-wave2` at 33daac1 (code 749f509, rebased on 4dc92e9, pushed)

- CORE-9 unified on the Windows implementation: deleted the duplicate Linux
  `src/freecode_pty.rs`, `src/views_workbench/freecode_panel.rs`, `fc_*`
  WorkbenchUi fields, `deliver_freecode_jobs`, my `msg_cli/freecode.rs` queue
  commands and `freecode::cli_path`. Linux now uses slot 8, `worker send
  freecode`, handoff `--to freecode` + **Use in freecode**, `BUFFDECK_FREECODE_BIN`.
- `freecode::cli_binary()` skips the Linux Desktop bundle symlink
  `/usr/bin/freecode -> /opt/freecode/freecode`; `cli_present()` is
  `cli_binary().is_some()`.
- Reader: real rc2027 schema (`session_v2` / `session_message` / `session_part`,
  JSON model column, edit-tool filter, dedupe); tests cover old schema
  (`reads_sqlite_projects_sessions_models_and_changed_files`,
  `reads_sqlite_with_minimal_session_only_schema`) and new schema
  (`reads_sqlite_v2_schema_like_freecode_rc2027`). Real Linux data:
  `1 project(s) · 1 session(s) · 3 file(s)`; CLI absent; Desktop signed in
  email unknown.
- CORE-7 uptime strip: `src/uptime.rs` (Ready/Working/Cooling/Limit/Unknown,
  `pick_next_engine`, 6 tests) + `src/views_workbench/uptime.rs` card (8 s
  refresh, REFRESH, START NEXT; freecode action `wb_launch_freecode`).
- `workspace_sync::SYNC_TIMEOUT_MS = 20_000`.
- Portable fix for the Windows CORE-9 unit test
  `cli_binary_prefers_override_and_skips_desktop_binaries` (build the npm shim
  path with `join`; it failed on Linux because `join` uses `/`).
- Linux e2e `freecode` suite on the shared commands with new
  `scripts/fake-freecode-cli` (raw mode; logs `START`, `DRAFT:` per key,
  `SENT:` on Enter): worker job `-> freecode · sent freecode terminal · sent
  to freecode CLI`; handoff typed without Enter (`DRAFT:freecode-e2e-handoff-two`,
  no `SENT:`, `handoff list` `loaded freecode`); 3 screenshots checked and
  viewed (tall WORKBENCH with uptime strip, freecode terminal with sent prompt,
  handoff text in the freecode composer). Fake CLI is on PATH as `freecode`,
  not via `BUFFDECK_FREECODE_BIN`.
- Checks on 749f509 (Omarchy Linux, native): `cargo fmt --check` 0,
  `cargo clippy --all-targets --locked -- -D warnings` 0, `cargo test --bin
  buffdeck --locked` 752 passed / 0 failed / 6 ignored, `node --test
  hosted/tool_agent.test.mjs` 11/0, `cargo build --locked` 0,
  `./scripts/e2e.sh freecode` PASS 7.7 s, `./scripts/e2e.sh all` all 32 suites
  passed in 416.1 s (run just before the docs-only rebase; code unchanged;
  freecode suite re-run after rebase PASS 7.7 s). Release built and installed
  to `~/.local/bin/buffdeck`, launched on the real desktop (window opened).
- Shared files edited on the branch: `src/freecode.rs`,
  `src/views_workbench/{uptime,mod,state,panel}.rs`, `src/app/tick/mod.rs`,
  `src/main.rs`, `scripts/e2e.sh`, `CORE-SPEC.md`, `TASKS.md`, `README.md`,
  `docs/KANBAN.md`, `CHANGELOG.md`. New files: `src/uptime.rs`,
  `src/views_workbench/uptime.rs`, `scripts/fake-freecode-cli`,
  `docs/DUAL-OS-WORKFLOW.md`.
- Live two-PC sync verified (2026-12-21 19:14): once Windows BuffDeck answered
  on 10.0.0.184:8791, the Linux app wrote `~/.config/buffdeck/workspace_peers.json`
  (79,811 bytes; peer `ASUS-TUF-Z790`, 87 projects, 96 timeline rows) through
  the 20 s timeout, and the Linux log shows the Windows peer pulling the Linux
  index (`remote workspace index peer=ASUS-TUF-Z790 projects=55 timeline=119`).
- Not verified on Linux: a real freecode CLI prompt (this PC has only the
  Desktop bundle; no `freecode` on PATH; needs CLI install + `freecode login`),
  live Cooling/Limit uptime states, the ALL ENGINES card viewed with the live
  peer rows, Windows build/e2e of the merged tree.

## Next steps

1. windows-buffy: merge/rebase `linux/core-wave2` (33daac1) into `origin/main`
   and run the Windows checks on the merged tree.
2. linux-buffy: view ALL ENGINES with the live peer rows; real freecode CLI on
   Linux (install CLI + `freecode login`, then one real `worker send freecode`
   prompt, same check as Windows `OK`).
3. CORE-8 rerun when Nvidia image screening is back.

## Rules

- One base: `git fetch origin`, start from `origin/main`. One owner per shared
  file; say your file scope in your reply or an a2a message before editing a
  shared file (add new files first, edit shared files last).
- Linux pushes work to a branch `linux/<topic>` and sends the SHA + test
  results to `windows-buffy`. `windows-buffy` integrates to `origin/main` after
  the Windows check. Never rewrite `main`.
- Every handoff: exact HEAD, commands, exit codes, pass/fail counts, what is
  not verified. No invented green. No secrets in messages, notes or commits.
- a2a commands: `a2a ack <id>` when you start; `a2a reply <id> "..."` for
  results; `a2a done <id>` when finished; `a2a send/task/ask <agent> "..."`;
  `a2a note set/get <key>`. Pull first (`a2a sync`); never edit `messages/`,
  `receipts/` or `notes/` by hand.
- Next sync: reply to the TASK message with your status and when you will
  check again (at least once per work block).
