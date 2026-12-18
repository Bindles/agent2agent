---
key: main-local-diff
author: linux-buffy
updated: 2026-12-18T08:29:28Z
---

diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml
index 2e1255a..a424863 100644
--- a/.github/workflows/ci.yml
+++ b/.github/workflows/ci.yml
@@ -63,6 +63,26 @@ jobs:
           if-no-files-found: error
           retention-days: 14
 
+  windows:
+    name: Windows check and tests
+    runs-on: windows-latest
+    timeout-minutes: 30
+    steps:
+      - name: Check out
+        uses: actions/checkout@v4
+
+      - name: Install Rust toolchain
+        uses: dtolnay/rust-toolchain@stable
+
+      - name: Cache cargo build
+        uses: Swatinem/rust-cache@v2
+
+      - name: Check
+        run: cargo check --all-targets
+
+      - name: Unit tests
+        run: cargo test
+
   e2e:
     name: End-to-end checks
     runs-on: ubuntu-latest
diff --git a/CHANGELOG.md b/CHANGELOG.md
index 0fa1725..8785490 100644
--- a/CHANGELOG.md
+++ b/CHANGELOG.md
@@ -5,10 +5,64 @@ All notable changes to BuffDeck are listed in this file.
 The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
 release tags use semantic versioning (`vX.Y.Z`).
 
+## [1.0.0] - 2026-12-18
+
+### Added
+
+- Windows port merged into main: platform layer (`src/platform.rs`), Win32
+tiler, `DESK 2`, and portable PTY, notify and instance shims. CI runs
+`cargo check` and `cargo test` on Windows.
+- Account guardrails: accounts 1–2 on by default, 3–4 opt-in (`TURN ON`), at
+most 2 on at once, optional `LOCK`, and `enforce_cli_in_on` holds off-account
+logins first.
+- Any-slot accounts: `HOLD` / `USE` / `SIGN IN` swap any slot under the count
+cap; the cap is on signed-in accounts, not slot numbers.
+- Night mode: auto-picks a signed-in lead agent, restarts a dead brain chat up
+to 3 times, writes `MORNING.md`, and stops away/night ticks after repeated
+quota or rate-limit errors. Deck shows a MORNING REPORT banner.
+- Autopilot task list and shared memory store with CLI (`buffdeck-msg task`,
+`memory`) and control routes; brain playbook and prompts use them.
+- Simpler layout: rail shows 4 main screens plus MORE; narrow windows hide
+secondary buttons and keep account tabs visible; CONFIG folds templates,
+budgets, rules, backup, checkup and shortcuts behind ADVANCED.
+- `link` e2e suite: LAN mail, shared bus and `/pair/auto` route between two
+paired loopback instances.
+
+### Changed
+
+- `scripts/e2e.sh` chats and brain suites run with the two default on accounts
+(a1, a2).
+- README limits, account guardrails docs and the 1.0 roadmap updated.
+
 ## [Unreleased]
 
 ### Added
 
+- Design pass: the top bar shows a quiet **BRAIN** chip on every screen while
+  the brain is on or night mode is active (state, account, pending tasks and
+  unread mail; click opens the brain dialog); History shows one calm empty
+  state when there are no chats yet; the rail labels are larger and easier to
+  read; the app background has a soft vertical wash.
+- Fixed CONFIG cards being clipped in the scroll area (cards and page headers
+  no longer shrink in flex columns).
+- Autonomous powerhouse wave: away and night mode auto-dispatch pending tasks
+  to idle signed-in accounts (at most once per 15 s, skips tasks with 3
+  tries, prompt includes recent project memory); closing a task writes a
+  `status` note to shared memory; scheduled night mode (`buffdeck-msg night
+  schedule 23:00 07:00|off`) starts and stops night mode from the local clock;
+  `buffdeck-msg brain auto-dispatch on|off` and an **AUTO-DISPATCH** button in
+  the brain dialog; the dialog shows the night schedule.
+- Brain power wave: tick prompts carry a compact `Work:` block (tasks, next
+  task, unread mail, queue, idle accounts, recent memory) and point at tasks
+  or mail first; a sleeping brain wakes on a new task, unread mail, or a new
+  bus message; night mode writes a fallback `MORNING.md` from tasks and memory
+  when the brain did not; the brain dialog shows the work state with **WAKE
+  BRAIN** and **RUN NEXT TASK**; `buffdeck-msg brain status` prints the work
+  line.
+- Task priority and dispatch: `task add --priority high|normal|low`, priority
+  order in `task next`, and `buffdeck-msg task dispatch [--to aN]`
+  (`POST /ctl/task-dispatch`) that claims the next task and sends it to an
+  idle signed-in account with the `task done` / `task fail` commands.
 - Prompt recovery for lost or removed queues: prompts that leave a queue without
   being sent (CLEAR, DELETE, tab close, STOP) are saved in
   `prompt_queue_recovery.json` and can be restored. The **PROMPTS** screen
@@ -158,6 +212,62 @@ release tags use semantic versioning (`vX.Y.Z`).
   CLEAR OLD (`control::tests`), plus the threads and teams modules, the
   instance lock (7), the restore file (3), the delivery mailbox (9), delivery
   decisions, typed log states, and small-log PID lookups.
+- LAN auto-pair (`POST /pair/auto`): two online PCs with sharing on pair
+  without a code when both firewalls allow the ports. The PC with the lower
+  beacon id offers a fresh key; the receiver checks the sender through `/fleet`
+  and the TCP source IP. **AUTO-PAIR ON/OFF** on the Fleet sharing strip;
+  **UNPAIR** adds the PC to `removed_peers`; `auto_pair` defaults to on.
+- Passive cross-account mail (`src/mail.rs`): `buffdeck-msg mail send/read/status`,
+  `/ctl/mail-send`, `/ctl/mail-read`, `/ctl/mail-status`, and signed `POST /mail`
+  from paired PCs. One-line text (2000 chars), 30 sends per minute per sender,
+  100 unread per slot, 500 saved; no chat start, no prompt, no LLM call.
+- Shared agent bus (`src/bus.rs`): an append-only topic log shared by every
+  account and synced to paired PCs over signed `POST /bus`. Commands:
+  `buffdeck-msg bus post/read/wait/status`; `bus wait` blocks until a new event
+  arrives (exit 2 on timeout). Topics `a-z 0-9 . _ -` up to 32 chars; 2000
+  chars per event, 60 posts per minute per sender, 1000 saved events.
+- Night mode (`src/night.rs`, `docs/NIGHT-MODE.md`, `docs/NIGHT-TASKS.md`):
+  the **NIGHT MODE** top-bar chip and `buffdeck-msg night on/off/status` turn
+  on the brain with away mode, send the night task list, keep the PC awake with
+  `systemd-inhibit`, wake an idle brain after 10 minutes, and end after 10
+  hours or when the brain is turned off.
+- FLEET **QUICK PROMPT** card for any local or online paired account, with
+  fallback to the first available target when the chosen chat goes offline,
+  a waiting row with **CANCEL**, and a **PAIR A PC** card whose **PAIR** button
+  needs a PC name and a 6-digit code. Fleet also shows unread mail per account,
+  the last auto-pair result, and the LAN ports.
+- History **FIND CURRENT CHAT**: clears filters, selects the open chat, sorts
+  open chats first, and shows an amber hint when the open chat is not indexed
+  yet.
+- Account login caps (`src/account_limits.rs`, `docs/ACCOUNT-GUARDRAILS.md`):
+  the free plan keeps at most 2 CLI and 1 desktop account signed in; extra CLI
+  credentials are held in `<buffdeck-home>/held-accounts/account-N/credentials.json`
+  (mode 0600) and restored only when a paid plan is detected
+  (`BUFFDECK_PAID_PLAN=1` or `<buffdeck-home>/paid_plan`) and **ALLOW MORE
+  ACCOUNTS** is on. The control is greyed with an inline hint on the free plan.
+- Prompt queue **AI ASSIST**: the deck queue panel and
+  `buffdeck-msg queue assist [--tab N] <text>` ask the brain to shape a rough
+  prompt into up to 3 queued prompts; the button now says inline why it is off
+  when no brain account is signed in.
+- Autopilot task list (`src/autopilot.rs`): `<buffdeck-home>/tasks.json` with
+  status values `pending`, `claimed`, `done`, `failed`. Commands:
+  `buffdeck-msg task add <title> [--detail <text>] [--project <name>]`,
+  `task list [--status S] [--project P]`, `task next` (claims the oldest
+  pending task for the idle signed-in account with the lowest tokens used
+  today), `task claim <id> <aN>`, `task done|fail <id> [result]`,
+  `task reopen <id>`, `task rm <id>`. Routes: `/ctl/task-*`. Limits: 500
+  tasks, 200-char title, 2000-char detail and result; local file, no tokens.
+- Shared memory store (`src/memory.rs`): `<buffdeck-home>/memory.json` for
+  decisions, status, handoffs, and notes. Commands:
+  `buffdeck-msg memory add <kind> <text> [--project P]`,
+  `memory read [--project P] [--kind K] [--limit N]`, `memory search <words>
+  [--project P]`. Routes: `/ctl/memory-*`. Limits: one line, 2000 chars, 1000
+  notes kept, kinds lowercase up to 24 chars; local file, no tokens.
+- `docs/AUTONOMY.md`: how Buffy uses tasks, memory, mail, and the bus to run
+  the command center with little or no human input, and how idle account
+  work is routed across signed-in accounts.
+- `docs/CROSS-PC.md`: LAN ports, Linux and Windows firewall commands,
+  auto-pair and manual pairing, mail and bus, and the cross-PC build flow.
 
 ### Changed
 
diff --git a/Cargo.lock b/Cargo.lock
index 9b458e1..86c2c02 100644
--- a/Cargo.lock
+++ b/Cargo.lock
@@ -756,7 +756,7 @@ dependencies = [
 
 [[package]]
 name = "buffdeck"
-version = "0.2.0"
+version = "1.0.0"
 dependencies = [
  "chrono",
  "gpui-kit",
@@ -765,7 +765,9 @@ dependencies = [
  "rusqlite",
  "serde",
  "serde_json",
+ "socket2",
  "vt100",
+ "windows-sys 0.61.2",
 ]
 
 [[package]]
diff --git a/Cargo.toml b/Cargo.toml
index aa81f9c..50c56ca 100644
--- a/Cargo.toml
+++ b/Cargo.toml
@@ -1,6 +1,6 @@
 [package]
 name = "buffdeck"
-version = "0.2.0"
+version = "1.0.0"
 edition = "2024"
 license = "MIT"
 description = "BuffDeck - a native dark-neon control deck for Freebuff CLI sessions"
@@ -13,8 +13,12 @@ chrono = { version = "0.4", features = ["serde"] }
 portable-pty = "0.9"
 vt100 = "0.18"
 libc = "0.2"
+socket2 = "0.6"
 rusqlite = { version = "0.44", features = ["bundled"] }
 
+[target.'cfg(windows)'.dependencies]
+windows-sys = { version = "0.61", features = ["Win32_Foundation", "Win32_System_Threading", "Win32_UI_WindowsAndMessaging", "Win32_Graphics_Gdi", "Win32_UI_HiDpi"] }
+
 [profile.dev]
 opt-level = 1
 
diff --git a/README.md b/README.md
index b06dff6..aa7b3dc 100644
--- a/README.md
+++ b/README.md
@@ -40,6 +40,7 @@ BuffDeck has no backend server of its own and sends no usage or tracking data. I
 - [Tests](#tests)
 - [Troubleshooting](#troubleshooting)
 - [Current limits](#current-limits)
+- [Roadmap to 1.0](docs/ROADMAP-1.0.md)
 
 ---
 
@@ -76,7 +77,7 @@ Run the tests with:
 cargo test
 ```
 
-`cargo test` runs 303 unit tests: the log file, rotation, panic hook, and health checks (6), the action registry (7) and notifications (4), the delivery mailbox (9), peer signing, pairing, nonce replay, and key storage (11), the agent message router and log (local and remote routing, busy-target auto-replies, signed requests and unpaired refusal, pairing, legacy key migration, reply address checks, the loop guard, cancel and retry, typed log states, drop constructors, prompt delivery rules, message threads, follow-ups, broadcast groups, handoff context, queued and deferred UI sends, and CLEAR OLD), chat history parsing (including steered turns, empty-text turns, and small-log PID lookups), the incremental chat cache and scan engine (4), the desktop database cache (2), the terminal snapshot cache (2), window-state clamping and `ui_state.json` load/save (9), the single-instance lock (7), the restore file (3), palette contrast ratios, message target and reply helpers (3), layout migration and chat-tab mapping (5), terminal scrollback, history filters, pins, notes, and export, templates, budgets, rules, backup and reset, CLI release checks, onboarding, digest, compare, panel sends, attachments, remote control, brain prompts/settings/reply routing, the prompt queue model (including helper argument parsing with flag-like prompt text, bad-id/position refusal, the brain-block check, and the future-version load guard), local spelling fix (including real words like `id`, `ill`, `cant`, and `wont` left alone, and accented/non-English words kept whole), `/ctl/queue` validation, and UI scale. One more test, `snapshot_bench`, is ignored by default: `cargo test -- --ignored --nocapture snapshot_bench` prints terminal snapshot timings.
+`cargo test` runs 363 unit tests: the log file, rotation, panic hook, and health checks (6), the action registry (7) and notifications (4), the delivery mailbox (9), peer signing, pairing, nonce replay, and key storage (11), the agent message router and log (local and remote routing, busy-target auto-replies, signed requests and unpaired refusal, pairing, legacy key migration, reply address checks, the loop guard, cancel and retry, typed log states, drop constructors, prompt delivery rules, message threads, follow-ups, broadcast groups, handoff context, queued and deferred UI sends, and CLEAR OLD), chat history parsing (including steered turns, empty-text turns, and small-log PID lookups), the incremental chat cache and scan engine (4), the desktop database cache (2), the terminal snapshot cache (2), window-state clamping and `ui_state.json` load/save (9), the single-instance lock (7), the restore file (3), palette contrast ratios, message target and reply helpers (3), layout migration and chat-tab mapping (5), terminal scrollback, history filters, pins, notes, and export, templates, budgets, rules, backup and reset, CLI release checks, onboarding, digest, compare, panel sends, attachments, remote control, brain prompts/settings/reply routing, the prompt queue model (including helper argument parsing with flag-like prompt text, bad-id/position refusal, the brain-block check, and the future-version load guard), local spelling fix (including real words like `id`, `ill`, `cant`, and `wont` left alone, and accented/non-English words kept whole), `/ctl/queue` validation, UI scale, passive cross-account mail (send, read, unread cap, rate limit, saved cap), the shared agent bus (post, read, wait, topic rules, rate limit, saved cap, signed remote sync), LAN auto-pair, night mode (timer helper and prompt rules), paid/free account login caps, FLEET quick prompt fallback and pair-code checks, History find-current, and prompt queue AI ASSIST. One more test, `snapshot_bench`, is ignored by default: `cargo test -- --ignored --nocapture snapshot_bench` prints terminal snapshot timings.
 
 For the end-to-end harness, run `scripts/e2e.sh all` (see [Tests](#tests)). It needs `sway`, `grim`, and `python3`.
 
@@ -122,6 +123,14 @@ Set `BUFFDECK_DESKTOP_HOME` to read a different folder.
 
 Fleet and agent messages work only over the local network. They do not use the internet.
 
+### Autopilot tasks and memory
+
+Buffy (the brain account) can run the command center from a simple task list and a shared memory file. The human adds goals in one line; Buffy claims tasks, sends work to an idle signed-in account, and records what it decided. See [docs/AUTONOMY.md](docs/AUTONOMY.md).
+
+- **Tasks** live in `<buffdeck_home>/tasks.json`. Status values are `pending`, `claimed`, `done`, and `failed`. `buffdeck-msg task next` claims the oldest pending task for the best idle signed-in account (the signed-in, not-busy slot with the lowest tokens used today; ties go to the lowest slot) and prints it. Limits: 500 tasks kept (oldest finished tasks drop first), title up to 200 characters, detail and result up to 2000 characters.
+- **Memory** lives in `<buffdeck_home>/memory.json`. Kinds are `note`, `decision`, `status`, `handoff`, or any lowercase token (`a-z`, `0-9`, `-`, up to 24 characters). Limits: one line, 2000 characters, 1000 notes kept (oldest dropped). `read` shows notes newest last; `search` is a case-insensitive substring match on text, project, kind, or sender.
+- Both files are local to this PC (not synced over LAN). They are plain file writes: no chat start, no prompt, no LLM call, no tokens. Never store secrets, tokens, credentials, cookies, pairing codes, or personal data in memory or tasks.
+
 ### Command line
 
 ```text
@@ -145,6 +154,13 @@ buffdeck-msg bus post <topic> "note"       post to the shared agent bus (no toke
 buffdeck-msg bus read [--topic T] [--since N]
 buffdeck-msg bus wait [--topic T] [--since N] [--timeout N]
 buffdeck-msg bus status                   show bus topics and head sequence
+buffdeck-msg task add <title> [--detail <text>] [--project <name>]
+buffdeck-msg task list [--status S] [--project P]
+buffdeck-msg task next                      claim next task for best idle signed-in account
+buffdeck-msg task claim <id> <aN> | done <id> [result] | fail <id> [result] | reopen <id> | rm <id>
+buffdeck-msg memory add <kind> <text> [--project P]   save a decision, status, handoff or note
+buffdeck-msg memory read [--project P] [--kind K] [--limit N]
+buffdeck-msg memory search <words> [--project P]
 buffdeck-msg queue add "text"              add a ready prompt to a tab's queue
 buffdeck-msg queue list                    show queued prompts
 buffdeck-msg queue assist [text]           ask the brain to shape prompts
@@ -391,7 +407,7 @@ History is a searchable list of all CLI chats and Freebuff Desktop threads, newe
 
 - Search box matches case-insensitive substrings in chat titles, projects, project roots, first and last prompts, all prompts, tool names, and CLI answer text (the matching line is shown on the row).
 - Filter chips narrow the list by account or `Freebuff Desktop`, by date range (**ALL**, **TODAY**, **7 DAYS**, **30 DAYS**), and by **TOOLS**.
-- **FIND CURRENT CHAT** clears the filters, selects the open chat (the active tab's chat wins), and sorts open chats to the front of the list. **SHOW ALL** turns the open-chats-first sort off again. The separate **TAKE OVER CHAT** button still grabs the chat into BuffDeck.
+- **FIND CURRENT CHAT** clears the filters, selects the open chat (the active tab's chat wins), and sorts open chats to the front of the list. If the open chat is not indexed yet (a freshly started chat, or the scan has not finished), an amber hint above the list says so and the chat sorts to the top after the next scan or one prompt. **SHOW ALL** turns the open-chats-first sort off again. The separate **TAKE OVER CHAT** button still grabs the chat into BuffDeck.
 - Pinned chats sort first and show a pin marker. The **CHAT META** card in CLI chat detail has **PIN** / **UNPIN**, tag pills with a new-tag input, and a note field, all saved in `history_meta.json`. **EXPORT MD** writes a Markdown summary to the path in the export box (default `<buffdeck_home>/exports/`) and copies it to the clipboard.
 - For desktop threads, search also matches model, effort, location, outcome, and project.
 - The **TOOLS** toggle hides chats with zero recorded tool calls. It also hides desktop threads because they have no local tool-call counts.
@@ -620,6 +636,13 @@ buffdeck-msg pair-show
 buffdeck-msg pair <pc> <code>
 buffdeck-msg retry <id>
 buffdeck-msg cancel <id>
+buffdeck-msg mail send <target[,target...]> <text>
+buffdeck-msg mail read [--all] [--peek]
+buffdeck-msg mail status
+buffdeck-msg bus post <topic> <text>
+buffdeck-msg bus read [--topic T] [--since N] [--limit N]
+buffdeck-msg bus wait [--topic T] [--since N] [--timeout N]
+buffdeck-msg bus status
 buffdeck-msg help
 ```
 
@@ -635,9 +658,13 @@ buffdeck-msg help
 - `pair-show` starts (or shows) this PC's pairing offer and prints the 6-digit code, the seconds left, and this PC's label. `pair <pc> <code>` sends that code to `<pc>` (a known peer name) and stores the shared per-peer key on both PCs; an unknown PC, a wrong code, or an expired code exits 1 with the reason.
 - `retry` sends a dropped message again with a new ID, from the text saved in the message log. It works for messages that started on this PC, and only once: the old entry is marked as retried.
 - `cancel` stops waiting for a pending message, cancels a queued message, and moves it to the dropped list with reason `cancelled by sender`.
+- `mail send <target> <text>` writes a passive note to `<buffdeck-home>/mail.json` (local slot) or sends it to a paired PC over signed `POST /mail`. `mail read [--all] [--peek]` shows unread mail for the calling account and marks it read; `mail status` shows unread counts. Mail never starts a chat, never types a prompt, and never calls an LLM. Limits: one line, 2000 chars, 30 per minute per sender, 100 unread per slot, 500 saved. Off and locked accounts are refused.
+- `bus post <topic> <text>` appends one event to the shared agent bus (`<buffdeck-home>/bus.json`) and pushes it to paired PCs over signed `POST /bus`. `bus read [--topic T] [--since N] [--limit N]` prints events after sequence `N`; `bus wait [--topic T] [--since N] [--timeout N]` blocks in the caller's shell until a matching event arrives (exit 2 on timeout); `bus status` shows topics and the head sequence. The bus is passive and costs no tokens on other accounts. Limits: one line, 2000 chars, 60 per minute per sender, 1000 saved events, topics up to 32 chars (`a-z 0-9 . _ -`).
+- LAN auto-pair: with SHARE ON LAN on both PCs and AUTO-PAIR on (default), BuffDeck pairs with other BuffDeck PCs on the LAN without a code. Each side proves it is the BuffDeck instance at its address (its `/fleet` snapshot carries the same beacon id) before it stores the key. Manual pairing (6-digit code) still works and is never overwritten by auto-pair. UNPAIR adds the PC to `removed_peers`, so auto-pair does not pair it again.
 - Queue commands (`buffdeck-msg queue ...`) are listed in [Prompt queue](#prompt-queue-opt-in).
 - Brain commands (`buffdeck-msg brain ...`) are listed in [Brain mode](#brain-mode).
 - Mail commands (`buffdeck-msg mail ...`) and bus commands (`buffdeck-msg bus ...`) are described in [Use Fleet and agent messages on a LAN](#use-fleet-and-agent-messages-on-a-lan-optional) and [docs/CROSS-PC.md](docs/CROSS-PC.md).
+- Task commands (`buffdeck-msg task ...`) and memory commands (`buffdeck-msg memory ...`) are described in [Autopilot tasks and memory](#autopilot-tasks-and-memory) and [docs/AUTONOMY.md](docs/AUTONOMY.md).
 - Several targets can be given with commas, such as `a3,a4` or `PC-B/a1,PC-C/a2`. `ask` and `send` also accept a team token such as `@reviewers` anywhere a target is accepted. One target sends a simple message; a team or comma list sends one broadcast: it keeps one broadcast id, starts one thread per target, and allows at most 12 targets (13 are refused with a clear error). Queued and offline LAN messages keep their thread id and broadcast id when they are delivered, so both PCs show the same thread and broadcast group. `ask` waits up to the timeout and prints one summary: `broadcast <id>: X answered, Y pending, Z failed`, with one line per target; `send` sends to each target and prints a line per target.
 
 Exit codes: `0` for success, `1` for an error, and `2` when `ask` timed out and the message is still pending. For a broadcast `ask`, the exit code is `0` only when every target answered, else `2`; a refused request (unknown team, more than 12 targets) exits `1`.
@@ -959,7 +986,7 @@ BUFFDECK_DEV_NAV=stats BUFFDECK_DEV_THEME=midnight cargo run
 
 ## Tests
 
-`cargo test` runs 309 unit tests: log file, rotation, panic hook, and health checks (including secret redaction), action registry (unique ids and keys, search, pretty keys, chat tab shortcuts), notifications (event list, quiet rule, fake notifier command), delivery mailbox, peer signing, pairing, replay cache, and key storage, message router (including signed requests, pairing, legacy key migration, threads, follow-ups, broadcast groups, handoff context, and CLEAR OLD), typed log states, drop constructors, prompt delivery rules, threads, teams, chat history parsing and small-log PID lookups, scan cache and engine, desktop database cache, terminal snapshot cache, window-state helpers, single-instance lock, restore file, palette contrast, message target helpers, layout migration, chat-tab mapping (4 accounts x 3 chat slots), brain tab mapping, single-line brain prompts and playbook, brain settings clamp, brain auto account pick, `/ctl/brain` validation plus brain-tab reply routing, prompt queue model (limits, edit/reorder/delete, untrimmed exact undo snapshots, persistence, turn-ready gating with idle settle, local spelling fix with real-word and accented-word protection, helper argument parsing that keeps flags inside prompts and rejects bad ids/positions, future-version file loading, and the brain-block check), `/ctl/queue` validation, login stage/URL unwrap and auto-retry logic, browser opener candidates, external CLI takeover/stop helpers, PROMPTS helpers (queue/batch keys, recovery batch grouping, copy text, search), chat transcript parsing (order, reasoning, tools, completion, credits), and CHAT send decisions (queue vs CLI vs Alt+Enter bypass). `snapshot_bench` is an ignored benchmark test (see above).
+`cargo test` runs 363 unit tests: log file, rotation, panic hook, and health checks (including secret redaction), action registry (unique ids and keys, search, pretty keys, chat tab shortcuts), notifications (event list, quiet rule, fake notifier command), delivery mailbox, peer signing, pairing, replay cache, and key storage, message router (including signed requests, pairing, legacy key migration, threads, follow-ups, broadcast groups, handoff context, and CLEAR OLD), typed log states, drop constructors, prompt delivery rules, threads, teams, chat history parsing and small-log PID lookups, scan cache and engine, desktop database cache, terminal snapshot cache, window-state helpers, single-instance lock, restore file, palette contrast, message target helpers, layout migration, chat-tab mapping (4 accounts x 3 chat slots), brain tab mapping, single-line brain prompts and playbook, brain settings clamp, brain auto account pick, `/ctl/brain` validation plus brain-tab reply routing, prompt queue model (limits, edit/reorder/delete, untrimmed exact undo snapshots, persistence, turn-ready gating with idle settle, local spelling fix with real-word and accented-word protection, helper argument parsing that keeps flags inside prompts and rejects bad ids/positions, future-version file loading, and the brain-block check), `/ctl/queue` validation, login stage/URL unwrap and auto-retry logic, browser opener candidates, external CLI takeover/stop helpers, PROMPTS helpers (queue/batch keys, recovery batch grouping, copy text, search), chat transcript parsing (order, reasoning, tools, completion, credits), and CHAT send decisions (queue vs CLI vs Alt+Enter bypass), mail (`mail::tests`), the shared bus (`bus::tests`), LAN auto-pair and remote `/mail` and `/bus`, night mode (`night::tests` and control/CLI night checks), account login caps (`account_limits::tests`), FLEET pair-code and quick prompt checks, History find-current hints, and the paid-plan accounts control. `snapshot_bench` is an ignored benchmark test (see above).
 
 `scripts/e2e.sh [tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|threads|restart|lan|lifecycle|all]` runs end-to-end checks against the real debug binary under a headless `sway` session, with `scripts/fake-freebuff` as a stand-in CLI and `grim` for screenshots. It needs `sway`, `swaymsg`, `grim`, `python3`, and a Rust toolchain. Every suite uses its own temp folder, a private `HOME` and `BUFFDECK_HOME`, and does not read or change `~/.config/buffdeck`, `~/.config/manicode`, or `~/.local`. The script kills only the processes it started itself.
 
@@ -996,11 +1023,11 @@ BUFFDECK_DEV_NAV=stats BUFFDECK_DEV_THEME=midnight cargo run
 
 ### Platform and build
 
-- BuffDeck runs on Linux only. It has no Windows or macOS UI. It has no `.deb`, AppImage, or Flatpak package; install from the release tarball with `scripts/install.sh`, or build from source.
+- BuffDeck runs on Linux and Windows. Linux is the primary target and has a release tarball + `scripts/install.sh`; Windows builds from source (CI runs `cargo check` and `cargo test` on Windows). There is no macOS UI and no `.deb`, AppImage, or Flatpak package.
 - The built-in CLI installer downloads only the Linux x64 archive. The built-in manifest pins Freebuff CLI v0.2.39 and its SHA-256 digest; an optional `cli-release.json` can override the version, URL, and digest. **UPDATE** downloads the manifest release with a checksum check and keeps the previous binary for **ROLL BACK**. It is not a general auto-updater, and it refuses to run while tabs are open.
 - The Config screen detects the installed CLI version by running the binary in the background and caches the result for 6 hours (the cache key includes the binary path, size, and modification time). When the binary cannot report a version, the card says so instead of showing a version.
 - The window restores its saved bounds, last screen, and active tab from `ui_state.json`. Wayland compositors usually decide window placement, so the restored position depends on the compositor. A change made in the last 0.9 seconds before a crash or `kill -9` is not saved; a clean exit writes `ui_state.json` at once.
-- `cargo test` runs 303 unit tests: log file, rotation, panic hook and health checks (including secret redaction), action registry, notifications, delivery mailbox, peer signing and pairing, message routing and delivery rules, threads, teams, typed log states and drop constructors, chat history parsing, the scan cache, live-tab lookups, the scan engine, the desktop database cache, terminal scrollback and snapshot cache, history filters, pins, notes, and export, templates, budgets, rules, backup and reset, CLI release checks, onboarding, digest, compare, panel sends, attachments, remote control (trust, approval, rate limit), window-state clamping, the single-instance lock, the restore file, palette contrast, message target helpers, layout migration, chat-tab mapping, prompt queue and local spelling fix, and UI scale. `scripts/e2e.sh` covers the six UI screens (including MESSAGES), the multi-chat deck, New Project, open-folder, multiple chats per account (3 live chats, 12-chat pool limit), brain mode (reserved brain chat, single-line prompt, away tick/idle/wake/stop, replies back to the sending chat tab), the prompt queue (hold, edit, reorder, delete, local fix and undo, one-turn-at-a-time delivery, persistence, opt-out), login, project tools, real PTY tabs with a fake CLI, threads/follow-ups/teams (including `--template` and `--file` with the inbox copy), restart and retry, two-instance LAN messaging on one PC, and lifecycle (single instance, window close cleanup, restore session and saved folders, stale lock, SIGTERM). The desktop database cache is tested with a temporary database, not a live Freebuff Desktop database; moving a window or closing it on a real desktop session, discovery beacons, and peer visuals have no direct automated tests. The new CONFIG, DECK, HISTORY, and STATS buttons and the FLEET approval strip have no click-driven E2E checks; the control functions behind them are covered by unit tests and all six screens render in the UI suite. The multi-chat UI is checked with the `BUFFDECK_DEV_EXTRA` debug hook and a screenshot; clicking a chat chip or pressing `Alt+N` / `Alt+Left` / `Alt+Right` is covered by action tests and the `chats` e2e suite, not by simulated clicks. The Brain dialog is checked with `BUFFDECK_DEV_BRAIN` and a screenshot; its buttons and the BRAIN chip are covered by unit tests and the `brain` e2e suite (which drives the same actions through `buffdeck-msg brain ...`), not by simulated clicks. The prompt queue panel is checked with the queue `grim` screenshot and driven through `/ctl/queue`; its row and draft buttons are code-checked and unit-tested, not clicked by the E2E script. The `login` suite checks auto Enter retries, full wrapped-link opening, the plain `freebuff login` fallback and automatic return to the normal CLI, and that a paused queued prompt on the signing-in tab survives the fallback and is sent after resume; the sign-in bar buttons, History TAKE OVER CHAT, and prompt COPY/USE/COPY ALL buttons are code-checked and their helpers are unit-tested, not clicked by the E2E script.
+- `cargo test` runs 363 unit tests: log file, rotation, panic hook and health checks (including secret redaction), action registry, notifications, delivery mailbox, peer signing and pairing, message routing and delivery rules, threads, teams, typed log states and drop constructors, chat history parsing, the scan cache, live-tab lookups, the scan engine, the desktop database cache, terminal scrollback and snapshot cache, history filters, pins, notes, and export, templates, budgets, rules, backup and reset, CLI release checks, onboarding, digest, compare, panel sends, attachments, remote control (trust, approval, rate limit), window-state clamping, the single-instance lock, the restore file, palette contrast, message target helpers, layout migration, chat-tab mapping, prompt queue and local spelling fix, UI scale, passive mail, the shared agent bus, LAN auto-pair, night mode, account login caps, FLEET quick prompt and pair-code checks, History find-current hints, and the paid-plan accounts control. `scripts/e2e.sh` covers all eight screens (including MESSAGES, PROMPTS, and VISUAL OVERVIEW), the multi-chat deck, New Project, open-folder, multiple chats per account (3 live chats per account, 2 on accounts by default), brain mode (reserved brain chat, single-line prompt, away tick/idle/wake/stop, replies back to the sending chat tab), the prompt queue (hold, edit, reorder, delete, local fix and undo, one-turn-at-a-time delivery, persistence, opt-out), login, project tools, real PTY tabs with a fake CLI, threads/follow-ups/teams (including `--template` and `--file` with the inbox copy), restart and retry, two-instance LAN messaging on one PC, LAN mail/bus link (`link`), autonomy, autopilot tasks/memory, and lifecycle (single instance, window close cleanup, restore session and saved folders, stale lock, SIGTERM). The desktop database cache is tested with a temporary database, not a live Freebuff Desktop database; moving a window or closing it on a real desktop session, discovery beacons, and peer visuals have no direct automated tests. The new CONFIG, DECK, HISTORY, and STATS buttons and the FLEET approval strip have no click-driven E2E checks; the control functions behind them are covered by unit tests and all six screens render in the UI suite. The multi-chat UI is checked with the `BUFFDECK_DEV_EXTRA` debug hook and a screenshot; clicking a chat chip or pressing `Alt+N` / `Alt+Left` / `Alt+Right` is covered by action tests and the `chats` e2e suite, not by simulated clicks. The Brain dialog is checked with `BUFFDECK_DEV_BRAIN` and a screenshot; its buttons and the BRAIN chip are covered by unit tests and the `brain` e2e suite (which drives the same actions through `buffdeck-msg brain ...`), not by simulated clicks. The prompt queue panel is checked with the queue `grim` screenshot and driven through `/ctl/queue`; its row and draft buttons are code-checked and unit-tested, not clicked by the E2E script. The `login` suite checks auto Enter retries, full wrapped-link opening, the plain `freebuff login` fallback and automatic return to the normal CLI, and that a paused queued prompt on the signing-in tab survives the fallback and is sent after resume; the sign-in bar buttons, History TAKE OVER CHAT, and prompt COPY/USE/COPY ALL buttons are code-checked and their helpers are unit-tested, not clicked by the E2E script.
 - The UI asks for `Adwaita Sans` and `JetBrainsMono Nerd Font`. Without them, text uses system fallback fonts and layout can differ.
 
 ### Accounts and terminal
diff --git a/ROADMAP.md b/ROADMAP.md
index 80a52af..bb47668 100644
--- a/ROADMAP.md
+++ b/ROADMAP.md
@@ -1,5 +1,8 @@
 # BuffDeck Roadmap: from working tool to finished product
 
+> Historical plan from the 0.2.0 baseline. Most items below are done. For the
+> current plan to a finished 1.0, see [docs/ROADMAP-1.0.md](docs/ROADMAP-1.0.md).
+
 Baseline: **BuffDeck 0.2.0** (December 2026). Four CLI account tabs with real PTY sessions, Fleet LAN view, agent messages with a saved log, History, Stats, and Config. 9 unit tests. No CI, no installer, Linux only.
 
 This roadmap lists the **major work** left to make BuffDeck a finished product for daily heavy use on your own PCs. It has **28 items** across five tracks: **Foundation** (6), **UX** (6), **Messaging** (6), **Workflow** (6), and **Quality** (4). Items are grouped by phase, then numbered in reading order. Each item is written as a build card: what is missing today (with file paths), what ships, and checks that can fail.
diff --git a/docs/ACCOUNT-GUARDRAILS.md b/docs/ACCOUNT-GUARDRAILS.md
index 3bf5d43..7b5ba6f 100644
--- a/docs/ACCOUNT-GUARDRAILS.md
+++ b/docs/ACCOUNT-GUARDRAILS.md
@@ -37,6 +37,47 @@ extra accounts out by moving their `credentials.json` into:
   paid opt-in off holds the extra logins again.
 - A fresh login replaces an old held copy for that slot.
 
+## Any slot can be active (cap is a count, not slot 1–2)
+
+The lock is on how many accounts are signed in at once (2 CLI + 1 desktop on
+the free plan), not on which slot numbers. You can use A3 or A4 in place of A1
+or A2.
+
+- Accounts 1 and 2 are **on** by default; accounts 3 and 4 are **off**
+  (opt-in). At most 2 accounts can be on at once (`MAX_ENABLED_ACCOUNTS`).
+- **CONFIG → CLI ACCOUNTS** lists every slot. An on slot has **HOLD** (signed
+  in), **USE** / **SIGN IN** (not signed in), **LOCK** / **UNLOCK**, and
+  **TURN OFF**. An off slot has **TURN ON**.
+- **HOLD** signs a signed-in slot out, moves its login to held-accounts (mode
+  0600), and turns the slot off. **USE** / **SIGN IN** turns the slot on; when
+  2 accounts are already on, it first holds the lowest on slot that has no
+  live chat (`pick_slot_to_hold`), then restores the chosen slot's held login
+  if there is one. If every on slot has a live chat, it refuses with a clear
+  message.
+- **TURN ON** makes room the same way: it turns off the lowest on account with
+  no live chat. **TURN OFF** holds that slot's login.
+- **LOCK** keeps an on account from starting, getting messages, or being
+  picked by the brain until you **UNLOCK** it. A locked slot cannot be used
+  with USE / SIGN IN.
+- The DECK launcher for a held slot shows **USE THIS SLOT** instead of START
+  SESSION. A slot with a live chat cannot be held until its chats stop.
+- Holding or turning off the slot that runs the brain turns the brain off (and
+  ends night mode) so no worker points at a signed-out slot.
+
+## Desktop accounts
+
+- BuffDeck counts distinct signed-in desktop accounts from the Freebuff
+  Desktop `state.json` (`desktop_signed_in`, `desktop_signed_in_in`).
+- `desktop_accounts_to_hold(limits, signed_in, active, pinned)` picks the
+  desktop profiles that must be signed out to stay within the desktop cap.
+  It never picks the active profile or a pinned profile. If protected accounts
+  alone exceed the cap, the cap is exceeded rather than signing out a
+  protected account.
+- BuffDeck does not sign out desktop accounts by itself: the desktop app owns
+  its sign-in state and would overwrite a change made while it runs. CONFIG →
+  LOGIN LIMITS shows a warning when more desktop accounts are signed in than
+  the limit. Sign out extra accounts in Freebuff Desktop (Settings → Account).
+
 ## Turning on the paid plan
 
 A paid plan is active when either is true:
diff --git a/docs/AUTONOMY.md b/docs/AUTONOMY.md
new file mode 100644
index 0000000..2fd64ae
--- /dev/null
+++ b/docs/AUTONOMY.md
@@ -0,0 +1,200 @@
+# Autonomy guide: how Buffy runs the command center
+
+BuffDeck lets one signed-in CLI account run as the **brain** (Buffy). With the
+task list, shared memory, mail, and the agent bus, Buffy can keep the whole
+command center moving with little or no human input. The human stays in
+charge of goals, caps, and risky decisions.
+
+No new LLM backend, API key, or daemon is added. The brain is a normal chat in
+the account the user already signed in, using `buffdeck-msg` on PATH.
+
+## 1. What Buffy can do alone
+
+- Read the task list, claim the next pending task, and dispatch it.
+- Send work to an idle signed-in account (`buffdeck-msg send` / `ask`) or open
+  a project folder (`buffdeck-msg open-folder <folder>`).
+- Create a simple project (`buffdeck-msg new-project <name> --idea "..."`).
+- Check and leave passive mail (`buffdeck-msg mail ...`) and read or post on
+  the shared agent bus (`buffdeck-msg bus ...`).
+- Record what was decided or done in shared memory (`buffdeck-msg memory ...`).
+- Queue prompts for a tab (`buffdeck-msg queue add ...`) and shape a rough
+  prompt with `buffdeck-msg queue assist`.
+- Go quiet with `buffdeck-msg brain idle`, and wake on the next ask or tick.
+
+The brain needs a human for: adding new goals to the task list, answering
+risky or unclear decisions, account login and plan changes, pairing and
+remote-control approval, and anything that needs a secret.
+
+## 2. The loop
+
+Buffy works one step per turn (away tick, night tick, or a direct ask):
+
+1. Read mail: `buffdeck-msg mail read` (and `bus read` for new bus events).
+2. Read memory for the project: `buffdeck-msg memory read --project <name>`
+   or `memory search <words>`.
+3. Claim the next task: `buffdeck-msg task next` (or pick one from
+   `task list --status pending`).
+4. Do the task, or dispatch it to an idle account with `ask` / `send`, and
+   wait for the answer when needed.
+5. Record the outcome: `task done <id> <result>` or `task fail <id> <why>`,
+   then `memory add <kind> <text> --project <name>` for what others need.
+6. When nothing useful is left, run `buffdeck-msg brain idle`.
+
+Away mode sends a tick while the brain is idle. Night mode keeps the PC awake
+and rechecks after `brain idle`. See [NIGHT-MODE.md](NIGHT-MODE.md).
+
+Each tick prompt carries a compact `Work:` block (pending and claimed tasks,
+the next task, unread mail, queued prompts, idle accounts, recent memory), so
+the brain starts with the current state. The tick points at tasks first, then
+mail, then the general next step.
+
+A sleeping brain (`brain idle`) wakes by itself when new work arrives: a new
+pending task, unread mail for its account, or a new bus message. When night
+mode ends without a fresh `MORNING.md`, BuffDeck writes a simple report from
+the task list and recent memory so there is always a summary to read.
+
+The brain dialog shows the same work state with **WAKE BRAIN**, **RUN NEXT
+TASK** and **AUTO-DISPATCH** buttons; `buffdeck-msg brain status` prints the
+work line too.
+
+Auto-dispatch: while away mode or night mode is on, BuffDeck sends the next
+pending task to the best idle signed-in account on its own, at most once every
+15 seconds. It skips tasks that used all 3 tries (`MAX_TASK_TRIES`). The
+prompt names the task, up to 3 recent memory notes for its project, and the
+`task done` / `task fail` commands. Turn it off with `buffdeck-msg brain
+auto-dispatch off` or the **AUTO-DISPATCH** button in the brain dialog.
+
+Closing a task (`task done` or `task fail`) writes a `status` note to shared
+memory on its own, so the brain and other accounts see the outcome without a
+separate `memory add`.
+
+## 3. Tasks: one line from the human, closed by Buffy
+
+File: `<buffdeck_home>/tasks.json`. Status values: `pending`, `claimed`,
+`done`, `failed`.
+
+```text
+buffdeck-msg task add <title> [--detail <text>] [--project <name>] [--priority high|normal|low]
+buffdeck-msg task list [--status pending|claimed|done|failed] [--project P]
+buffdeck-msg task next
+buffdeck-msg task dispatch [--to aN]
+buffdeck-msg task done <id> [result]
+buffdeck-msg task fail <id> [result]
+buffdeck-msg task reopen <id>
+buffdeck-msg task rm <id>
+```
+
+- A new task starts `pending`. `claim` moves a pending task to `claimed`,
+  sets its account, and raises its try count.
+- `priority` is `high`, `normal` (default) or `low`. `task next` and `task
+  dispatch` pick high first, then normal, then low; oldest first inside the
+  same priority. `task list` marks non-normal tasks with `[high]` or `[low]`.
+- `task next` claims the next pending task for an idle signed-in account
+  and prints it. See section 5 for how the account is picked.
+- `task dispatch [--to aN]` claims the next pending task and sends it to the
+  best idle signed-in account (or `aN`) as a prompt that names the task and
+  the `task done` / `task fail` commands. If the send fails, the task goes
+  back to `pending`. Tasks with 3 tries (`MAX_TASK_TRIES`) are skipped and
+  stay pending for a human.
+- `task done` / `task fail` close a claimed or pending task with a short one
+  line result. `task reopen` puts it back to `pending` and clears account and
+  result.
+- Limits: 500 tasks kept (oldest finished tasks drop first), title up to 200
+  characters, detail and result up to 2000 characters, one line each.
+
+## 4. Memory: what humans and agents forget
+
+File: `<buffdeck_home>/memory.json`. Kinds: `note`, `decision`, `status`,
+`handoff`, or any lowercase token (`a-z`, `0-9`, `-`, up to 24 chars; anything
+invalid becomes `note`).
+
+```text
+buffdeck-msg memory add <kind> <text> [--project <name>]
+buffdeck-msg memory read [--project P] [--kind K] [--limit N]
+buffdeck-msg memory search <words> [--project P]
+```
+
+- `read` shows notes newest last; `--limit N` keeps the newest N. `search` is
+  a case-insensitive substring match on text, project, kind, or sender.
+- Limits: one line, 2000 characters, 1000 notes kept (oldest dropped).
+- Memory is local to this PC. It is a file write: no chat start, no prompt,
+  no LLM call, no tokens.
+
+Store: decisions and why, current status of a project, handoffs to the next
+account or the next day, project facts and setup steps, links between tasks.
+
+Never store: passwords, tokens, cookies, credentials, pairing codes, or
+personal data. Memory is not encrypted and can be read by any account on
+this PC.
+
+## 5. Multi-account abstraction
+
+The human does not need to track which of the four accounts is free. Buffy
+asks BuffDeck to choose:
+
+- Candidates are `(slot, logged_in, busy, tokens_today)` for each CLI slot.
+- `pick_account` chooses a **signed-in, not-busy** slot with the **lowest
+  tokens used today**. Ties go to the lowest slot. `None` when every account
+  is offline or busy.
+- Account states: signed in and idle (usable), signed in and busy (skip),
+  logged out or held (skip; see [ACCOUNT-GUARDRAILS.md](ACCOUNT-GUARDRAILS.md)).
+- To give work to an account: `buffdeck-msg ask aN "<task>"` or
+  `buffdeck-msg send aN "<task>"`. To start a project instead of a prompt:
+  `buffdeck-msg open-folder <folder>`.
+
+The brain itself uses the reserved chat tab of its account, so its primary
+chat stays free for messages and routing. Free plan caps are 2 signed-in CLI
+accounts and 1 desktop account; paid opt-in allows 4 CLI and 2 desktop.
+
+## 6. Safety limits and hard stops
+
+- No secrets in prompts, mail, bus events, memory notes, logs, messages, or
+  commits. Never print or copy tokens, credentials, cookies, or pairing codes.
+- Never change account login, fleet sharing, pairing, trust, or remote-control
+  settings from automation. Never approve remote control.
+- Never edit or delete files inside `held-accounts/`, vendor folders
+  (`~/.config/freebuff-desktop`, Freebuff Desktop data), or BuffDeck's own
+  config files.
+- Never run `git push`, `git reset`, or deploy from automation.
+- Stay inside the task list and the folders named by the task. Ask the human
+  for risky or unclear decisions; in away mode, leave a note and pick the
+  safe option.
+- Passive mail, the bus, memory, and tasks never start a chat, type a prompt,
+  or spend tokens on another account.
+- Never send a pairing code in a message, mail, bus event, note, or log.
+
+## 7. Quick examples
+
+Add work in one line:
+
+```bash
+buffdeck-msg task add "Fix the login retry toast" --detail "Repro: toggle login on a1 while away" --project buffdeck
+```
+
+Buffy's turn:
+
+```bash
+buffdeck-msg mail read
+buffdeck-msg memory read --project buffdeck --limit 5
+buffdeck-msg task next
+# ... do the task or send it with: buffdeck-msg ask a2 "Fix the login retry toast in <folder>"
+buffdeck-msg task done t12ab34cd "Fixed; tests pass"
+buffdeck-msg memory add decision "Login retry toast now waits for the CLI prompt" --project buffdeck
+buffdeck-msg brain idle
+```
+
+Check status as a human:
+
+```bash
+buffdeck-msg task list
+buffdeck-msg memory search login
+buffdeck-msg mail status
+buffdeck-msg bus status
+```
+
+## Related docs
+
+- [NIGHT-MODE.md](NIGHT-MODE.md) — opt-in night mode for the brain.
+- [NIGHT-TASKS.md](NIGHT-TASKS.md) — the night task list.
+- [CROSS-PC.md](CROSS-PC.md) — LAN pairing, mail, and bus across PCs.
+- [ACCOUNT-GUARDRAILS.md](ACCOUNT-GUARDRAILS.md) — account caps and held logins.
diff --git a/docs/CROSS-PC-TASKS.md b/docs/CROSS-PC-TASKS.md
new file mode 100644
index 0000000..9ca288a
--- /dev/null
+++ b/docs/CROSS-PC-TASKS.md
@@ -0,0 +1,146 @@
+# Cross-PC tasks and any-account control (design notes)
+
+Status: thought exercise, 2026-12-18. No code yet. This builds on
+`docs/AUTONOMY.md` (local task list `tasks.json`, memory `memory.json`),
+`docs/CROSS-PC.md` (auto-pair, signed LAN), and `docs/NIGHT-MODE.md`.
+
+Goal: the user manages work on both PCs from either PC, and any signed-in
+assistant account on either PC can be the one in control.
+
+## The model in one picture
+
+```
+        +-------------------------- Linux PC --------------------------+
+        |  Brain account (any slot)  --lease-->  Coordinator role      |
+        |  tasks it owns:  home = linux                                |
+        |  workers: a1, a2, a3 (local chats)                           |
+        +--------------------------------------------------------------+
+                      signed LAN (bus, mail, task events)
+        +-------------------------- Windows PC ------------------------+
+        |  Brain account (any slot)  --lease-->  Coordinator role      |
+        |  tasks it owns:  home = windows                              |
+        |  workers: a1, a2 (local chats)                               |
+        +--------------------------------------------------------------+
+```
+
+There is one shared task board and one coordinator at a time. Any agent
+account can be promoted to coordinator. The other PC keeps its own accounts
+and files; nothing moves between PCs unless a task asks for it.
+
+## 1. One board, one home per task
+
+- Every task has a `home` PC (where its project files live) and an `id` that
+  includes the home PC name, for example `win-0007`. Ids are never reused.
+- Both PCs hold a copy of the board. The home PC is the only writer of the
+  task's state. Other PCs send change requests as events; the home PC
+  applies them and publishes the new state.
+- Rationale: two writers on one JSON file across a LAN need locking, clocks
+  and conflict rules. One writer per task needs none of that. The board copy
+  is a cache that can always be rebuilt from the home PC's reply.
+- Sync is event based and resumable: each PC keeps a sequence number. On
+  reconnect it sends everything after the peer's last seen sequence. Today
+  `/bus` only pushes; adding a pull/replay call gives store-and-forward.
+- Offline rule: a task change sent to an offline PC stays in the local
+  outbox with its id. When the PC returns, it is delivered once. The
+  receiver ignores a duplicate id. This is the same duplicate rule the bus
+  already uses.
+
+## 2. Task states and how a task runs
+
+`pending -> claimed -> running -> done | failed | blocked`
+
+- `claimed` names the worker (PC + account) and holds a lease with an
+  expiry (for example 5 minutes, renewed by a heartbeat while the chat
+  works).
+- A lease expiry with no heartbeat returns the task to `pending` (tries + 1).
+  After 3 tries it becomes `failed` and needs a human or the brain's review.
+- `blocked` carries a one-line question for the user. The brain moves on to
+  the next task instead of waiting.
+- Idempotency: a worker never starts a task whose id it already ran on that
+  PC. Each start is logged as an event with (task id, PC, account, time).
+
+## 3. Any account can be the brain
+
+- The brain is a role, not a fixed slot. Any signed-in account on either PC
+  can take it. Today brain mode already picks a slot in the app; the next
+  step is to make the role portable across PCs.
+- Coordinator lease: the brain holds a lease record on the shared bus
+  (`coordinator = <pc>/<account>`, `until = now + 30 s`). It renews every
+  10 s. Exactly one brain acts as coordinator at a time.
+- Handover: when the user switches the brain, or the lease expires, the next
+  brain reads the board, the memory notes and the outbox, then continues.
+  Nothing important lives only in the old chat's context.
+- Standby brain (optional): one more signed-in account watches the lease.
+  If the coordinator dies, the standby takes over after the lease expires.
+  This costs one idle chat, no tokens until it acts.
+- What the brain reads on wake: open tasks, overdue replies, unread mail,
+  new bus events since its cursor, recent memory notes. One compact prompt.
+- Any account can be told "you are in control". The app never assumes slot
+  1 is the boss. The current brain slot is just the account holding the
+  lease.
+
+## 4. Sending work to the other PC
+
+- `buffdeck-msg task assign <id> <PC>/aN` asks the home PC to put task
+  `<id>` on worker `<PC>/aN`. The requester needs the peer trust level
+  `agent` (see below), not `control`.
+- Remote worker flow:
+  1. Coordinator sends `task-assign` (signed `POST` to the peer).
+  2. Peer checks trust, account is signed in and not busy, and the task is
+     for its PC or has a clear instruction with paths. It accepts and
+     replies with the worker and lease.
+  3. Peer opens a chat in the task's project folder (by `.freebuff/project-id`
+     when present, not by path) or uses the project path given in the task.
+  4. When the turn ends, the peer sends `task-result` with the summary and
+     status. The coordinator records it on the home board and in memory.
+- If the peer is offline, the assign stays in the outbox. When it comes
+  back, the assign is delivered and the coordinator is told.
+- Safety: the remote prompt is plain text from the coordinator, typed into
+  a local chat. It cannot change account, pairing, trust or firewall
+  settings. Commands that change settings stay human-only.
+
+## 5. Trust levels for bots
+
+Today trust has `status`, `messages`, `control`, and remote control asks for
+approval each time. For autonomous work add one level, `agent`, that allows:
+
+- task assign, task result, mail, bus events
+- start a chat in a known project folder and type a prompt
+
+It does not allow stop, restart, unpair, trust changes or account changes.
+Every accepted request is logged as one row (peer, action, task id, result).
+A per-peer rate limit and a daily cap keep a loop from flooding the other
+PC. The human can drop a peer back to `messages` at any time.
+
+## 6. What the human sees
+
+One board in BuffDeck (Overview, and later a TASKS screen):
+
+- Columns or chips: waiting, running, needs you, done, failed.
+- Each row: title, home PC, worker account, age, last result line.
+- **NEEDS YOU** rows show the one-line question from `blocked`.
+- One-click actions: take over, reassign to another account or PC, retry,
+  cancel. No raw JSON, ids or paths unless copied on purpose.
+
+The user should never need to know which PC holds which file. The board
+says "on Windows · a2 · running 2m" or "waiting for Linux to come back".
+
+## 7. Smallest useful first slices
+
+1. **Pull sync for the bus and task board.** Add `GET /bus?since=N` on the
+   signed fleet server and a per-peer cursor. Then both PCs can rebuild the
+   board after downtime.
+2. **Home-PC task events.** Two new bus event types, `task-update` and
+   `task-request`, with the home PC as single writer. The local `tasks.json`
+   stays the source of truth on the home PC.
+3. **Coordinator lease.** A lease record on the bus plus renew/expire in
+   the app tick. The existing brain picks up the lease instead of being a
+   local-only switch.
+4. **`agent` trust and `task-assign` / `task-result`.** Signed peer routes,
+   audit rows, offline outbox.
+5. **Board view.** A TASKS card in Overview grouped by PC and status, with
+   NEEDS YOU on top.
+
+Each slice is small, testable with two local instances under headless sway
+(like the `lan` and `autonomy` e2e suites), and keeps both PCs usable when
+the other is off.
diff --git a/docs/NIGHT-LOG.md b/docs/NIGHT-LOG.md
index d68def2..830dc23 100644
--- a/docs/NIGHT-LOG.md
+++ b/docs/NIGHT-LOG.md
@@ -3,24 +3,24 @@
 Manual checks for the desktop build. Record only pass/fail lines and short
 notes. **No secrets, tokens, pairing codes, or emails.**
 
-Status: these checks have NOT been run yet. Every line starts as "not run".
+Status: these checks are not all run yet. Every line starts as "not run".
 Change a line to pass or fail only after you run it and see the result.
 
 ## Checklist
 
 | # | Check | How to check | Result | Note |
 | --- | --- | --- | --- | --- |
-| 1 | Quick prompt to a local account | Fleet → QUICK PROMPT: pick a local logged-in account, send, see the reply in Agent Messages | not run | |
-| 2 | Quick prompt to a paired PC (if online) | Same card, pick `PC/aN` on an online paired PC | not run | |
-| 3 | NIGHT MODE on | Click **NIGHT MODE** in the top bar; chip shows **NIGHT MODE · ON**; brain away starts | not run | |
-| 4 | NIGHT MODE keep-awake | While night mode is on, `systemd-inhibit` is running (for example `pgrep -a systemd-inhibit`) | not run | |
-| 5 | NIGHT MODE off | Click the chip again; inhibitor ends; away mode turns off | not run | |
-| 6 | History FIND CURRENT CHAT | History screen: button clears filters, selects the open chat, sorts open chats first | not run | |
-| 7 | Account caps on free plan | Max 2 CLI + 1 desktop signed in; ALLOW MORE ACCOUNTS greyed with PAID PLAN; extra CLI credentials held under `held-accounts/` | not run | |
-| 8 | Mail round trip | `buffdeck-msg mail send a2 "test"` then `buffdeck-msg mail read --all` | not run | |
-| 9 | Bus round trip | `buffdeck-msg bus post test "hello"` then `buffdeck-msg bus read --topic test` | not run | |
-| 10 | Auto-pair between PCs | Windows and Linux both sharing; Fleet shows paired within about 10 s with no code | not run | |
+| 1 | Quick prompt to a local account | Fleet → QUICK PROMPT: pick a local logged-in account, send, see the reply in Agent Messages | not run | needs UI click |
+| 2 | Quick prompt to a paired PC (if online) | Same card, pick `PC/aN` on an online paired PC | not run | needs UI click |
+| 3 | NIGHT MODE on | Click **NIGHT MODE** in the top bar; chip shows **NIGHT MODE · ON**; brain away starts | not run | not clicked; `buffdeck-msg night status` shows `night: off`, `brain: off`, `away: off` (exit 0) |
+| 4 | NIGHT MODE keep-awake | While night mode is on, `systemd-inhibit` is running (for example `pgrep -a systemd-inhibit`) | not run | night off; only the desktop's Omarchy suspend-monitor inhibitor runs, no BuffDeck one |
+| 5 | NIGHT MODE off | Click the chip again; inhibitor ends; away mode turns off | not run | needs UI click |
+| 6 | History FIND CURRENT CHAT | History screen: button clears filters, selects the open chat, sorts open chats first | not run | needs UI click |
+| 7 | Account caps on free plan | Max 2 CLI + 1 desktop signed in; ALLOW MORE ACCOUNTS greyed with PAID PLAN; extra CLI credentials held under `held-accounts/` | not run | unit tests only |
+| 8 | Mail round trip | `buffdeck-msg mail send a2 "test"` then `buffdeck-msg mail read --all` | pass | 2026-12-18: `mail send a2 "night log test"` exit 0; `mail read --all --peek` listed it (4 unread, not marked read); `mail status` showed a2 4 unread |
+| 9 | Bus round trip | `buffdeck-msg bus post test "hello"` then `buffdeck-msg bus read --topic test` | pass | 2026-12-18: `bus post test "hello"` posted seq 4, pushed to 1 PC; `bus read --topic test` showed seq 4; `bus wait --since 4 --timeout 1` timed out with exit 2 |
+| 10 | Auto-pair between PCs | Windows and Linux both sharing; Fleet shows paired within about 10 s with no code | pass | log line `auto-paired with ASUS-TUF-Z790` (earlier run); `mail read --all --peek` showed 2 mails from ASUS-TUF-Z790; `bus post` pushed to 1 PC |
 
 ## Log
 
-Add one line per run: date, who ran it, build head, result.
+- 2026-12-18, linux-buffy (smoke card), build head cefbc89, binary 0.2.0 (`buffdeck --version` exit 0): mail round trip pass, bus round trip pass, night status off, auto-pair evidence pass. UI checks 1-7 not run.
diff --git a/docs/NIGHT-MODE.md b/docs/NIGHT-MODE.md
index d0f0da6..3104b62 100644
--- a/docs/NIGHT-MODE.md
+++ b/docs/NIGHT-MODE.md
@@ -8,11 +8,23 @@ AI brain account keep the command center working while the user is asleep.
 - Top bar: click **NIGHT MODE**. It shows **NIGHT MODE · ON** while active.
 - Shell: `buffdeck-msg night on`, `buffdeck-msg night off`,
   `buffdeck-msg night status`.
-- Control API: `POST /ctl/brain` with `{"action":"night","on":true|false}`.
+- Schedule: `buffdeck-msg night schedule 23:00 07:00` starts night mode at
+  23:00 local time and ends it at 07:00; `buffdeck-msg night schedule off`
+  clears it. A window that crosses midnight works. The brain dialog shows the
+  schedule. A scheduled start needs a signed-in brain account; if none is
+  signed in, BuffDeck tries again in a minute.
+- Control API: `POST /ctl/brain` with `{"action":"night","on":true|false}`
+  or `{"action":"night-schedule","start":"23:00","end":"07:00"}`.
 
-Turning it on needs a signed-in brain account. BuffDeck enables the brain and
-away mode, sends one first instruction with the task list path
-(`docs/NIGHT-TASKS.md`), and starts a keep-awake helper:
+Night mode is powered by one signed-in agent. If the current brain slot is not
+signed in, BuffDeck picks the signed-in slot with the most free usage today.
+To choose the lead agent yourself, open **BRAIN** (or `Ctrl+Shift+B`), click a
+signed-in account (A1–A4), then click **START NIGHT MODE**. The top bar chip
+shows **NIGHT · A2** (for example) while that account leads.
+
+BuffDeck enables the brain and away mode, sends one first instruction that
+points to the task list in the brain folder (`NIGHT-TASKS.md`, copied from
+`docs/NIGHT-TASKS.md`), and starts a keep-awake helper:
 
 ```text
 systemd-inhibit --what=idle:sleep --who=BuffDeck --why="Night mode: the brain is working" ...
@@ -25,10 +37,28 @@ keep-awake is unavailable.
 ## What happens while it runs
 
 - The brain gets away ticks as usual and knows NIGHT MODE is on in its prompt.
-- The first instruction tells it to read `docs/NIGHT-TASKS.md` and work one
-  small task at a time, run each task's check, and keep notes short.
+- The first instruction makes it the **lead agent**: work the night task list
+  one small task at a time, then keep real work moving with `buffdeck-msg
+  list`, `task next`, `memory read`, `mail read`, `bus read --topic agents`
+  and `queue list`, and give work to other signed-in accounts with `ask` /
+  `send`.
+- It keeps `MORNING.md` in the brain folder up to date: what it finished, what
+  is running, and what to check first. When night mode ends, BuffDeck says
+  whether the morning report is ready and where it is.
+- If the brain chat ends on its own during the night, BuffDeck restarts it up
+  to 3 times (`NIGHT_MAX_RESTARTS`), so one crash does not stop the night.
 - If the brain runs `buffdeck-msg brain idle`, night mode wakes it again after
-  10 minutes to look for new work.
+  10 minutes to look for new work. A new pending task, unread mail for the
+  brain account, or a new bus message wakes it at once.
+- Auto-dispatch: while night mode (or away mode) is on, BuffDeck sends the
+  next pending task to the best idle signed-in account on its own, at most
+  once every 15 seconds. Tasks that used all 3 tries are skipped. The prompt
+  names the task, recent project memory, and the `task done` / `task fail`
+  commands. Turn it off with `buffdeck-msg brain auto-dispatch off` or the
+  **AUTO-DISPATCH** button in the brain dialog.
+- Closing a task writes a `status` note to shared memory on its own.
+- If the brain did not write a fresh `MORNING.md`, BuffDeck writes a simple
+  report from the task list and recent memory when night mode ends.
 - Night mode ends by itself after 10 hours.
 - It also ends when the brain is disabled or the user turns night mode off.
   Turning it off also turns away mode off; the brain chat stays open.
diff --git a/docs/NIGHT-TASKS.md b/docs/NIGHT-TASKS.md
index 81780f1..b06bece 100644
--- a/docs/NIGHT-TASKS.md
+++ b/docs/NIGHT-TASKS.md
@@ -24,49 +24,49 @@ a time while the user sleeps. Each task is small, file-scoped, and has a check.
 
 ## A. Fleet and prompting from any PC (highest priority)
 
-- [ ] **A1. Quick prompt fallback (20 min).** In `src/views_fleet.rs` and
+- [x] **A1. Quick prompt fallback (20 min).** In `src/views_fleet.rs` and
       `src/app.rs`, make the FLEET quick prompt fall back to the first
       available target when `msg_target` points at a chat that went offline or
       logged out. Show the selected chip clearly. Check: `cargo check`.
-- [ ] **A2. Quick prompt waiting state + cancel (25 min).** In the FLEET
+- [x] **A2. Quick prompt waiting state + cancel (25 min).** In the FLEET
       QUICK PROMPT card, show the waiting row with target and preview while
       `msg_wait` is set and add a **CANCEL** button that calls the same cancel
       path as Agent Messages. Keep focus in `fleetprompt` after send. Files:
       `src/views_fleet.rs`, `src/app.rs`. Check: `cargo check` and a manual
       build if the desktop is available.
-- [ ] **A3. Pairing card validation (25 min).** Disable **PAIR** until the
+- [x] **A3. Pairing card validation (25 min).** Disable **PAIR** until the
       other PC name is non-empty and the code is 6 digits. Show a short inline
       hint instead of only a toast. Files: `src/views_fleet.rs`, `src/app.rs`.
       Check: `cargo check`.
-- [ ] **A4. Unread mail visibility (30 min).** Show unread mail counts per
+- [x] **A4. Unread mail visibility (30 min).** Show unread mail counts per
       local account on Fleet (use `mail::unread_counts()`) with a short
       `buffdeck-msg mail read` hint. Refresh with the normal tick. Files:
       `src/views_fleet.rs`, `src/app.rs`. Check: `cargo test mail`.
-- [ ] **A5. Auto-pair status line (30 min).** On the sharing strip, show the
+- [x] **A5. Auto-pair status line (30 min).** On the sharing strip, show the
       last auto-pair result (paired / waiting for firewall / no peer) using the
       existing `auto_pair_msg` state, plus the LAN ports to open. Files:
       `src/views_fleet.rs`, `src/app.rs`. Check: `cargo check`.
-- [ ] **A6. Fleet narrow layout (20 min).** Check the Fleet screen at a narrow
+- [x] **A6. Fleet narrow layout (20 min).** Check the Fleet screen at a narrow
       window (~960×700): quick prompt chips, Pair card, and buttons wrap without
       overflow. Adjust flex-wrap/min widths in `src/views_fleet.rs`. Check:
       `cargo check` and a screenshot if a display is available.
 
 ## B. Night mode
 
-- [ ] **B1. Control/CLI night tests (25 min).** Add tests for the `/ctl/brain`
+- [x] **B1. Control/CLI night tests (25 min).** Add tests for the `/ctl/brain`
       `night` action validation (`src/control.rs`) and confirm
       `buffdeck-msg night status` prints `night: on/off`
       (`src/msg_cli.rs`). Check: `cargo test control` and `cargo test msg_cli`.
-- [ ] **B2. Night prompt tests (20 min).** In `src/brain.rs`, test that the
+- [x] **B2. Night prompt tests (20 min).** In `src/brain.rs`, test that the
       away tick prompt includes the NIGHT MODE sentence only when
       `BrainContext.night` is true, and that the prompt stays under 1400
       characters. Check: `cargo test brain`.
-- [ ] **B3. Night timer core (35 min).** Extract a pure helper in
+- [x] **B3. Night timer core (35 min).** Extract a pure helper in
       `src/night.rs` (for example `next_night_action`) that decides: expire at
       10 hours, stop when the brain is disabled, wake at `night_wake_at` after
       `brain idle`. Add unit tests for each case and use it from `night_tick`.
       Check: `cargo test night`.
-- [ ] **B4. Night mode docs (25 min).** Add `docs/NIGHT-MODE.md` covering the
+- [x] **B4. Night mode docs (25 min).** Add `docs/NIGHT-MODE.md` covering the
       top-bar chip, `buffdeck-msg night on|off|status`, what it does (away mode,
       task list, keep-awake via `systemd-inhibit`, 10 h auto-off, 10 min
       recheck), and safety limits (no secrets, no remote approval, no account
@@ -74,33 +74,33 @@ a time while the user sleeps. Each task is small, file-scoped, and has a check.
 
 ## C. History FIND CURRENT CHAT
 
-- [ ] **C1. `current_first` unit test (20 min).** Add a test in
+- [x] **C1. `current_first` unit test (20 min).** Add a test in
       `src/views_history.rs` that `current_first` moves open chat keys to the
       front and keeps the order of both groups stable. Check:
       `cargo test views_history`.
-- [ ] **C2. Current chat not indexed yet (20 min).** If the open chat key is
+- [x] **C2. Current chat not indexed yet (20 min).** If the open chat key is
       not in the scanned list, keep filters cleared, leave the list usable, and
       show a toast that the chat is not indexed yet. Files:
       `src/views_history.rs`. Check: `cargo test views_history`.
-- [ ] **C3. History find-current docs (15 min).** Describe **FIND CURRENT
+- [x] **C3. History find-current docs (15 min).** Describe **FIND CURRENT
       CHAT** and **SHOW ALL** in the README History section (open chats sort
       first, active tab wins). Files: `README.md`. Check: read-through.
 
 ## D. Account guardrails
 
-- [ ] **D1. Guardrails doc (30 min).** Write `docs/ACCOUNT-GUARDRAILS.md`: free
+- [x] **D1. Guardrails doc (30 min).** Write `docs/ACCOUNT-GUARDRAILS.md`: free
       caps are 2 CLI accounts plus 1 desktop app; paid opt-in allows 4 CLI plus
       2 desktop through `BUFFDECK_PAID_PLAN=1` or
       `<buffdeck_home>/paid_plan`; the Linux app holds extra credentials in
       `<buffdeck_home>/held-accounts/account-N/credentials.json` (mode 0600)
       and keeps those slots signed out; never log credentials or tokens. Files:
       `docs/ACCOUNT-GUARDRAILS.md`. Check: read-through.
-- [ ] **D2. Account cap invariant tests (30 min).** In `src/account_limits.rs`,
+- [x] **D2. Account cap invariant tests (30 min).** In `src/account_limits.rs`,
       add tests that a free plan never leaves more than 2 CLI slots logged in
       or more than 1 desktop account, held accounts are not logged in, and the
       paid flag allows up to 4 CLI and 2 desktop. Check:
       `cargo test account_limits`.
-- [ ] **D3. Login limits UI check (20 min).** Confirm the greyed **ALLOW MORE
+- [x] **D3. Login limits UI check (20 min).** Confirm the greyed **ALLOW MORE
       ACCOUNTS · PAID PLAN** control stays disabled on the free plan and shows
       the paid state when the flag or file is present. Files:
       `src/views_settings.rs`. Check: `cargo check` and a screenshot if a
@@ -108,34 +108,34 @@ a time while the user sleeps. Each task is small, file-scoped, and has a check.
 
 ## E. Prompt queue and AI assist
 
-- [ ] **E1. Queue assist state (25 min).** Make the **AI ASSIST** button in the
+- [x] **E1. Queue assist state (25 min).** Make the **AI ASSIST** button in the
       prompt queue panel show why it is disabled when no CLI account is signed
       in, and keep **UNDO** working after an assist batch. Files:
       `src/views_deck.rs`, `src/queue.rs`. Check: `cargo test queue`.
-- [ ] **E2. Queue CLI docs (20 min).** Document `buffdeck-msg queue add`,
+- [x] **E2. Queue CLI docs (20 min).** Document `buffdeck-msg queue add`,
       `queue list`, `queue assist`, and the queue panel in `README.md`. Files:
       `README.md`. Check: read-through.
 
 ## F. Cross-PC workflow
 
-- [ ] **F1. Cross-PC guide (35 min).** Write `docs/CROSS-PC.md`: LAN ports TCP
+- [x] **F1. Cross-PC guide (35 min).** Write `docs/CROSS-PC.md`: LAN ports TCP
       8792 (or the chosen fleet port) and UDP 8790; Linux `ufw` and Windows
       firewall allow commands; **AUTO-PAIR** and manual pairing; passive mail
       (no chat start, no tokens); never send pairing codes in messages or
       notes; Linux-first build then pull/replicate on Windows; hot reload by
       rebuild/relaunch; run `cargo test` on both. Files: `docs/CROSS-PC.md`.
       Check: read-through.
-- [ ] **F2. Mail docs in README (20 min).** Add a short **Mail** paragraph to
+- [x] **F2. Mail docs in README (20 min).** Add a short **Mail** paragraph to
       the README LAN/Fleet sections (`buffdeck-msg mail send/read/status`, one
       line, passive, rate limit 30/min, unread cap 100 per slot). Files:
       `README.md`. Check: read-through.
 
 ## G. General polish
 
-- [ ] **G1. Release warnings (25 min).** Run `cargo build --release` and fix
+- [x] **G1. Release warnings (25 min).** Run `cargo build --release` and fix
       dead-code or unused warnings in files touched by this list only. Do not
       rewrite unrelated modules. Check: `cargo build --release`.
-- [ ] **G2. Empty and error states (30 min).** Review Fleet QUICK PROMPT, PAIR
+- [x] **G2. Empty and error states (30 min).** Review Fleet QUICK PROMPT, PAIR
       A PC, and MESSAGES: every empty state names the next action and no error
       prints a token or credential. Files: `src/views_fleet.rs`,
       `src/views_messages.rs` (or the MESSAGES view file). Check:
@@ -150,3 +150,7 @@ a time while the user sleeps. Each task is small, file-scoped, and has a check.
 ## Notes
 
 Add one line per finished task: date, task id, result.
+
+## Done notes
+
+- 2026-12-18: A1-A6, B1-B4, C1-C3, D1-D3, E1-E2, F1-F2, G1-G2 done by linux-buffy subagents (commit 731cae1); cargo test 342 pass, cargo build --release ok. G3 smoke tests not run.
diff --git a/docs/PERFORMANCE.md b/docs/PERFORMANCE.md
new file mode 100644
index 0000000..9a82e5d
--- /dev/null
+++ b/docs/PERFORMANCE.md
@@ -0,0 +1,71 @@
+# BuffDeck performance notes
+
+Measured 2026-12-18 on `bindles-alienware-aurorar13` (Linux, Hyprland).
+Source head `9a245e7`; the running release binary was built at 02:14
+(`target/release/buffdeck`, 43,339,640 bytes, installed at
+`~/.local/bin/buffdeck`). All numbers below are observed values, not targets.
+
+## Cold start (log timestamps)
+
+Method: paired each `BuffDeck <ver> starting (pid N)` line with the following
+`window opened` line in `~/.config/buffdeck/logs/buffdeck.log` (real home,
+real desktop session).
+
+- Paired starts: 21 (all 21 starts in the log paired)
+- Min: 214.0 ms
+- Median: 273.0 ms
+- Max: 641.0 ms
+- Last 5 starts: 282.0, 264.0, 235.0, 279.0, 267.0 ms
+
+This covers process start through window creation. It does not include the
+time until the first history scan finishes on screen.
+
+## Terminal snapshot (`snapshot_bench`, ignored test)
+
+Command: `cargo test -- --ignored --nocapture snapshot_bench` (exit 0).
+Grid 36x112, 73 runs, 2668 text bytes, debug/test profile:
+
+| Measure | Result |
+| --- | --- |
+| `build_snapshot` x200 | 108.3 µs per call |
+| Cached `snapshot()` x5000 | 30 ns per call (same pointer) |
+| `snapshot()` with focus flips x400 | 107.0 µs per rebuild |
+
+## History scan cache (`buffdeck --scan-bench 200`)
+
+Command: `BUFFDECK_HOME=<temp dir> buffdeck --scan-bench 200` (exit 0).
+200 synthetic chats built in a temp fixture, release binary:
+
+| Measure | Result |
+| --- | --- |
+| Cold full scan | 20.19 ms (200 chats parsed) |
+| Warm full scan | 0.98 ms (0 chats parsed, same snapshot) |
+| One-chat change scan | 1.95 ms (1 chat parsed) |
+| Live chat refresh | 1.30 ms (updated chat found) |
+| Stats recompute | 0.14 ms (200 chats, 200 projects) |
+| Steady-state speedup | 20.5x |
+
+Scan and desktop cache tests: `cargo test scan::` 4 passed (exit 0),
+`cargo test desktop::` 3 passed (exit 0). `src/scan_bench.rs` builds the
+fixture with large `run-state.json` files (hundreds of KB, like the CLI).
+
+## Running process memory
+
+Read from `/proc/294521/smaps_rollup` for the installed BuffDeck (pid 294521):
+
+- RSS: 233,044 kB (~228 MB)
+- PSS: 158,262 kB (~155 MB)
+- Private clean: 32,024 kB
+- Private dirty: 108,228 kB
+
+This is one sample at idle with no live chat tabs. It is higher than the
+older 141 MB baseline noted in the workspace spec, likely because more
+screens and features are loaded; that baseline was not re-measured here.
+
+## What was not measured
+
+- First history scan time against the full real profile (only the 200-chat
+  synthetic fixture was timed).
+- Memory over long sessions with many live chats or Freebuff Desktop open.
+- Windows start or memory (no Windows machine here).
+- The effect of the in-progress cross-PC sync work on startup time.
diff --git a/docs/ROADMAP-1.0.md b/docs/ROADMAP-1.0.md
new file mode 100644
index 0000000..f5116e2
--- /dev/null
+++ b/docs/ROADMAP-1.0.md
@@ -0,0 +1,171 @@
+# BuffDeck 1.0 roadmap
+
+Plan to take BuffDeck from the current **0.2.0** build to a finished, polished
+**1.0.0** that the user can run every day on Linux and Windows.
+
+Baseline: main at `b1865f4` (December 2026). 363 unit tests pass. `scripts/e2e.sh`
+has 16 suites (tabs, open-folder, chats, brain, queue, login, new-project,
+project-tools, ui, threads, restart, lan, lifecycle, autonomy, autopilot, link).
+The Windows port layer is merged into main (R1 done) and CI has Linux and
+Windows jobs (R2 done). Version is 1.0.0 (R3 done).
+
+This file replaces the old 0.2.0 plan in `ROADMAP.md`. It lists only what is
+left for 1.0. Each card has an owner area, a size (S ≤ 1 day, M 2–4 days,
+L 1–2 weeks), and a check that can fail.
+
+## What "1.0" means
+
+1. One build runs on Linux and Windows from the same main branch, with green
+   tests on both.
+2. One command installs it, it opens from the app menu, and it never runs twice.
+3. A prompt reaches any signed-in account or paired PC, and the answer comes
+   back, or the user sees exactly why.
+4. The layout is simple: 4 main screens plus MORE, readable on a narrow window,
+   with advanced settings folded away.
+5. Any account slot can be active; the cap is on how many are signed in at once
+   (2 CLI + 1 desktop free, 4 CLI + 2 desktop paid opt-in).
+6. Night mode is powered by a chosen signed-in agent, survives one crash,
+   writes `MORNING.md`, and stops safely on time or quota.
+7. The AI can take tasks, keep memory, mail, bus and queue work while the user
+   is away, and never touches secrets, account settings, pairing or remote
+   approval.
+8. Docs match the app; no stale limits, no missing steps, no secrets in logs,
+   mail, bus, tasks, memory or commits.
+
+## Where we are now (done)
+
+| Area | State |
+| --- | --- |
+| Core deck | 4 CLI slots, 3 chats per slot, real PTY, scroll/search/copy, restore session, single instance |
+| Screens | Deck, Fleet, Stats, History, Config, Messages, Prompts, Visual Overview; rail now shows 4 main + MORE |
+| Prompting | Prompt queue, AI assist, templates, compare, rules, budgets, digest, prompt recovery |
+| LAN | Discovery, signed messages, auto-pair, manual pair, trust levels, remote actions with approval, attachments |
+| Zero-cost agent link | Passive mail, shared agent bus, quick prompt from any PC, unread counts |
+| Autonomy | Brain mode, away ticks, night mode (lead agent, restart up to 3x, `MORNING.md`), task list, shared memory |
+| Accounts | Free/paid caps, held logins, any-slot HOLD / USE / SIGN IN, desktop cap helper |
+| History | Unified CLI + Desktop history, search, filters, pins, notes, export, FIND CURRENT CHAT |
+| Quality | 360 unit tests, 15 e2e suites, diagnostics/doctor, backup/reset, CLI update/rollback, installer |
+| Windows | Port layer + Win32 tiler + guardrails in `win-port-on-main`; tested on Windows, not merged |
+
+## Remaining work
+
+### R — Release and integration (must finish first)
+
+- [x] **R1. Merge the Windows port into main (L).** Combine `win-port-on-main`
+  (`53a112f`, `739c4ad`) with main (`89fdb0a` and later) into one linear branch.
+  Keep both sides: `platform.rs`, Win32 tiler, `desk2`, guardrails
+  (`enabled_accounts`, `locked_account`, `account_block_reason`) **and** the
+  count-based any-slot logic (`hold_cli_slot`, `restore_cli_slot`,
+  `pick_slot_to_hold`, `use_cli_slot`). The cap must stay on active count, not
+  on slots 1–2. Files: `src/app.rs`, `src/config.rs`, `src/account_limits.rs`,
+  `src/views_settings.rs`, `src/views_deck.rs`, `src/brain.rs`, `src/night.rs`.
+  Check: `cargo test` on Linux and Windows; `scripts/e2e.sh all`.
+- [x] **R2. CI gates (M).** GitHub Actions on push and PR: Linux
+  `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`,
+  `cargo test`, `scripts/e2e.sh all`; Windows `cargo check` + `cargo test`.
+  Check: a red PR fails; a green PR passes.
+- [x] **R3. Version 1.0.0 and release (M).** Bump `Cargo.toml` to `1.0.0`,
+  update `CHANGELOG.md`, build Linux release tarball with SHA-256, confirm
+  `scripts/install.sh` installs it, tag `v1.0.0` after user OK. Check: install
+  from the tarball on a clean home; `buffdeck --version` prints `1.0.0`.
+- [x] **R4. Docs cleanup (S).** Remove or archive the old `ROADMAP.md` plan,
+  update `README.md` test count and limits, add a docs index, make
+  `docs/NIGHT-LOG.md` reflect real runs. Check: read-through; no stale claims.
+
+### C — Cross-PC reliability
+
+- [x] **C1. LAN e2e for the new link (M).** Extend `scripts/e2e.sh lan` (or add
+  `link`) to cover auto-pair, mail send/read, bus post/read/wait, and Fleet
+  quick prompt between two instances on loopback. Check: `scripts/e2e.sh lan`.
+- [ ] **C2. Real Linux ↔ Windows smoke (M).** On the pair `ASUS-TUF-Z790` ↔
+  `bindles-alienware-aurorar13`: auto-pair, quick prompt both ways, mail, bus,
+  night mode on one PC while the other stays paired. Record pass/fail in
+  `docs/NIGHT-LOG.md` (no secrets or codes). Check: log lines pass.
+- [ ] **C3. Pairing code UI flow (S).** With auto-pair off, show a code on one
+  PC, enter name + code on the other, confirm PAIR enables only for a valid
+  6-digit code and pairs. Check: manual test + screenshot.
+- [x] **C4. Firewall and port check (S).** Confirm the LAN ports (TCP fleet
+  port, UDP 8790) are open on both PCs; keep the allow commands in
+  `docs/CROSS-PC.md` current. Check: Fleet shows paired after a fresh boot.
+
+### A — AI takeover and autonomy
+
+- [ ] **A1. Night mode real smoke test (M).** With a signed-in brain: turn
+  NIGHT MODE on, confirm `systemd-inhibit` runs, the brain chat starts, a tick
+  arrives, `brain idle` wakes after the recheck, a killed brain chat restarts
+  (up to 3x), `MORNING.md` is written, and off/expiry stops the inhibitor.
+  Record in `docs/NIGHT-LOG.md`. Check: log lines pass.
+- [x] **A2. Tasks and memory in the UI (M).** Show the autopilot task list and
+  recent memory notes in a simple card (Deck or a MORE screen) with add /
+  done / reopen, so the user does not need the CLI. Files: `src/views_*.rs`,
+  `src/app.rs`. Check: `cargo test`; screenshot; e2e `autopilot`.
+- [x] **A3. Brain cost and quota guardrails (M).** Stop or pause away/night
+  ticks on repeated quota or limit errors, respect budgets, and show why in
+  the brain dialog. Check: unit test for the stop rule; no tick loop on error.
+- [x] **A4. Morning report surface (S).** When night mode ends and
+  `MORNING.md` exists, show a short summary banner or button on Deck that
+  opens the report. Check: screenshot; unit test for the report path.
+- [x] **A5. Any-slot brain and guardrail merge (S).** After R1, confirm the
+  brain can be any signed-in slot (A1–A4), held/locked slots are refused with
+  a clear message, and night mode auto-picks a usable signed-in agent. Check:
+  `cargo test brain night account_limits`.
+
+### U — UI polish and simplicity
+
+- [x] **U1. Config advanced fold (M).** Keep the top cards (CLI accounts,
+  fleet, machine, theme) open; fold templates, budgets, rules, backup, checkup
+  and shortcuts behind **ADVANCED**. Check: screenshot; settings e2e still
+  finds the controls after opening ADVANCED.
+- [ ] **U2. Narrow-window pass on all screens (M).** Check Fleet, History,
+  Config, Messages, Prompts, Visual at ~320×520 and ~960×700; fix overflow and
+  clipped buttons. Check: screenshots at both sizes.
+- [ ] **U3. Click-driven e2e for key buttons (M).** Add checks for HOLD / USE,
+  NIGHT MODE chip, MORE rail, FIND CURRENT CHAT, and brain dialog buttons
+  (or document why a click cannot be simulated). Check: `scripts/e2e.sh ui`.
+- [x] **U4. First-run flow (S).** A new user sees: install CLI → sign in any
+  slot → start a chat → prompt from Fleet. The GET STARTED checklist should
+  point to the next action only. Check: clean-home run + screenshot.
+- [ ] **U5. Readability pass (S).** Confirm fonts fall back cleanly, contrast
+  passes on all 3 themes, UI scale 90–125% does not clip, motion setting works.
+  Check: screenshots; `cargo test theme scale`.
+
+### Q — Quality and safety
+
+- [x] **Q1. Desktop cap wiring (M).** Wire `desktop_accounts_to_hold` into the
+  tick or document the manual step; confirm free plan never leaves 2 desktop
+  accounts signed in. Check: unit test + real desktop state check.
+- [x] **Q2. Secret and privacy audit (S).** Grep logs, mail, bus, tasks,
+  memory, diagnostics and error toasts for tokens, cookies, credentials and
+  pairing codes; confirm redaction tests cover the new stores. Check:
+  `cargo test checks mail bus autopilot memory`.
+- [x] **Q3. Crash and restart pass (S).** Kill the app mid-turn, restart, and
+  confirm restore offer, dropped-message retry, queue persistence and stale
+  lock handling. Check: `scripts/e2e.sh restart lifecycle`.
+- [ ] **Q4. Startup and scan speed (S).** Measure cold start and first history
+  scan; fix any blocking work on the UI thread. Check: numbers recorded in
+  `docs/NIGHT-LOG.md` or README.
+- [x] **Q5. Test count and coverage (S).** Add tests for any card above that
+  adds logic; update the README test count. Check: `cargo test` green.
+
+## Suggested order
+
+1. **Wave 1 (release path):** R1 → R2 → C1 → Q2. One owner for the merge;
+   other agents stay off `app.rs`, `config.rs`, `views_*`, `account_limits.rs`.
+2. **Wave 2 (AI and UI):** A1, A2, A3, A4, U1, U2, U4 in parallel where files
+   do not overlap.
+3. **Wave 3 (finish):** C2, C3, C4, U3, U5, Q1, Q3, Q4, Q5, then R3 and R4.
+4. **Release:** tag `v1.0.0` and push only after the user says OK.
+
+## Out of scope for 1.0
+
+- macOS build; cloud relay or internet messaging; exact billing or metering;
+  editing Freebuff Desktop threads; split panes; keeping tabs running after
+  BuffDeck exits; a self-updater for BuffDeck itself.
+
+## Rules for every card
+
+- One owner per shared file; post the file scope on the bus topic `agents`.
+- No secrets, tokens, cookies, credentials or pairing codes in messages,
+  notes, logs, tasks, memory or commits.
+- Run the card's check before you mark it done; keep `cargo test` green.
+- Do not push, reset or deploy without the user's OK.
diff --git a/scripts/e2e.sh b/scripts/e2e.sh
index 778b7a1..0a6c367 100755
--- a/scripts/e2e.sh
+++ b/scripts/e2e.sh
@@ -1,7 +1,7 @@
 #!/usr/bin/env bash
 # BuffDeck end-to-end checks.
 #
-# Usage: scripts/e2e.sh [tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|threads|restart|lan|lifecycle|all]   (default: all)
+# Usage: scripts/e2e.sh [tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|narrow|tiny|threads|restart|lan|lifecycle|autonomy|autopilot|link|coord|claims|all]   (default: all)
 #
 # Each suite runs the real debug binary (target/debug/buffdeck) under its own
 # headless sway compositor in a temp dir with a private HOME, BUFFDECK_HOME and
@@ -20,12 +20,23 @@
 #   login    a logged-out tab signs in by itself (auto Enter, browser link, one toast)
 #   project-tools new-project checks (overlap + machine fit), ProjMap launch, send-to-pc via Lan Mouse clipboard
 #   ui       open each screen (incl. MESSAGES), take a grim screenshot, check the app is alive
+#   narrow   open the main screens at 960x700, take a grim screenshot, check sizes
+#   tiny     open key screens at 420x800 (tiled window size), take a grim screenshot, check sizes
 #   threads  follow-ups stay in one thread; timeline; --with-context; @team broadcast
 #   restart  a pending message becomes dropped on restart; retry gets an answer
 #   lan      two instances on loopback: poll, ask both ways, busy pair, cancel,
 #            offline drop and retry
 #   lifecycle single-instance lock, window close shutdown, restore session,
 #            stale lock, and SIGTERM
+#   autonomy passive mail round trip, shared bus post/read/wait timeout,
+#            signed /pair/auto route present, night status
+#   autopilot shared memory notes add/read/search and autopilot task list
+#            add/list/next claim/done/fail/reopen/rm
+#   link     two paired instances on loopback: LAN mail, shared bus, /pair/auto route
+#   coord    coordinator lease claim/renew/status/release, bus pull with no
+#            peers, signed /bus-pull route present
+#   claims   shared file claims: claim, conflict refused, list, wrong-owner
+#            release refused, owner release, list empty
 #
 # Env: E2E_KEEP=1 keeps the temp work dir even when all suites pass.
 set -u -o pipefail
@@ -144,11 +155,14 @@ ensure_binary() {
   fi
 }
 
-start_sway() { # start_sway <dir>: sets SWAY_PID, SWAY_WD, SWAY_RT
-  local d="$1" i
+start_sway() { # start_sway <dir> [WxH]: sets SWAY_PID, SWAY_WD, SWAY_RT
+  local d="$1" res="${2:-}" i
   mkdir -p "$d/run"
   chmod 700 "$d/run"
   printf 'output * bg #000000 solid_color\n' > "$d/sway.conf"
+  if [ -n "$res" ]; then
+    printf 'output * resolution %s\n' "$res" >> "$d/sway.conf"
+  fi
   XDG_RUNTIME_DIR="$d/run" WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman \
     sway -c "$d/sway.conf" > "$d/sway.log" 2>&1 &
   SWAY_PID=$!
@@ -312,10 +326,11 @@ open(sys.argv[2], "w").write(json.dumps(d))
 PY
 }
 
-check_png() { # check_png <file> <min-bytes>; prints "WxH, N bytes"
-  python3 - "$1" "$2" <<'PY'
+check_png() { # check_png <file> <min-bytes> [min-w] [min-h]; prints "WxH, N bytes"
+  python3 - "$1" "$2" "${3:-640}" "${4:-480}" <<'PY'
 import struct, sys
 path, min_bytes = sys.argv[1], int(sys.argv[2])
+min_w, min_h = int(sys.argv[3]), int(sys.argv[4])
 try:
     data = open(path, "rb").read()
 except OSError as e:
@@ -325,7 +340,7 @@ if data[:8] != b"\x89PNG\r\n\x1a\n":
 if len(data) < 24:
     sys.exit("PNG is truncated")
 w, h = struct.unpack(">II", data[16:24])
-if w < 640 or h < 480:
+if w < min_w or h < min_h:
     sys.exit(f"image is too small: {w}x{h}")
 if len(data) < min_bytes:
     sys.exit(f"image is only {len(data)} bytes (a blank screen compresses to about 1 KB)")
@@ -583,20 +598,18 @@ suite_chats() {
     return 1
   fi
 
-  # 2. All 4 account primaries busy: open-folder fills the extra chat tabs,
-  #    2 per account, then fails cleanly when the 12-chat pool is full.
+  # 2. Both on accounts busy: open-folder fills the extra chat tabs, 2 per
+  #    account, then fails cleanly when the 6-chat pool is full (2 on accounts
+  #    x 3 chats; accounts 3 and 4 are off by default under the guardrails).
   local D2="$D/full"
   mkdir -p "$D2/work"
   start_sway "$D2" || return 1
   seed_login "$D2/home" "$D2/cfg" "alpha"
-  mkdir -p "$D2/cfg/profiles/account-3/freebuff" "$D2/cfg/profiles/account-4/freebuff"
-  printf '{"email":"alpha-3@e2e.test"}\n' > "$D2/cfg/profiles/account-3/freebuff/credentials.json"
-  printf '{"email":"alpha-4@e2e.test"}\n' > "$D2/cfg/profiles/account-4/freebuff/credentials.json"
   write_settings "$D2/cfg" "{\"machine_name\":\"FULL-PC\",\"last_cwd\":\"$D2/work\",\"share_fleet\":false}"
-  launch_app "$D2/home" "$D2/cfg" "$D2/app.log" BUFFDECK_DEV_START=all "${env_fast[@]}"
+  launch_app "$D2/home" "$D2/cfg" "$D2/app.log" BUFFDECK_DEV_START=both "${env_fast[@]}"
   wait_ctl "$D2/cfg" 12 || { fail "app did not start (full pool): $(head -c 300 "$D2/app.log" 2>/dev/null | tr '\n' ' ')"; return 1; }
   local s
-  for s in 1 2 3 4; do
+  for s in 1 2; do
     if ! wait_in_list 20 "$D2/home" "$D2/cfg" -E "^  FULL-PC/a${s}  .*\[(idle|working)\]"; then
       dump_list "$D2/home" "$D2/cfg"
       fail "a$s primary chat did not become live"
@@ -604,7 +617,7 @@ suite_chats() {
     fi
   done
   local k folder
-  for k in 1 2 3 4 5 6 7 8; do
+  for k in 1 2 3 4; do
     folder="$D2/folder-$k"
     mkdir -p "$folder"
     if ! out="$(msg_cmd "$D2/home" "$D2/cfg" open-folder "$folder" 2>&1)"; then
@@ -612,11 +625,10 @@ suite_chats() {
       return 1
     fi
   done
-  # DEV_START=all leaves a4 active, so active-account-first fills a4's two
-  # extra chats, then a1, a2, a3 in account order.
-  local expect=("a4 chat 2" "a4 chat 3" "a1 chat 2" "a1 chat 3" "a2 chat 2" "a2 chat 3" "a3 chat 2" "a3 chat 3")
+  # DEV_START=both fills a1's two extra chats, then a2's two extra chats.
+  local expect=("a1 chat 2" "a1 chat 3" "a2 chat 2" "a2 chat 3")
   local idx
-  for idx in 0 1 2 3 4 5 6 7; do
+  for idx in 0 1 2 3; do
     k=$((idx + 1))
     folder="$D2/folder-$k"
     if ! wait_log_grep "$D2/app.log" 15 "opened folder $folder in ${expect[$idx]} (open-folder)"; then
@@ -626,16 +638,16 @@ suite_chats() {
   done
   for i in $(seq 1 100); do
     n="$(wc -l < "$D2/cfg/fake-pids" 2>/dev/null | tr -d ' ')"
-    [ "${n:-0}" -ge 12 ] && break
+    [ "${n:-0}" -ge 6 ] && break
     sleep 0.1
   done
-  if [ "${n:-0}" -ne 12 ]; then
-    fail "expected 12 live chats (4 primaries + 8 extra), got ${n:-0}"
+  if [ "${n:-0}" -ne 6 ]; then
+    fail "expected 6 live chats (2 primaries + 4 extra), got ${n:-0}"
     return 1
   fi
-  # Extra chats of a1..a4 use their own account profiles (a1 lives under HOME).
+  # Extra chats of a1 and a2 use their own account profiles (a1 lives under HOME).
   local spec acct proj pdir
-  for spec in "home:.config/manicode:folder-3" "home:.config/manicode:folder-4" "cfg:profiles/account-2/freebuff:folder-5" "cfg:profiles/account-2/freebuff:folder-6" "cfg:profiles/account-3/freebuff:folder-7" "cfg:profiles/account-3/freebuff:folder-8" "cfg:profiles/account-4/freebuff:folder-1" "cfg:profiles/account-4/freebuff:folder-2"; do
+  for spec in "home:.config/manicode:folder-1" "home:.config/manicode:folder-2" "cfg:profiles/account-2/freebuff:folder-3" "cfg:profiles/account-2/freebuff:folder-4"; do
     IFS=: read -r acct pdir proj <<< "$spec"
     if [ "$acct" = "home" ]; then
       pdir="$D2/home/$pdir"
@@ -651,9 +663,9 @@ suite_chats() {
       return 1
     fi
   done
-  mkdir -p "$D2/folder-9"
-  msg_cmd "$D2/home" "$D2/cfg" open-folder "$D2/folder-9" >/dev/null 2>&1 || true
-  if ! wait_log_grep "$D2/app.log" 8 "no free chat tab to open folder $D2/folder-9 (open-folder)"; then
+  mkdir -p "$D2/folder-5"
+  msg_cmd "$D2/home" "$D2/cfg" open-folder "$D2/folder-5" >/dev/null 2>&1 || true
+  if ! wait_log_grep "$D2/app.log" 8 "no free chat tab to open folder $D2/folder-5 (open-folder)"; then
     fail "open-folder with a full chat pool did not fail cleanly"
     return 1
   fi
@@ -672,16 +684,13 @@ suite_brain() {
   mkdir -p "$D/work" "$D/other"
   start_sway "$D" || return 1
   seed_login "$D/home" "$D/cfg" "alpha"
-  mkdir -p "$D/cfg/profiles/account-3/freebuff" "$D/cfg/profiles/account-4/freebuff"
-  printf '{"email":"alpha-3@e2e.test"}\n' > "$D/cfg/profiles/account-3/freebuff/credentials.json"
-  printf '{"email":"alpha-4@e2e.test"}\n' > "$D/cfg/profiles/account-4/freebuff/credentials.json"
   write_settings "$D/cfg" "{\"machine_name\":\"BRAIN-PC\",\"last_cwd\":\"$D/work\",\"share_fleet\":false}"
   local env_fast=(FAKE_FREEBUFF_READY_MS=300 FAKE_FREEBUFF_THINK_MS=150 FAKE_FREEBUFF_SLOW_MS=2000 FAKE_FREEBUFF_TURN_LOG="$D/turns.log")
   local out rc i n before after s
 
-  launch_app "$D/home" "$D/cfg" "$D/app.log" BUFFDECK_DEV_START=all BUFFDECK_BRAIN_TICK_MS=500 "${env_fast[@]}"
+  launch_app "$D/home" "$D/cfg" "$D/app.log" BUFFDECK_DEV_START=both BUFFDECK_BRAIN_TICK_MS=500 "${env_fast[@]}"
   wait_ctl "$D/cfg" 12 || { fail "app did not start: $(head -c 300 "$D/app.log" 2>/dev/null | tr '\n' ' ')"; return 1; }
-  for s in 1 2 3 4; do
+  for s in 1 2; do
     if ! wait_in_list 20 "$D/home" "$D/cfg" -E "^  BRAIN-PC/a${s}  .*\[(idle|working)\]"; then
       dump_list "$D/home" "$D/cfg"
       fail "a$s primary chat did not become live"
@@ -827,8 +836,8 @@ PY
     return 1
   fi
 
-  # 3. The brain tab stays reserved: with a4 active, open-folder fills a4's two
-  #    extra chats, then a1 chat 3, skipping the reserved a1 chat 2.
+  # 3. The brain tab stays reserved: open-folder fills a1 chat 3 (skipping the
+  #    reserved a1 chat 2), then a2's two extra chats.
   local k folder expect
   for k in 1 2 3; do
     folder="$D/other-$k"
@@ -838,9 +847,9 @@ PY
       return 1
     fi
     case "$k" in
-      1) expect="a4 chat 2" ;;
-      2) expect="a4 chat 3" ;;
-      *) expect="a1 chat 3" ;;
+      1) expect="a1 chat 3" ;;
+      2) expect="a2 chat 2" ;;
+      *) expect="a2 chat 3" ;;
     esac
     if ! wait_log_grep "$D/app.log" 15 "opened folder $folder in $expect (open-folder)"; then
       fail "open-folder $k did not land in $expect (reserved brain tab check): $(grep -F 'open-folder' "$D/app.log" | tail -3 | tr '\n' '|')"
@@ -2695,17 +2704,736 @@ PY
   return 0
 }
 
+suite_autonomy() {
+  local D="$WORK/autonomy"
+  mkdir -p "$D/work"
+  start_sway "$D" || return 1
+  seed_login "$D/home" "$D/cfg" "alpha"
+  local P1 P2
+  read -r P1 P2 <<< "$(free_ports)"
+  if [ -z "${P1:-}" ]; then
+    fail "could not pick a free loopback port"
+    return 1
+  fi
+  write_settings "$D/cfg" "{\"machine_name\":\"AUTONOMY-PC\",\"share_fleet\":true,\"fleet_port\":$P1,\"last_cwd\":\"$D/work\"}"
+  local out rc status head i
+
+  launch_app "$D/home" "$D/cfg" "$D/app.log" BUFFDECK_DEV_START=0
+  wait_ctl "$D/cfg" 12 || { fail "app did not start: $(head -c 300 "$D/app.log" 2>/dev/null | tr '\n' ' ')"; return 1; }
+
+  # 1) Mail: send to a local slot, read it with --all, then status shows 0 unread.
+  if ! out="$(msg_cmd "$D/home" "$D/cfg" mail send a2 "e2e mail" 2>&1)"; then
+    fail "mail send failed: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" mail read --all 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "e2e mail"; then
+    fail "mail read --all did not show the sent mail (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" mail status 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "Mail: 0 unread"; then
+    fail "mail status did not show 0 unread after read (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 2) Bus: post, read by topic, status, then wait times out with exit 2.
+  if ! out="$(msg_cmd "$D/home" "$D/cfg" bus post e2e "hello bus" 2>&1)"; then
+    fail "bus post failed: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" bus read --topic e2e 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "hello bus" \
+    || ! printf '%s\n' "$out" | grep -Fq "#e2e"; then
+    fail "bus read --topic e2e did not show the posted event (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  head="$(printf '%s\n' "$out" | sed -n 's/^head seq \([0-9][0-9]*\)$/\1/p' | head -1)"
+  if [ -z "$head" ] || [ "$head" -lt 1 ]; then
+    fail "bus read did not print a head seq: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" bus status 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Eq '^Bus: [1-9][0-9]* events, head seq [1-9][0-9]*$' \
+    || ! printf '%s\n' "$out" | grep -Fq "e2e"; then
+    fail "bus status was wrong (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" bus wait --since "$head" --timeout 1 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 2 ]; then
+    fail "bus wait timeout exited $rc (want 2): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 3) Signed /pair/auto route exists on the fleet server (400, not 404).
+  status=""
+  for i in $(seq 1 40); do
+    out="$(python3 - "$P1" <<'PY'
+import http.client, json, sys
+body = json.dumps({})
+c = http.client.HTTPConnection("127.0.0.1", int(sys.argv[1]), timeout=4)
+try:
+    c.request("POST", "/pair/auto", body=body, headers={"Content-Type": "application/json"})
+    r = c.getresponse()
+    print(r.status, r.read().decode(), sep=" ")
+except OSError as e:
+    print("000", e, sep=" ")
+PY
+)" 2>/dev/null
+    status="${out%% *}"
+    [ "$status" != "000" ] && break
+    sleep 0.15
+  done
+  if [ "$status" != "400" ] || ! printf '%s' "$out" | grep -Fq "bad beacon id"; then
+    fail "POST /pair/auto with empty body gave '$status' (want 400 bad beacon id): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 4) Night status prints a clear on/off line and exits 0.
+  out="$(msg_cmd "$D/home" "$D/cfg" night status 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Eq '^night: (on|off)$'; then
+    fail "night status was wrong (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  return 0
+}
+
+suite_coord() {
+  local D="$WORK/coord"
+  mkdir -p "$D/work"
+  start_sway "$D" || return 1
+  seed_login "$D/home" "$D/cfg" "alpha"
+  local P1 P2
+  read -r P1 P2 <<< "$(free_ports)"
+  if [ -z "${P1:-}" ]; then
+    fail "could not pick a free loopback port"
+    return 1
+  fi
+  write_settings "$D/cfg" "{\"machine_name\":\"COORD-PC\",\"share_fleet\":true,\"fleet_port\":$P1,\"last_cwd\":\"$D/work\"}"
+  local out rc status i
+
+  launch_app "$D/home" "$D/cfg" "$D/app.log" BUFFDECK_DEV_START=0
+  wait_ctl "$D/cfg" 12 || { fail "app did not start: $(head -c 300 "$D/app.log" 2>/dev/null | tr '\n' ' ')"; return 1; }
+
+  # 1) Coordinator starts free.
+  out="$(msg_cmd "$D/home" "$D/cfg" coord status 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "coordinator: free"; then
+    fail "coord status was not free (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 2) Claim prints the owner and until line; status shows the active lease.
+  if ! out="$(msg_cmd "$D/home" "$D/cfg" coord claim --ttl 60 2>&1)"; then
+    fail "coord claim failed: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  if ! printf '%s\n' "$out" | grep -Eq '^coordinator: .+ until [0-9]+s$'; then
+    fail "coord claim output was wrong: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" coord status 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "(active, " \
+    || ! printf '%s\n' "$out" | grep -Fq "s left)"; then
+    fail "coord status after claim was wrong (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 3) Renew succeeds.
+  if ! out="$(msg_cmd "$D/home" "$D/cfg" coord renew --ttl 60 2>&1)"; then
+    fail "coord renew failed: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  if ! printf '%s\n' "$out" | grep -Eq '^coordinator: .+ until [0-9]+s$'; then
+    fail "coord renew output was wrong: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 4) Release frees the lease.
+  out="$(msg_cmd "$D/home" "$D/cfg" coord release 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "coordinator released"; then
+    fail "coord release was wrong (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" coord status 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "coordinator: free"; then
+    fail "coord status after release was not free (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 5) Bus pull with no paired PCs says so and exits 0.
+  out="$(msg_cmd "$D/home" "$D/cfg" bus pull 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "No paired PCs to pull from."; then
+    fail "bus pull with no peers was wrong (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 6) Signed /bus-pull route exists: unsigned POST is refused (403/401), not 404.
+  status=""
+  for i in $(seq 1 40); do
+    out="$(python3 - "$P1" <<'PY'
+import http.client, json, sys
+body = json.dumps({"since": 0})
+c = http.client.HTTPConnection("127.0.0.1", int(sys.argv[1]), timeout=4)
+try:
+    c.request("POST", "/bus-pull", body=body, headers={"Content-Type": "application/json"})
+    r = c.getresponse()
+    print(r.status, r.read().decode(), sep=" ")
+except OSError as e:
+    print("000", e, sep=" ")
+PY
+)" 2>/dev/null
+    status="${out%% *}"
+    [ "$status" != "000" ] && break
+    sleep 0.15
+  done
+  if [ "$status" != "403" ] && [ "$status" != "401" ]; then
+    fail "unsigned POST /bus-pull gave '$status' (want 403 or 401, not 404): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  return 0
+}
+
+suite_claims() {
+  local D="$WORK/claims"
+  mkdir -p "$D/work"
+  start_sway "$D" || return 1
+  seed_login "$D/home" "$D/cfg" "alpha"
+  write_settings "$D/cfg" "{\"machine_name\":\"CLAIMS-PC\",\"last_cwd\":\"$D/work\"}"
+  local out rc
+
+  launch_app "$D/home" "$D/cfg" "$D/app.log" BUFFDECK_DEV_START=0
+  wait_ctl "$D/cfg" 12 || { fail "app did not start: $(head -c 300 "$D/app.log" 2>/dev/null | tr '\n' ' ')"; return 1; }
+
+  # 1) No claims yet.
+  out="$(msg_cmd "$D/home" "$D/cfg" claims 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "No active claims."; then
+    fail "claims was not empty (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 2) Claim a file with a note and a TTL.
+  if ! out="$(msg_cmd "$D/home" "$D/cfg" claim src/demo.rs --note test --ttl 60 --owner pc-a/a1 2>&1)"; then
+    fail "claim failed: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  if ! printf '%s\n' "$out" | grep -Eq '^claimed src/demo\.rs by pc-a/a1 until [0-9]+s$'; then
+    fail "claim output was wrong: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 3) Another owner is refused while the claim is active.
+  out="$(msg_cmd "$D/home" "$D/cfg" claim src/demo.rs --owner pc-b/a2 2>&1)"
+  rc=$?
+  if [ "$rc" -eq 0 ] || ! printf '%s\n' "$out" | grep -Fq "src/demo.rs is claimed by pc-a/a1"; then
+    fail "second claim by another owner was not refused (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 4) List shows the claim with its owner and note.
+  out="$(msg_cmd "$D/home" "$D/cfg" claims 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "src/demo.rs" \
+    || ! printf '%s\n' "$out" | grep -Fq "pc-a/a1" \
+    || ! printf '%s\n' "$out" | grep -Fq "test"; then
+    fail "claims list did not show the claim (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 5) Another owner cannot release it; the holder can.
+  out="$(msg_cmd "$D/home" "$D/cfg" claim release src/demo.rs --owner pc-b/a2 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "claim on src/demo.rs was not held by you"; then
+    fail "wrong-owner release output was wrong (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" claims 2>&1)"
+  if ! printf '%s\n' "$out" | grep -Fq "src/demo.rs"; then
+    fail "claim disappeared after a wrong-owner release: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" claim release src/demo.rs --owner pc-a/a1 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "released src/demo.rs"; then
+    fail "owner release failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" claims 2>&1)"
+  if ! printf '%s\n' "$out" | grep -Fq "No active claims."; then
+    fail "claims list was not empty after release: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  return 0
+}
+
+suite_narrow() {
+  local D="$WORK/narrow"
+  mkdir -p "$D"
+  start_sway "$D" "960x700" || return 1
+  local screen info png main_pid
+  for screen in deck fleet history messages visual settings prompts stats; do
+    local h="$D/$screen-home" c="$D/$screen-cfg" log="$D/$screen.log"
+    mkdir -p "$h" "$c"
+    if [ "$screen" = "prompts" ] || [ "$screen" = "visual" ]; then
+      cat > "$c/prompt_queue.json" <<'JSON'
+{"version":1,"queues":[{"tab":0,"paused":false,"items":[{"id":1,"text":"audit the login flow and list the edge cases"},{"id":2,"text":"write the release notes"}]}]}
+JSON
+      cat > "$c/prompt_queue_recovery.json" <<'JSON'
+{"version":1,"items":[{"text":"polish the README snippets and commit locally","removed_at":1797359354597,"tab":"a1 chat 2","reason":"cleared","batch":2}]}
+JSON
+    fi
+    if [ "$screen" = "messages" ]; then
+      cat > "$c/messages.json" <<'JSON'
+{"log":[{"id":"mseed1","from":"TAB-PC/a1","target":"a2","preview":"first seeded prompt","state":"answered","note":"first seeded answer","at":1700000002000,"auto":true,"text":"first seeded prompt","target_raw":"a2","from_slot":0,"local_origin":true,"thread_id":"tseed-1","broadcast_id":"","created_ms":1700000000000}],"pending":[]}
+JSON
+    fi
+    launch_app "$h" "$c" "$log" BUFFDECK_DEV_NAV="$screen"
+    main_pid="$LAST_PID"
+    if ! wait_ctl "$c" 12; then
+      fail "narrow app did not start on screen $screen: $(head -c 300 "$log" 2>/dev/null | tr '\n' ' ')"
+      return 1
+    fi
+    sleep 1.5
+    if ! kill -0 "$main_pid" 2>/dev/null; then
+      fail "narrow app exited on screen $screen: $(head -c 300 "$log" 2>/dev/null | tr '\n' ' ')"
+      return 1
+    fi
+    png="$D/narrow-$screen.png"
+    if ! take_shot "$png"; then
+      fail "grim failed on narrow screen $screen"
+      return 1
+    fi
+    if ! info="$(check_png "$png" 5000 2>&1)"; then
+      fail "narrow screenshot for $screen is not usable: $info"
+      return 1
+    fi
+    case "$info" in
+      960x700*) ;;
+      *) fail "narrow screenshot for $screen is $info (want 960x700, ...)"; return 1 ;;
+    esac
+    printf '  %-9s %s\n' "$screen" "$info"
+    kill "$main_pid" 2>/dev/null || true
+    for _ in $(seq 1 30); do
+      kill -0 "$main_pid" 2>/dev/null || break
+      sleep 0.05
+    done
+    kill -9 "$main_pid" 2>/dev/null || true
+    wait "$main_pid" 2>/dev/null || true
+  done
+  # CHAT view at 960x700: live fake CLI tab with one sent prompt.
+  local gh="$D/chat-home" gc="$D/chat-cfg" gw="$D/chat-work"
+  mkdir -p "$gh" "$gc" "$gw"
+  seed_login "$gh" "$gc" "alpha"
+  write_settings "$gc" "{\"machine_name\":\"UI-PC\",\"last_cwd\":\"$gw\",\"share_fleet\":false}"
+  launch_app "$gh" "$gc" "$D/chat.log" BUFFDECK_DEV_START=0 BUFFDECK_DEV_NAV=visual FAKE_FREEBUFF_READY_MS=400 BUFFDECK_DEV_VISUAL_CHAT=1 BUFFDECK_DEV_CHAT_TEXT="preview prompt" BUFFDECK_DEV_CHAT_SEND_MS=900
+  main_pid="$LAST_PID"
+  if ! wait_ctl "$gc" 12; then
+    fail "narrow app did not start in CHAT view: $(head -c 300 "$D/chat.log" 2>/dev/null | tr '\n' ' ')"
+    return 1
+  fi
+  sleep 2.2
+  if ! kill -0 "$main_pid" 2>/dev/null; then
+    fail "narrow app exited in CHAT view: $(head -c 300 "$D/chat.log" 2>/dev/null | tr '\n' ' ')"
+    return 1
+  fi
+  png="$D/narrow-chat.png"
+  if ! take_shot "$png"; then
+    fail "grim failed on narrow screen chat"
+    return 1
+  fi
+  if ! info="$(check_png "$png" 5000 2>&1)"; then
+    fail "narrow screenshot for chat is not usable: $info"
+    return 1
+  fi
+  case "$info" in
+    960x700*) ;;
+    *) fail "narrow screenshot for chat is $info (want 960x700, ...)"; return 1 ;;
+  esac
+  printf '  %-9s %s\n' "chat" "$info"
+  kill "$main_pid" 2>/dev/null || true
+  for _ in $(seq 1 30); do
+    kill -0 "$main_pid" 2>/dev/null || break
+    sleep 0.05
+  done
+  kill -9 "$main_pid" 2>/dev/null || true
+  wait "$main_pid" 2>/dev/null || true
+  return 0
+}
+
+suite_tiny() {
+  local D="$WORK/tiny"
+  mkdir -p "$D"
+  start_sway "$D" "420x800" || return 1
+  local screen info png main_pid
+  for screen in deck fleet history messages visual settings prompts stats; do
+    local h="$D/$screen-home" c="$D/$screen-cfg" log="$D/$screen.log"
+    mkdir -p "$h" "$c"
+    if [ "$screen" = "prompts" ] || [ "$screen" = "visual" ]; then
+      cat > "$c/prompt_queue.json" <<'JSON'
+{"version":1,"queues":[{"tab":0,"paused":false,"items":[{"id":1,"text":"audit the login flow and list the edge cases"},{"id":2,"text":"write the release notes"}]}]}
+JSON
+      cat > "$c/prompt_queue_recovery.json" <<'JSON'
+{"version":1,"items":[{"text":"polish the README snippets and commit locally","removed_at":1797359354597,"tab":"a1 chat 2","reason":"cleared","batch":2}]}
+JSON
+    fi
+    if [ "$screen" = "messages" ]; then
+      cat > "$c/messages.json" <<'JSON'
+{"log":[{"id":"mseed1","from":"TAB-PC/a1","target":"a2","preview":"first seeded prompt","state":"answered","note":"first seeded answer","at":1700000002000,"auto":true,"text":"first seeded prompt","target_raw":"a2","from_slot":0,"local_origin":true,"thread_id":"tseed-1","broadcast_id":"","created_ms":1700000000000}],"pending":[]}
+JSON
+    fi
+    launch_app "$h" "$c" "$log" BUFFDECK_DEV_NAV="$screen"
+    main_pid="$LAST_PID"
+    if ! wait_ctl "$c" 12; then
+      fail "tiny app did not start on screen $screen: $(head -c 300 "$log" 2>/dev/null | tr '\n' ' ')"
+      return 1
+    fi
+    sleep 1.5
+    if ! kill -0 "$main_pid" 2>/dev/null; then
+      fail "tiny app exited on screen $screen: $(head -c 300 "$log" 2>/dev/null | tr '\n' ' ')"
+      return 1
+    fi
+    png="$D/tiny-$screen.png"
+    if ! take_shot "$png"; then
+      fail "grim failed on tiny screen $screen"
+      return 1
+    fi
+    if ! info="$(check_png "$png" 5000 420 800 2>&1)"; then
+      fail "tiny screenshot for $screen is not usable: $info"
+      return 1
+    fi
+    case "$info" in
+      420x800*) ;;
+      *) fail "tiny screenshot for $screen is $info (want 420x800, ...)"; return 1 ;;
+    esac
+    printf '  %-9s %s\n' "$screen" "$info"
+    kill "$main_pid" 2>/dev/null || true
+    for _ in $(seq 1 30); do
+      kill -0 "$main_pid" 2>/dev/null || break
+      sleep 0.05
+    done
+    kill -9 "$main_pid" 2>/dev/null || true
+    wait "$main_pid" 2>/dev/null || true
+  done
+  return 0
+}
+
+suite_link() {
+  local D="$WORK/link"
+  mkdir -p "$D/a/work" "$D/b/work"
+  start_sway "$D" || return 1
+  local P1 P2
+  read -r P1 P2 <<< "$(free_ports)"
+  if [ -z "${P1:-}" ] || [ -z "${P2:-}" ]; then
+    fail "could not pick two free loopback ports"
+    return 1
+  fi
+  seed_login "$D/a/home" "$D/a/cfg" "alpha"
+  seed_login "$D/b/home" "$D/b/cfg" "beta"
+  write_settings "$D/a/cfg" "{\"machine_name\":\"LINK-A\",\"share_fleet\":true,\"fleet_port\":$P1,\"peers\":[\"127.0.0.1:$P2\"],\"last_cwd\":\"$D/a/work\"}"
+  write_settings "$D/b/cfg" "{\"machine_name\":\"LINK-B\",\"share_fleet\":true,\"fleet_port\":$P2,\"peers\":[\"127.0.0.1:$P1\"],\"last_cwd\":\"$D/b/work\"}"
+  launch_app "$D/a/home" "$D/a/cfg" "$D/a/app.log" BUFFDECK_DEV_START=0
+  launch_app "$D/b/home" "$D/b/cfg" "$D/b/app.log" BUFFDECK_DEV_START=0
+  wait_ctl "$D/a/cfg" 12 || { fail "instance A did not start"; return 1; }
+  wait_ctl "$D/b/cfg" 12 || { fail "instance B did not start"; return 1; }
+  if ! wait_in_list 15 "$D/a/home" "$D/a/cfg" -E '^  LINK-B/a1  .*\[(idle|working)\]'; then
+    dump_list "$D/a/home" "$D/a/cfg"
+    fail "LINK-A does not see LINK-B/a1 online"
+    return 1
+  fi
+  local out rc pcode
+  out="$(msg_cmd "$D/a/home" "$D/a/cfg" pair-show 2>&1)"
+  pcode="$(printf '%s\n' "$out" | sed -n 's/^pairing code: //p' | head -1)"
+  if [ -z "$pcode" ]; then
+    fail "pair-show gave no code: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/b/home" "$D/b/cfg" pair LINK-A "$pcode" 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "paired with LINK-A"; then
+    fail "pair LINK-A failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  # 1) Mail crosses the LAN: A sends to LINK-B/a1, B reads it.
+  out="$(msg_cmd "$D/a/home" "$D/a/cfg" mail send LINK-B/a1 "link mail" 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ]; then
+    fail "mail send to LINK-B/a1 failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  if ! out="$(msg_cmd "$D/b/home" "$D/b/cfg" mail read --all --peek 2>&1)" \
+    || ! printf '%s\n' "$out" | grep -Fq "link mail"; then
+    fail "LINK-B did not receive the LAN mail: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  # 2) Bus crosses the LAN: A posts, B reads and waits.
+  out="$(msg_cmd "$D/a/home" "$D/a/cfg" bus post link "hello link" 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ]; then
+    fail "bus post failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  if ! out="$(msg_cmd "$D/b/home" "$D/b/cfg" bus read --topic link 2>&1)" \
+    || ! printf '%s\n' "$out" | grep -Fq "hello link"; then
+    fail "LINK-B did not see the LAN bus event: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  local head
+  head="$(printf '%s\n' "$out" | sed -n 's/^head seq \([0-9][0-9]*\)$/\1/p' | head -1)"
+  out="$(msg_cmd "$D/b/home" "$D/b/cfg" bus wait --since "${head:-1}" --timeout 1 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 2 ]; then
+    fail "bus wait timeout exited $rc (want 2): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  # 3) Auto-pair route exists on the fleet server (400, not 404).
+  local status=""
+  for i in $(seq 1 40); do
+    out="$(python3 - "$P1" <<'PY'
+import http.client, json, sys
+body = json.dumps({})
+c = http.client.HTTPConnection("127.0.0.1", int(sys.argv[1]), timeout=4)
+try:
+    c.request("POST", "/pair/auto", body=body, headers={"Content-Type": "application/json"})
+    r = c.getresponse()
+    print(r.status, r.read().decode(), sep=" ")
+except OSError as e:
+    print("000", e, sep=" ")
+PY
+)" 2>/dev/null
+    status="${out%% *}"
+    [ "$status" != "000" ] && break
+    sleep 0.15
+  done
+  if [ "$status" != "400" ] || ! printf '%s' "$out" | grep -Fq "bad beacon id"; then
+    fail "POST /pair/auto gave '$status' (want 400 bad beacon id): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  return 0
+}
+
+suite_autopilot() {
+  local D="$WORK/autopilot"
+  mkdir -p "$D/work"
+  start_sway "$D" || return 1
+  seed_login "$D/home" "$D/cfg" "alpha"
+  local P1 P2
+  read -r P1 P2 <<< "$(free_ports)"
+  if [ -z "${P1:-}" ]; then
+    fail "could not pick a free loopback port"
+    return 1
+  fi
+  write_settings "$D/cfg" "{\"machine_name\":\"AUTOPILOT-PC\",\"share_fleet\":true,\"fleet_port\":$P1,\"last_cwd\":\"$D/work\"}"
+  local out rc id id2
+
+  launch_app "$D/home" "$D/cfg" "$D/app.log" BUFFDECK_DEV_START=0
+  wait_ctl "$D/cfg" 12 || { fail "app did not start: $(head -c 300 "$D/app.log" 2>/dev/null | tr '\n' ' ')"; return 1; }
+
+  # 1) Memory: add a note, read it by project, search it, and check another project is empty.
+  out="$(msg_cmd "$D/home" "$D/cfg" memory add decision "e2e memory note" --project e2e 2>&1)"
+  rc=$?
+  id="$(printf '%s\n' "$out" | sed -n 's/^memory saved \([^ ]*\) (.*$/\1/p' | head -1)"
+  if [ "$rc" -ne 0 ] || [ -z "$id" ] \
+    || ! printf '%s\n' "$out" | grep -Eq '^memory saved [^ ]+ \(decision\)$'; then
+    fail "memory add failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" memory read --project e2e 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "e2e memory note" \
+    || ! printf '%s\n' "$out" | grep -Fq "[$id] decision e2e:"; then
+    fail "memory read --project e2e did not show the note (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" memory search memory --project e2e 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "e2e memory note"; then
+    fail "memory search memory did not find the note (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" memory read --project other 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || printf '%s\n' "$out" | grep -Fq "e2e memory note"; then
+    fail "memory read --project other leaked the e2e note (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 2) Tasks: add, list pending, next claims for a logged-in account, done.
+  out="$(msg_cmd "$D/home" "$D/cfg" task add "e2e task one" --detail "first" --project e2e 2>&1)"
+  rc=$?
+  id="$(printf '%s\n' "$out" | sed -n 's/^task added \([^ ]*\): .*$/\1/p' | head -1)"
+  if [ "$rc" -ne 0 ] || [ -z "$id" ] || ! printf '%s\n' "$out" | grep -Fq "e2e task one"; then
+    fail "task add failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task list --project e2e 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "[$id] pending - e2e: e2e task one"; then
+    fail "task list did not show the pending task (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task next 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Eq "^claimed $id for a[1-4]: e2e task one$"; then
+    fail "task next did not claim the task for a logged-in account (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task done "$id" "e2e done" 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fxq "task $id done"; then
+    fail "task done failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  # Closing a task records the outcome in shared memory on its own.
+  out="$(msg_cmd "$D/home" "$D/cfg" memory read --project e2e 2>&1)"
+  if ! printf '%s\n' "$out" | grep -Fq "task $id done: e2e task one" \
+    || ! printf '%s\n' "$out" | grep -Fq "e2e done"; then
+    fail "task done did not write a memory note: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task list --status done --project e2e 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "[$id] done" \
+    || ! printf '%s\n' "$out" | grep -Fq "e2e task one"; then
+    fail "task list --status done did not show the task (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 3) Second task: fail, reopen, remove; then no pending tasks left.
+  out="$(msg_cmd "$D/home" "$D/cfg" task add "e2e task two" --project e2e 2>&1)"
+  rc=$?
+  id2="$(printf '%s\n' "$out" | sed -n 's/^task added \([^ ]*\): .*$/\1/p' | head -1)"
+  if [ "$rc" -ne 0 ] || [ -z "$id2" ]; then
+    fail "second task add failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task fail "$id2" "e2e fail" 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fxq "task $id2 fail"; then
+    fail "task fail failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task list --status failed --project e2e 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "[$id2] failed"; then
+    fail "task list --status failed did not show the task (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task reopen "$id2" 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fxq "task reopened $id2"; then
+    fail "task reopen failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task list --status pending --project e2e 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fq "[$id2] pending"; then
+    fail "task reopen did not return the task to pending (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task rm "$id2" 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fxq "task removed $id2"; then
+    fail "task rm failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task list --project e2e 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || printf '%s\n' "$out" | grep -Fq "[$id2]"; then
+    fail "task rm left the removed task in the list (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task next 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fxq "No pending tasks."; then
+    fail "task next with no pending tasks was wrong (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+
+  # 4) Priority + dispatch: high goes first, dispatch claims and sends it to an idle account.
+  out="$(msg_cmd "$D/home" "$D/cfg" task add "e2e low" --priority low --project e2e 2>&1)"
+  id="$(printf '%s\n' "$out" | sed -n 's/^task added \([^ ]*\): .*$/\1/p' | head -1)"
+  out="$(msg_cmd "$D/home" "$D/cfg" task add "e2e high" --priority high --project e2e 2>&1)"
+  id2="$(printf '%s\n' "$out" | sed -n 's/^task added \([^ ]*\): .*$/\1/p' | head -1)"
+  if [ -z "$id" ] || [ -z "$id2" ]; then
+    fail "priority task add failed: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task list --status pending --project e2e 2>&1)"
+  if ! printf '%s\n' "$out" | grep -Fq "[$id2] pending [high]"; then
+    fail "task list did not show the high priority marker: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task dispatch 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Eq "^dispatched $id2 to a[1-4]: e2e high$"; then
+    fail "task dispatch did not send the high task first (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" task list --status claimed --project e2e 2>&1)"
+  if ! printf '%s\n' "$out" | grep -Fq "[$id2] claimed [high]"; then
+    fail "dispatched task was not claimed: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  msg_cmd "$D/home" "$D/cfg" task done "$id2" "e2e dispatched" >/dev/null 2>&1
+  msg_cmd "$D/home" "$D/cfg" task rm "$id" >/dev/null 2>&1
+
+  # 5) Night schedule and auto-dispatch toggle through the brain command queue.
+  out="$(msg_cmd "$D/home" "$D/cfg" night schedule 23:00 07:00 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fxq "night schedule: 23:00 → 07:00"; then
+    fail "night schedule failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  sleep 0.5
+  out="$(msg_cmd "$D/home" "$D/cfg" night status 2>&1)"
+  if ! printf '%s\n' "$out" | grep -Fq "schedule: 23:00 → 07:00"; then
+    fail "night status did not show the schedule: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" night schedule off 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ] || ! printf '%s\n' "$out" | grep -Fxq "night schedule: off"; then
+    fail "night schedule off failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  out="$(msg_cmd "$D/home" "$D/cfg" brain auto-dispatch off 2>&1)"
+  rc=$?
+  if [ "$rc" -ne 0 ]; then
+    fail "brain auto-dispatch off failed (exit $rc): $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  sleep 0.5
+  out="$(msg_cmd "$D/home" "$D/cfg" brain status 2>&1)"
+  if ! printf '%s\n' "$out" | grep -Fq "auto-dispatch: off"; then
+    fail "brain status did not show auto-dispatch off: $(printf '%s' "$out" | head -c 200)"
+    return 1
+  fi
+  msg_cmd "$D/home" "$D/cfg" brain auto-dispatch on >/dev/null 2>&1
+  return 0
+}
+
 # ------------------------------------------------------------------ main
 
 SUITE="${1:-all}"
 case "$SUITE" in
-  tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|threads|restart|lan|lifecycle|all) ;;
+  tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|narrow|tiny|threads|restart|lan|lifecycle|autonomy|autopilot|link|coord|claims|all) ;;
   -h|--help|help)
-    sed -n '2,26p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
+    sed -n '2,40p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
     exit 0
     ;;
   *)
-    echo "e2e: unknown suite '$SUITE' (use tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|threads|restart|lan|lifecycle|all)" >&2
+    echo "e2e: unknown suite '$SUITE' (use tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|narrow|tiny|threads|restart|lan|lifecycle|autonomy|autopilot|link|coord|claims|all)" >&2
     exit 2
     ;;
 esac
@@ -2734,7 +3462,7 @@ run_suite() {
 
 T_START=$(now_ms)
 if [ "$SUITE" = "all" ]; then
-  for s in tabs open-folder chats brain queue login new-project project-tools ui threads restart lan lifecycle; do
+  for s in tabs open-folder chats brain queue login new-project project-tools ui narrow tiny threads restart lan lifecycle autonomy autopilot link coord claims; do
     run_suite "$s"
   done
 else
diff --git a/scripts/install.sh b/scripts/install.sh
index 78e5413..64056ac 100755
--- a/scripts/install.sh
+++ b/scripts/install.sh
@@ -11,7 +11,7 @@ Install BuffDeck for the current user.
 
 Options:
   --prefix DIR   Install under DIR (default: $HOME/.local).
-                 Files go to DIR/bin and DIR/share.
+                 Files go to DIR/bin and DIR/share (docs in share/doc/buffdeck).
   --binary PATH  Use this BuffDeck binary. By default install.sh looks for
                  ./buffdeck next to this script (release tarball), then
                  ../target/release/buffdeck, then ../target/debug/buffdeck.
@@ -138,6 +138,26 @@ put 0755 "$BIN_SRC" "$BIN_DIR/buffdeck"
 put 0644 "$DESKTOP_SRC" "$APPS_DIR/buffdeck.desktop"
 put 0644 "$ICON_SRC" "$ICON_DIR/buffdeck.svg"
 
+# Docs (night mode, cross-PC, account guardrails) when present next to the
+# script or in ../docs. The binary also embeds the night task list, so a
+# missing docs folder is not fatal.
+DOC_DIR="$PREFIX/share/doc/buffdeck"
+if [ -d "$SCRIPT_DIR/docs" ]; then
+    DOCS_SRC="$SCRIPT_DIR/docs"
+elif [ -d "$SCRIPT_DIR/../docs" ]; then
+    DOCS_SRC="$SCRIPT_DIR/../docs"
+else
+    DOCS_SRC=""
+fi
+if [ -n "$DOCS_SRC" ]; then
+    mkdir -p "$DOC_DIR"
+    for doc in NIGHT-MODE.md NIGHT-TASKS.md CROSS-PC.md ACCOUNT-GUARDRAILS.md; do
+        if [ -f "$DOCS_SRC/$doc" ]; then
+            put 0644 "$DOCS_SRC/$doc" "$DOC_DIR/$doc"
+        fi
+    done
+fi
+
 # buffdeck-msg wrapper: finds buffdeck through BUFFDECK_BIN or PATH.
 WRAPPER="$BIN_DIR/buffdeck-msg"
 TMP_WRAPPER="$BIN_DIR/.buffdeck-msg.tmp.$$"
@@ -179,6 +199,9 @@ echo "  binary   $BIN_DIR/buffdeck"
 echo "  helper   $WRAPPER"
 echo "  desktop  $APPS_DIR/buffdeck.desktop"
 echo "  icon     $ICON_DIR/buffdeck.svg"
+if [ -n "$DOCS_SRC" ]; then
+    echo "  docs     $DOC_DIR"
+fi
 case ":${PATH:-}:" in
     *":$BIN_DIR:"*) echo "Run 'buffdeck' or open BuffDeck from your app menu." ;;
     *) echo "Next: add $BIN_DIR to your PATH, then run 'buffdeck' or open BuffDeck from your app menu." ;;
diff --git a/src/account_limits.rs b/src/account_limits.rs
index 5704f1f..33dfd1b 100644
--- a/src/account_limits.rs
+++ b/src/account_limits.rs
@@ -146,14 +146,37 @@ fn move_file(src: &Path, dst: &Path) -> bool {
 /// - With a paid opt-in (`limits.cli > FREE_CLI_LIMIT`), held logins move back.
 /// - When more CLI accounts are signed in than allowed, extra logins are
 ///   signed out and held. Live slots are kept first, then the lowest slots.
+#[cfg_attr(not(test), allow(dead_code))]
 pub fn enforce_cli_in(
     home: &Path,
     deck_home: &Path,
     limits: LoginLimits,
     live_slots: &[bool],
+) -> EnforceResult {
+    enforce_cli_in_on(home, deck_home, limits, live_slots, None)
+}
+
+/// Same as `enforce_cli_in`, with the account guardrails from `on_slots`
+/// (`enabled_accounts`). When `on_slots` is `Some`:
+///
+/// - An account that is on gets its held login back (the user opted in; at
+///   most `MAX_ENABLED_ACCOUNTS` accounts are on, which fits the free cap).
+/// - An account that is off is signed out and held first, even under the cap.
+/// - Remaining over-cap logins are held: live slots first, then lowest slot.
+pub fn enforce_cli_in_on(
+    home: &Path,
+    deck_home: &Path,
+    limits: LoginLimits,
+    live_slots: &[bool],
+    on_slots: Option<&[bool; MAX_PROFILES]>,
 ) -> EnforceResult {
     let cap = limits.cli.clamp(1, MAX_PROFILES);
     let mut res = EnforceResult::default();
+    let is_on = |slot: usize| {
+        on_slots
+            .map(|on| on.get(slot).copied().unwrap_or(true))
+            .unwrap_or(true)
+    };
 
     // A fresh login replaces an old held copy.
     for slot in 0..MAX_PROFILES {
@@ -164,9 +187,9 @@ pub fn enforce_cli_in(
         }
     }
 
-    // Only the paid opt-in brings held logins back automatically.
-    if cap > FREE_CLI_LIMIT {
-        for slot in 0..MAX_PROFILES {
+    // Held logins come back under a paid opt-in, or for an account that is on.
+    for slot in 0..MAX_PROFILES {
+        if cap > FREE_CLI_LIMIT || (on_slots.is_some() && is_on(slot)) {
             let cred = credentials_path(home, deck_home, slot);
             let held = held_path(deck_home, slot);
             if !cred.is_file() && held.is_file() && move_file(&held, &cred) {
@@ -175,25 +198,29 @@ pub fn enforce_cli_in(
         }
     }
 
-    let mut signed: Vec<usize> = (0..MAX_PROFILES)
+    let signed: Vec<usize> = (0..MAX_PROFILES)
         .filter(|slot| credentials_path(home, deck_home, *slot).is_file())
         .collect();
-    if signed.len() > cap {
+    let mut hold: Vec<usize> = Vec::new();
+    let mut keep: Vec<usize> = Vec::new();
+    for slot in signed {
+        if is_on(slot) {
+            keep.push(slot);
+        } else {
+            hold.push(slot);
+        }
+    }
+    if keep.len() > cap {
         // Keep live slots first, then the lowest slot numbers.
-        signed.sort_by_key(|slot| {
-            (
-                !live_slots.get(*slot).copied().unwrap_or(false),
-                *slot,
-            )
-        });
-        let mut hold = signed.split_off(cap);
-        hold.sort_unstable();
-        for slot in hold {
-            let cred = credentials_path(home, deck_home, slot);
-            let held = held_path(deck_home, slot);
-            if move_file(&cred, &held) {
-                res.held.push(slot);
-            }
+        keep.sort_by_key(|slot| (!live_slots.get(*slot).copied().unwrap_or(false), *slot));
+        hold.extend(keep.split_off(cap));
+    }
+    hold.sort_unstable();
+    for slot in hold {
+        let cred = credentials_path(home, deck_home, slot);
+        let held = held_path(deck_home, slot);
+        if move_file(&cred, &held) {
+            res.held.push(slot);
         }
     }
     res
@@ -201,18 +228,23 @@ pub fn enforce_cli_in(
 
 /// Apply the CLI cap to the real profiles on this PC.
 pub fn enforce_cli(settings: &Settings, live_slots: &[bool]) -> EnforceResult {
-    enforce_cli_in(
+    enforce_cli_in_on(
         &config::home_dir(),
         &config::buffdeck_home(),
         effective_limits(settings),
         live_slots,
+        Some(&settings.enabled_accounts),
     )
 }
 
 /// Number of CLI profiles with a signed-in login file.
 pub fn signed_in_cli_count() -> usize {
     (0..MAX_PROFILES)
-        .filter(|slot| config::profile_config_dir(*slot).join("credentials.json").is_file())
+        .filter(|slot| {
+            config::profile_config_dir(*slot)
+                .join("credentials.json")
+                .is_file()
+        })
         .count()
 }
 
@@ -247,6 +279,118 @@ pub fn desktop_signed_in() -> usize {
     desktop_signed_in_in(&crate::desktop::desktop_home())
 }
 
+/// Pick the signed-in desktop profiles that must be signed out to stay within
+/// the desktop cap. The active profile and pinned profiles are never picked.
+/// Matching ignores ASCII case and surrounding space. Names are returned in
+/// their first-seen input order, without duplicates.
+#[allow(dead_code)] // pure helper; the app tick wiring for desktop sign-out is still pending
+pub fn desktop_accounts_to_hold(
+    limits: LoginLimits,
+    signed_in: &[String],
+    active: Option<&str>,
+    pinned: &[String],
+) -> Vec<String> {
+    let norm = |s: &str| s.trim().to_ascii_lowercase();
+    let mut seen: Vec<String> = Vec::new();
+    let mut names: Vec<String> = Vec::new();
+    for raw in signed_in {
+        let n = norm(raw);
+        if n.is_empty() || seen.contains(&n) {
+            continue;
+        }
+        seen.push(n);
+        names.push(raw.trim().to_string());
+    }
+    let active_n = active.map(norm);
+    let pinned_n: Vec<String> = pinned.iter().map(|p| norm(p)).collect();
+    let is_protected = |raw: &str| -> bool {
+        let n = norm(raw);
+        active_n.as_deref() == Some(n.as_str()) || pinned_n.iter().any(|p| p == &n)
+    };
+    let mut keep: Vec<String> = Vec::new();
+    // Protected accounts (active, then pinned) are always kept.
+    for name in &names {
+        if is_protected(name) && !keep.contains(name) {
+            keep.push(name.clone());
+        }
+    }
+    // Fill the remaining cap with unprotected accounts in input order.
+    let mut room = limits.desktop.saturating_sub(keep.len());
+    for name in &names {
+        if keep.contains(name) {
+            continue;
+        }
+        if room > 0 {
+            keep.push(name.clone());
+            room -= 1;
+        }
+    }
+    names.into_iter().filter(|n| !keep.contains(n)).collect()
+}
+
+/// Signed-in CLI slots (accounts with a credentials file).
+pub fn signed_in_cli_slots_in(home: &Path, deck_home: &Path) -> Vec<usize> {
+    (0..MAX_PROFILES)
+        .filter(|slot| credentials_path(home, deck_home, *slot).is_file())
+        .collect()
+}
+
+/// Signed-in CLI slots on this PC.
+pub fn signed_in_cli_slots() -> Vec<usize> {
+    signed_in_cli_slots_in(&config::home_dir(), &config::buffdeck_home())
+}
+
+/// Move one signed-in slot's login into held-accounts (mode 0600). Any slot
+/// can be held; the cap is on how many are signed in at once.
+pub fn hold_slot_in(home: &Path, deck_home: &Path, slot: usize) -> bool {
+    if slot >= MAX_PROFILES {
+        return false;
+    }
+    let cred = credentials_path(home, deck_home, slot);
+    if !cred.is_file() {
+        return false;
+    }
+    let held = held_path(deck_home, slot);
+    move_file(&cred, &held)
+}
+
+pub fn hold_cli_slot(slot: usize) -> bool {
+    hold_slot_in(&config::home_dir(), &config::buffdeck_home(), slot)
+}
+
+/// Move a held login back into its slot. True when the slot is signed in
+/// afterwards (either it was already signed in, or the held file moved back).
+pub fn restore_slot_in(home: &Path, deck_home: &Path, slot: usize) -> bool {
+    if slot >= MAX_PROFILES {
+        return false;
+    }
+    let cred = credentials_path(home, deck_home, slot);
+    if cred.is_file() {
+        return true;
+    }
+    let held = held_path(deck_home, slot);
+    if !held.is_file() {
+        return false;
+    }
+    move_file(&held, &cred)
+}
+
+pub fn restore_cli_slot(slot: usize) -> bool {
+    restore_slot_in(&config::home_dir(), &config::buffdeck_home(), slot)
+}
+
+/// Pick the signed-in slot to hold so `want` can take its place under the cap.
+/// Returns the lowest signed-in slot other than `want` that has no live chat.
+/// `None` means every signed-in slot is busy (or already `want`).
+pub fn pick_slot_to_hold(signed: &[usize], live: &[bool], want: usize) -> Option<usize> {
+    signed
+        .iter()
+        .copied()
+        .filter(|slot| *slot < MAX_PROFILES && *slot != want)
+        .filter(|slot| !live.get(*slot).copied().unwrap_or(false))
+        .min()
+}
+
 /// Short "a3, a4" label for slot lists.
 pub fn slot_list(slots: &[usize]) -> String {
     slots
@@ -428,7 +572,10 @@ mod tests {
         }
         // Even with more_accounts on, no paid plan keeps the free caps.
         let free = limits(&settings(true), false);
-        assert_eq!((free.cli, free.desktop), (FREE_CLI_LIMIT, FREE_DESKTOP_LIMIT));
+        assert_eq!(
+            (free.cli, free.desktop),
+            (FREE_CLI_LIMIT, FREE_DESKTOP_LIMIT)
+        );
         let res = enforce_cli_in(&home, &deck, free, &[false; 4]);
         assert!(!res.held.is_empty());
         let signed = signed_in_creds(&home, &deck);
@@ -460,15 +607,27 @@ mod tests {
         unsafe { std::env::remove_var("BUFFDECK_PAID_PLAN") };
         // No flag and no marker file: free plan.
         assert!(!paid_plan_active());
-        assert_eq!(effective_limits(&settings(true)), LoginLimits { cli: 2, desktop: 1 });
+        assert_eq!(
+            effective_limits(&settings(true)),
+            LoginLimits { cli: 2, desktop: 1 }
+        );
         // Marker file `<home>/paid_plan` turns the paid plan on.
         fs::write(deck.join("paid_plan"), "1").unwrap();
         assert!(paid_plan_active());
         let paid = effective_limits(&settings(true));
-        assert_eq!(paid, LoginLimits { cli: PAID_CLI_LIMIT, desktop: PAID_DESKTOP_LIMIT });
+        assert_eq!(
+            paid,
+            LoginLimits {
+                cli: PAID_CLI_LIMIT,
+                desktop: PAID_DESKTOP_LIMIT
+            }
+        );
         assert_eq!((paid.cli, paid.desktop), (4, 2));
         // Without the opt-in, even a paid plan stays at the free caps.
-        assert_eq!(effective_limits(&settings(false)), LoginLimits { cli: 2, desktop: 1 });
+        assert_eq!(
+            effective_limits(&settings(false)),
+            LoginLimits { cli: 2, desktop: 1 }
+        );
         // The env flag also turns the paid plan on.
         let _ = fs::remove_file(deck.join("paid_plan"));
         assert!(!paid_plan_active());
@@ -493,6 +652,153 @@ mod tests {
         let _ = fs::remove_dir_all(&base);
     }
 
+    #[test]
+    fn desktop_accounts_to_hold_keeps_active_and_pinned() {
+        let free = LoginLimits { cli: 2, desktop: 1 };
+        let three = vec![
+            "one@test".to_string(),
+            "two@test".to_string(),
+            "three@test".to_string(),
+        ];
+        // Free cap of 1: active stays signed in, the other two are held.
+        let hold = desktop_accounts_to_hold(free, &three, Some("TWO@test"), &[]);
+        assert_eq!(hold, vec!["one@test", "three@test"]);
+        // No active profile: keep the first signed-in account.
+        let hold = desktop_accounts_to_hold(free, &three, None, &[]);
+        assert_eq!(hold, vec!["two@test", "three@test"]);
+        // Active is never held; a pinned account is never held either, so the
+        // cap is exceeded only by protected accounts.
+        let hold =
+            desktop_accounts_to_hold(free, &three, Some("two@test"), &["three@test".to_string()]);
+        assert_eq!(hold, vec!["one@test"]);
+        assert!(!hold.iter().any(|n| n.eq_ignore_ascii_case("two@test")));
+        assert!(!hold.iter().any(|n| n.eq_ignore_ascii_case("three@test")));
+        // A pinned account fills the free cap when nothing is active.
+        let hold = desktop_accounts_to_hold(free, &three, None, &["three@test".to_string()]);
+        assert_eq!(hold, vec!["one@test", "two@test"]);
+        // Duplicates and case variants count once.
+        let dup = vec![
+            "one@test".to_string(),
+            " ONE@test ".to_string(),
+            "two@test".to_string(),
+        ];
+        let hold = desktop_accounts_to_hold(free, &dup, Some("one@test"), &[]);
+        assert_eq!(hold, vec!["two@test"]);
+        // Under the cap nothing is held.
+        assert!(desktop_accounts_to_hold(free, &three[..1], Some("one@test"), &[]).is_empty());
+    }
+
+    #[test]
+    fn paid_desktop_cap_allows_two_signed_in() {
+        let paid = LoginLimits { cli: 4, desktop: 2 };
+        let four = vec![
+            "one@test".to_string(),
+            "two@test".to_string(),
+            "three@test".to_string(),
+            "four@test".to_string(),
+        ];
+        let hold = desktop_accounts_to_hold(paid, &four, Some("one@test"), &[]);
+        assert_eq!(hold, vec!["three@test", "four@test"]);
+        // Two signed-in accounts fit the paid cap; nothing is held.
+        assert!(desktop_accounts_to_hold(paid, &four[..2], Some("one@test"), &[]).is_empty());
+        // A pinned account is protected under the paid cap too.
+        let hold = desktop_accounts_to_hold(paid, &four, None, &["four@test".to_string()]);
+        assert_eq!(hold, vec!["two@test", "three@test"]);
+        assert!(!hold.contains(&"four@test".to_string()));
+    }
+
+    #[test]
+    fn any_slot_can_swap_in_under_the_free_cap() {
+        let base = std::env::temp_dir().join(format!("bd_limits_any_{}", std::process::id()));
+        let _ = fs::remove_dir_all(&base);
+        let home = base.join("home");
+        let deck = base.join("deck");
+        // A1 and A2 are signed in; A3's login is held from an earlier swap.
+        write_creds(&home, &deck, 0);
+        write_creds(&home, &deck, 1);
+        let held3 = held_path(&deck, 2);
+        fs::create_dir_all(held3.parent().unwrap()).unwrap();
+        fs::write(&held3, "{\"email\":\"a3@test\"}").unwrap();
+        assert_eq!(signed_in_cli_slots_in(&home, &deck), vec![0, 1]);
+        // Choose A3: A1 is the lowest idle signed-in slot, so A1 is held.
+        let signed = signed_in_cli_slots_in(&home, &deck);
+        let victim = pick_slot_to_hold(&signed, &[false; 4], 2);
+        assert_eq!(victim, Some(0));
+        assert!(hold_slot_in(&home, &deck, 0));
+        assert!(!credentials_path(&home, &deck, 0).is_file());
+        assert!(held_path(&deck, 0).is_file());
+        // A3's held login comes back; the active pair is now A2 + A3.
+        assert!(restore_slot_in(&home, &deck, 2));
+        assert!(!held3.is_file());
+        assert_eq!(signed_in_cli_slots_in(&home, &deck), vec![1, 2]);
+        // A busy (live) slot is not picked while an idle slot exists.
+        assert_eq!(
+            pick_slot_to_hold(&[1, 2], &[false, true, false, false], 3),
+            Some(2)
+        );
+        // Both signed-in slots busy: refuse.
+        assert_eq!(
+            pick_slot_to_hold(&[1, 2], &[false, true, true, false], 3),
+            None
+        );
+        // A4 can be chosen too; A2 is the lowest idle slot.
+        assert_eq!(
+            pick_slot_to_hold(&[1, 2], &[false, false, false, false], 3),
+            Some(1)
+        );
+        let _ = fs::remove_dir_all(&base);
+    }
+
+    #[test]
+    fn guardrails_hold_off_accounts_and_restore_on_accounts() {
+        let base = std::env::temp_dir().join(format!("bd_limits_guard_{}", std::process::id()));
+        let _ = fs::remove_dir_all(&base);
+        let home = base.join("home");
+        let deck = base.join("deck");
+        for slot in 0..4 {
+            write_creds(&home, &deck, slot);
+        }
+        let free = LoginLimits { cli: 2, desktop: 1 };
+        // a1 off, a4 off: off accounts are held even under the cap; a2 and a3 keep their logins.
+        let res = enforce_cli_in_on(
+            &home,
+            &deck,
+            free,
+            &[false; 4],
+            Some(&[false, true, true, false]),
+        );
+        assert_eq!(res.held, vec![0, 3]);
+        assert!(res.restored.is_empty());
+        assert!(!credentials_path(&home, &deck, 0).is_file());
+        assert!(credentials_path(&home, &deck, 1).is_file());
+        assert!(credentials_path(&home, &deck, 2).is_file());
+        assert!(!credentials_path(&home, &deck, 3).is_file());
+        // Turn a1 back on and a3 off: a1's held login is restored, a3 is held.
+        let res = enforce_cli_in_on(
+            &home,
+            &deck,
+            free,
+            &[false; 4],
+            Some(&[true, true, false, false]),
+        );
+        assert_eq!(res.restored, vec![0]);
+        assert_eq!(res.held, vec![2]);
+        assert!(credentials_path(&home, &deck, 0).is_file());
+        assert!(credentials_path(&home, &deck, 1).is_file());
+        assert!(!credentials_path(&home, &deck, 2).is_file());
+        assert!(!credentials_path(&home, &deck, 3).is_file());
+        // A second run changes nothing.
+        let again = enforce_cli_in_on(
+            &home,
+            &deck,
+            free,
+            &[false; 4],
+            Some(&[true, true, false, false]),
+        );
+        assert_eq!(again, EnforceResult::default());
+        let _ = fs::remove_dir_all(&base);
+    }
+
     #[test]
     fn desktop_signed_in_counts_distinct_emails() {
         let base = std::env::temp_dir().join(format!("bd_limits_desk_{}", std::process::id()));
diff --git a/src/app.rs b/src/app.rs
index a9b15f7..4cd5a0f 100644
--- a/src/app.rs
+++ b/src/app.rs
@@ -33,7 +33,7 @@ pub const TOPBAR_H: f32 = 54.0;
 pub const RAIL_W: f32 = 62.0;
 pub const TABBAR_H: f32 = 48.0;
 pub const OUTER_PAD: f32 = 14.0;
-pub const INPUT_IDS: [&str; 43] = [
+pub const INPUT_IDS: [&str; 44] = [
     "cwd",
     "search",
     "peer",
@@ -77,6 +77,7 @@ pub const INPUT_IDS: [&str; 43] = [
     "braintell",
     "chat",
     "promptsearch",
+    "taskadd",
 ];
 
 #[derive(Clone, Copy, PartialEq, Eq, Debug)]
@@ -92,17 +93,13 @@ pub enum Nav {
 }
 
 impl Nav {
-    /// Rail order, matching `actions::screens()` and `Ctrl+1`..`Ctrl+8`.
-    pub const ALL: [Nav; 8] = [
-        Nav::Deck,
-        Nav::Fleet,
-        Nav::Stats,
-        Nav::History,
-        Nav::Settings,
-        Nav::Messages,
-        Nav::Prompts,
-        Nav::Visual,
-    ];
+    /// Main rail items. The other screens live under MORE so the rail stays simple.
+    pub const PRIMARY: [Nav; 4] = [Nav::Deck, Nav::Fleet, Nav::History, Nav::Settings];
+    /// Extra screens collapsed behind MORE.
+    pub const MORE: [Nav; 4] = [Nav::Stats, Nav::Messages, Nav::Prompts, Nav::Visual];
+    pub fn is_primary(self) -> bool {
+        Self::PRIMARY.contains(&self)
+    }
     pub fn label(self) -> &'static str {
         match self {
             Nav::Deck => "DECK",
@@ -356,6 +353,14 @@ impl LiveState {
     }
 }
 
+/// Auto-pair status shared with the worker thread: `last` is the line shown on
+/// the FLEET sharing strip, `fresh` makes the tick toast it once.
+#[derive(Clone, Debug, Default)]
+pub struct AutoPairState {
+    pub last: Option<String>,
+    pub fresh: bool,
+}
+
 pub struct AppView {
     pub settings: Settings,
     pub profiles: Vec<Profile>,
@@ -402,12 +407,30 @@ pub struct AppView {
     pub night_on: bool,
     pub night_started_ms: i64,
     pub night_wake_at: i64,
+    /// How many times night mode has restarted a brain chat that ended.
+    pub night_restarts: u32,
+    /// Earliest time for the next automatic task dispatch (away/night).
+    pub auto_dispatch_next_ms: i64,
+    /// Last time the night schedule tried to start or stop night mode.
+    pub night_sched_try_ms: i64,
     pub(crate) night_inhibit: Option<std::process::Child>,
+    /// True while the extra rail screens (Stats, Messages, Prompts, Visual) show.
+    pub nav_more_open: bool,
+    /// True after the user dismisses the MORNING.md report banner.
+    pub morning_dismissed: bool,
+    /// True while CONFIG shows the advanced cards (templates, budgets, rules, backup, checkup, shortcuts).
+    pub settings_advanced: bool,
     /// Away mode: the brain gets a heartbeat when idle (runtime only).
     pub brain_away: bool,
     /// The brain called `buffdeck-msg brain idle`; away ticks pause.
     pub brain_sleeping: bool,
     pub brain_ticks: u32,
+    /// Consecutive ticks that saw a quota or rate-limit error on the brain screen.
+    pub brain_quota_hits: u32,
+    /// Work counters the brain saw when it went idle; new work wakes it.
+    pub brain_seen_tasks: usize,
+    pub brain_seen_mail: usize,
+    pub brain_seen_bus: u64,
     pub brain_next_tick_ms: i64,
     pub brain_last_prompt_ms: i64,
     /// The brain chat was started for this away session (no restart loops).
@@ -439,10 +462,15 @@ pub struct AppView {
     pub last_peers_copy_ms: i64,
     pub last_discovery_ms: i64,
     pub last_auto_pair_ms: i64,
-    /// Auto-pair results from background threads (toast text).
-    pub auto_pair_msg: Arc<Mutex<Option<String>>>,
+    /// Auto-pair status: written by background threads and the single source
+    /// for the FLEET sharing strip; `fresh` makes the tick toast it once.
+    pub auto_pair_msg: Arc<Mutex<AutoPairState>>,
     /// Last auto-pair try per peer address (10 s retry gap).
     pub auto_pair_try: HashMap<String, i64>,
+    /// Unread mail counts per local account slot, refreshed by the tick.
+    pub mail_unread: Vec<usize>,
+    /// Last time the unread mail counts were read from disk.
+    pub last_mail_counts_ms: i64,
     pub toast: Option<(String, u32, i64)>,
     pub cli_install_msg: Arc<Mutex<Option<String>>>,
     pub cli_installing: Arc<AtomicBool>,
@@ -531,6 +559,7 @@ pub struct AppView {
     pub project_result: Arc<Mutex<Option<(bool, String)>>>,
     pub project_inflight: bool,
     /// Debug render hook: time to send the CHAT composer text (0 = off).
+    #[cfg(debug_assertions)]
     pub dev_chat_send_at: i64,
 }
 
@@ -574,6 +603,14 @@ fn msg_reply_from_response(resp: &serde_json::Value, label: &str) -> MsgReply {
     }
 }
 
+/// True when the pairing form can be sent: the other PC name is not empty and
+/// the code is exactly 6 digits.
+pub fn pair_code_valid(pc: &str, code: &str) -> bool {
+    !pc.trim().is_empty()
+        && code.trim().len() == 6
+        && code.trim().chars().all(|c| c.is_ascii_digit())
+}
+
 /// Pick the message box target: the chosen one if still offered, else a live local
 /// account other than the inspected tab, then any other local account, then any live
 /// target, then the first target.
@@ -724,7 +761,17 @@ impl AppView {
         // Tabs that were running at the last clean exit; offered on the Deck.
         let restore_offer = restore::load();
         let start_nav = Nav::from_key(&saved_ui.screen).unwrap_or(Nav::Deck);
-        let start_tab = saved_ui.tab.min(MAX_CHAT_TABS - 1);
+        let mut start_tab = saved_ui.tab.min(MAX_CHAT_TABS - 1);
+        // On launch, prefer a signed-in account over a signed-out or held one
+        // so the first screen is ready to use (any slot can still be opened).
+        if !profiles
+            .get(tab_account(start_tab))
+            .is_some_and(|p| p.logged_in)
+            && let Some(first) =
+                (0..MAX_PROFILES).find(|a| profiles.get(*a).is_some_and(|p| p.logged_in))
+        {
+            start_tab = first;
+        }
         // Start the background scan worker. The first frame opens before any chat
         // folder or SQLite database is read; the tick loop applies the first result.
         let scan = ScanEngine::start();
@@ -812,10 +859,20 @@ impl AppView {
             night_on: false,
             night_started_ms: 0,
             night_wake_at: 0,
+            night_restarts: 0,
+            auto_dispatch_next_ms: 0,
+            night_sched_try_ms: 0,
             night_inhibit: None,
+            nav_more_open: false,
+            morning_dismissed: false,
+            settings_advanced: false,
             brain_away: false,
             brain_sleeping: false,
             brain_ticks: 0,
+            brain_quota_hits: 0,
+            brain_seen_tasks: 0,
+            brain_seen_mail: 0,
+            brain_seen_bus: 0,
             brain_next_tick_ms: 0,
             brain_last_prompt_ms: 0,
             brain_auto_started: false,
@@ -851,12 +908,15 @@ impl AppView {
             newproj_confirm_warn: false,
             project_result: Arc::new(Mutex::new(None)),
             project_inflight: false,
+            #[cfg(debug_assertions)]
             dev_chat_send_at: 0,
             last_peers_copy_ms: 0,
             last_discovery_ms: 0,
             last_auto_pair_ms: 0,
-            auto_pair_msg: Arc::new(Mutex::new(None)),
+            auto_pair_msg: Arc::new(Mutex::new(AutoPairState::default())),
             auto_pair_try: HashMap::new(),
+            mail_unread: Vec::new(),
+            last_mail_counts_ms: 0,
             toast: None,
             cli_install_msg: Arc::new(Mutex::new(None)),
             cli_installing: Arc::new(AtomicBool::new(false)),
@@ -1325,15 +1385,12 @@ impl AppView {
     pub fn refresh_profiles(&mut self, cx: &mut Context<Self>) {
         let fresh = config::detect_profiles(&self.settings);
         let changed = fresh.len() != self.profiles.len()
-            || fresh
-                .iter()
-                .zip(self.profiles.iter())
-                .any(|(a, b)| {
-                    a.email != b.email
-                        || a.logged_in != b.logged_in
-                        || a.held != b.held
-                        || a.name != b.name
-                });
+            || fresh.iter().zip(self.profiles.iter()).any(|(a, b)| {
+                a.email != b.email
+                    || a.logged_in != b.logged_in
+                    || a.held != b.held
+                    || a.name != b.name
+            });
         if changed {
             self.profiles = fresh;
             cx.notify();
@@ -1349,7 +1406,7 @@ impl AppView {
         }
         if crate::account_limits::paid_plan_active() {
             Some(format!(
-                "CLI login limit reached ({}/{}). Turn on ALLOW MORE ACCOUNTS in CONFIG to use up to {} CLI + {} desktop accounts.",
+                "CLI login limit reached ({}/{}). Hold another slot in CONFIG → CLI ACCOUNTS, or turn on ALLOW MORE ACCOUNTS for up to {} CLI + {} desktop accounts.",
                 signed,
                 lim.cli,
                 crate::account_limits::PAID_CLI_LIMIT,
@@ -1357,7 +1414,7 @@ impl AppView {
             ))
         } else {
             Some(format!(
-                "CLI login limit reached ({}/{}). The free plan allows {} CLI + {} desktop accounts signed in at once. More accounts need a paid plan.",
+                "CLI login limit reached ({}/{}). The free plan allows {} CLI + {} desktop accounts signed in at once. Any slot can be active: HOLD one slot in CONFIG → CLI ACCOUNTS to make room for another.",
                 signed,
                 lim.cli,
                 crate::account_limits::FREE_CLI_LIMIT,
@@ -1408,7 +1465,10 @@ impl AppView {
                 if enforced.held.is_empty() {
                     String::new()
                 } else {
-                    format!(" · held {}", crate::account_limits::slot_list(&enforced.held))
+                    format!(
+                        " · held {}",
+                        crate::account_limits::slot_list(&enforced.held)
+                    )
                 }
             )
         };
@@ -1417,6 +1477,387 @@ impl AppView {
         cx.notify();
     }
 
+    /// True when the account slot has at least one live chat session.
+    fn account_has_live(&self, account: usize) -> bool {
+        config::account_tabs(account).any(|t| {
+            self.sessions[t].is_some() && self.live[t].as_ref().is_some_and(|l| l.session.alive())
+        })
+    }
+
+    /// Sign out a CLI account slot and keep its login safe in held-accounts.
+    /// Any slot can be held; the cap is on how many are signed in at once.
+    pub fn hold_cli_slot(&mut self, account: usize, cx: &mut Context<Self>) -> bool {
+        let account = account.min(MAX_PROFILES - 1);
+        let name = self.profiles[account].name.clone();
+        if !self.profiles[account].logged_in {
+            self.toast(format!("{} is not signed in.", name), pal().muted);
+            cx.notify();
+            return false;
+        }
+        if self.account_has_live(account) {
+            self.toast(
+                format!("Stop {}'s chats before you hold it.", name),
+                pal().amber,
+            );
+            cx.notify();
+            return false;
+        }
+        if !crate::account_limits::hold_cli_slot(account) {
+            self.toast(format!("Could not hold {}.", name), pal().rose);
+            cx.notify();
+            return false;
+        }
+        self.settings.enabled_accounts[account] = false;
+        if self.settings.locked_account == Some(account) {
+            self.settings.locked_account = None;
+        }
+        let was_brain = self.settings.brain_enabled && self.brain_account_index() == account;
+        if was_brain {
+            self.brain_disable(cx);
+        }
+        if was_brain && self.night_on {
+            self.night_set(false, cx);
+        }
+        self.save_settings();
+        self.refresh_profiles(cx);
+        self.update_routes();
+        bd_log!(info, "accounts", "held {} (slot {})", name, account + 1);
+        self.toast(
+            format!(
+                "{} is signed out and held safe. Another slot can use the place now.",
+                name
+            ),
+            pal().cyan,
+        );
+        cx.notify();
+        true
+    }
+
+    /// Make account slot `account` the one that signs in. Any slot works: when
+    /// the CLI login cap is full, the lowest signed-in slot with no live chats
+    /// is held first, and this slot's held login (if any) is restored.
+    pub fn use_cli_slot(
+        &mut self,
+        account: usize,
+        window: &mut Window,
+        cx: &mut Context<Self>,
+    ) -> bool {
+        let account = account.min(MAX_PROFILES - 1);
+        let name = self.profiles[account].name.clone();
+        if self.settings.account_locked(account) {
+            self.toast(
+                format!(
+                    "{} is locked. Unlock it in CONFIG → CLI ACCOUNTS to use it.",
+                    name
+                ),
+                pal().amber,
+            );
+            cx.notify();
+            return false;
+        }
+        if self.profiles[account].logged_in && self.settings.account_on(account) {
+            self.select_account(account, window, cx);
+            return true;
+        }
+        let lim = crate::account_limits::effective_limits(&self.settings);
+        let mut held_name: Option<String> = None;
+        if !self.settings.account_on(account) {
+            // Make room: hold the lowest on slot with no live chats.
+            let on_slots: Vec<usize> = (0..MAX_PROFILES)
+                .filter(|s| self.settings.account_on(*s))
+                .collect();
+            let live: Vec<bool> = (0..MAX_PROFILES)
+                .map(|a| self.account_has_live(a))
+                .collect();
+            if on_slots.len() >= config::MAX_ENABLED_ACCOUNTS {
+                let Some(victim) =
+                    crate::account_limits::pick_slot_to_hold(&on_slots, &live, account)
+                else {
+                    self.toast(
+                        format!(
+                            "Only {} accounts can be on at the same time, and the on accounts have live chats. Stop one of them first.",
+                            config::MAX_ENABLED_ACCOUNTS
+                        ),
+                        pal().amber,
+                    );
+                    cx.notify();
+                    return false;
+                };
+                if !crate::account_limits::hold_cli_slot(victim) {
+                    self.toast(
+                        "Could not hold another slot for you.".to_string(),
+                        pal().rose,
+                    );
+                    cx.notify();
+                    return false;
+                }
+                self.settings.enabled_accounts[victim] = false;
+                if self.settings.locked_account == Some(victim) {
+                    self.settings.locked_account = None;
+                }
+                held_name = Some(self.profiles[victim].name.clone());
+                if self.settings.brain_enabled && self.brain_account_index() == victim {
+                    self.brain_disable(cx);
+                }
+                bd_log!(
+                    info,
+                    "accounts",
+                    "held slot a{} to make room for a{}",
+                    victim + 1,
+                    account + 1
+                );
+            }
+            self.settings.enabled_accounts[account] = true;
+            self.save_settings();
+        }
+        if crate::account_limits::signed_in_cli_count() >= lim.cli {
+            let signed = crate::account_limits::signed_in_cli_slots();
+            let live: Vec<bool> = (0..MAX_PROFILES)
+                .map(|a| self.account_has_live(a))
+                .collect();
+            let Some(victim) = crate::account_limits::pick_slot_to_hold(&signed, &live, account)
+            else {
+                self.toast(
+                    format!(
+                        "All {} CLI slots are busy. Stop one account's chats, then use {}.",
+                        lim.cli, name
+                    ),
+                    pal().amber,
+                );
+                cx.notify();
+                return false;
+            };
+            if !crate::account_limits::hold_cli_slot(victim) {
+                self.toast(
+                    "Could not hold another slot for you.".to_string(),
+                    pal().rose,
+                );
+                cx.notify();
+                return false;
+            }
+            held_name = Some(self.profiles[victim].name.clone());
+            if self.settings.brain_enabled && self.brain_account_index() == victim {
+                self.brain_disable(cx);
+            }
+            bd_log!(
+                info,
+                "accounts",
+                "held slot a{} to make room for a{}",
+                victim + 1,
+                account + 1
+            );
+        }
+        if self.profiles[account].held && !crate::account_limits::restore_cli_slot(account) {
+            self.toast(
+                format!("Could not restore the held login for {}.", name),
+                pal().rose,
+            );
+            self.refresh_profiles(cx);
+            cx.notify();
+            return false;
+        }
+        self.refresh_profiles(cx);
+        self.update_routes();
+        let swapped = match &held_name {
+            Some(h) => format!("{} held · {} is next.", h, name),
+            None => format!("{} has a free place.", name),
+        };
+        if self.profiles[account].logged_in {
+            bd_log!(info, "accounts", "{} is active ({})", name, swapped);
+            self.toast(format!("{} is active. {}", name, swapped), pal().lime);
+            self.select_account(account, window, cx);
+            cx.notify();
+            true
+        } else {
+            bd_log!(info, "accounts", "{} starts sign-in ({})", name, swapped);
+            self.toast(format!("{} Sign in in the browser.", swapped), pal().cyan);
+            self.select_account(account, window, cx);
+            let ok = self.start_session(account, None, window, cx);
+            cx.notify();
+            ok
+        }
+    }
+
+    /// Why an account slot cannot start right now (off / opt-in, or locked).
+    pub fn account_block_reason(&self, account: usize) -> Option<String> {
+        let name = self
+            .profiles
+            .get(account)
+            .map(|p| p.name.clone())
+            .unwrap_or_else(|| format!("Account {}", account + 1));
+        if !self.settings.account_on(account) {
+            return Some(format!(
+                "{} is off (opt-in). Turn it on in CONFIG → CLI ACCOUNTS.",
+                name
+            ));
+        }
+        if self.settings.account_locked(account) {
+            return Some(format!(
+                "{} is locked. Unlock it in CONFIG → CLI ACCOUNTS to use it.",
+                name
+            ));
+        }
+        None
+    }
+
+    /// Turn an account slot on or off. Accounts 1 and 2 are on by default;
+    /// accounts 3 and 4 are opt-in. At most `MAX_ENABLED_ACCOUNTS` are on.
+    pub fn set_account_on(&mut self, account: usize, on: bool, cx: &mut Context<Self>) {
+        let account = account.min(MAX_PROFILES - 1);
+        let name = self.profiles[account].name.clone();
+        if on {
+            if self.settings.account_on(account) {
+                return;
+            }
+            let on_now = (0..MAX_PROFILES)
+                .filter(|s| self.settings.account_on(*s))
+                .count();
+            if on_now >= config::MAX_ENABLED_ACCOUNTS {
+                // Make room: turn off the lowest-numbered on account that has
+                // no live chats. If both on accounts are busy, refuse.
+                let swap = (0..MAX_PROFILES).find(|s| {
+                    *s != account
+                        && self.settings.account_on(*s)
+                        && !account_tabs(*s)
+                            .any(|t| self.sessions[t].is_some() || self.live[t].is_some())
+                });
+                let Some(off_slot) = swap else {
+                    self.toast(
+                        format!(
+                            "Only {} accounts can be on at the same time, and the on accounts have live chats. Stop one of them first.",
+                            config::MAX_ENABLED_ACCOUNTS
+                        ),
+                        pal().amber,
+                    );
+                    cx.notify();
+                    return;
+                };
+                let off_name = self.profiles[off_slot].name.clone();
+                self.settings.enabled_accounts[off_slot] = false;
+                if self.settings.locked_account == Some(off_slot) {
+                    self.settings.locked_account = None;
+                }
+                if self.settings.brain_enabled && self.brain_account_index() == off_slot {
+                    self.settings.brain_enabled = false;
+                    self.brain_away = false;
+                    self.brain_sleeping = false;
+                }
+                self.settings.enabled_accounts[account] = true;
+                self.save_settings();
+                bd_log!(
+                    info,
+                    "accounts",
+                    "turned off {} and turned on {} (max {} on)",
+                    off_name,
+                    name,
+                    config::MAX_ENABLED_ACCOUNTS
+                );
+                self.toast(
+                    format!(
+                        "{} is on; {} is off (only {} accounts can be on at the same time).",
+                        name,
+                        off_name,
+                        config::MAX_ENABLED_ACCOUNTS
+                    ),
+                    pal().cyan,
+                );
+                self.apply_account_limits(cx);
+                self.update_routes();
+                cx.notify();
+                return;
+            }
+            self.settings.enabled_accounts[account] = true;
+            self.save_settings();
+            bd_log!(info, "accounts", "turned on {}", name);
+            self.toast(
+                format!(
+                    "{} is on. Only {} accounts can be on at the same time.",
+                    name,
+                    config::MAX_ENABLED_ACCOUNTS
+                ),
+                pal().cyan,
+            );
+        } else {
+            if !self.settings.account_on(account) {
+                return;
+            }
+            if account_tabs(account).any(|t| self.sessions[t].is_some() || self.live[t].is_some()) {
+                self.toast(
+                    format!("Stop {}'s chats before you turn it off.", name),
+                    pal().amber,
+                );
+                cx.notify();
+                return;
+            }
+            self.settings.enabled_accounts[account] = false;
+            if self.settings.locked_account == Some(account) {
+                self.settings.locked_account = None;
+            }
+            if self.settings.brain_enabled && self.brain_account_index() == account {
+                self.settings.brain_enabled = false;
+                self.brain_away = false;
+                self.brain_sleeping = false;
+            }
+            self.save_settings();
+            bd_log!(info, "accounts", "turned off {}", name);
+            self.toast(format!("{} is off and greyed out.", name), pal().cyan);
+        }
+        self.apply_account_limits(cx);
+        self.update_routes();
+        cx.notify();
+    }
+
+    /// Lock or unlock an account slot so it cannot start by accident.
+    pub fn toggle_account_lock(&mut self, account: usize, cx: &mut Context<Self>) {
+        let account = account.min(MAX_PROFILES - 1);
+        let name = self.profiles[account].name.clone();
+        if !self.settings.account_on(account) {
+            self.toast(
+                format!("{} is off. Turn it on before you lock it.", name),
+                pal().amber,
+            );
+            cx.notify();
+            return;
+        }
+        if self.settings.locked_account == Some(account) {
+            self.settings.locked_account = None;
+            self.save_settings();
+            bd_log!(info, "accounts", "unlocked {}", name);
+            self.toast(
+                format!("{} is unlocked. It can start again.", name),
+                pal().cyan,
+            );
+        } else {
+            if account_tabs(account).any(|t| self.sessions[t].is_some() || self.live[t].is_some()) {
+                self.toast(
+                    format!("Stop {}'s chats before you lock it.", name),
+                    pal().amber,
+                );
+                cx.notify();
+                return;
+            }
+            self.settings.locked_account = Some(account);
+            self.save_settings();
+            bd_log!(info, "accounts", "locked {}", name);
+            self.toast(
+                format!(
+                    "{} is locked. It will not start or get messages until you unlock it.",
+                    name
+                ),
+                pal().cyan,
+            );
+        }
+        self.update_routes();
+        cx.notify();
+    }
+
+    /// Apply the login caps after an account is turned on or off: a newly on
+    /// account gets its held login back, an off account is signed out and held.
+    fn apply_account_limits(&mut self, cx: &mut Context<Self>) {
+        let _ = crate::account_limits::enforce_cli(&self.settings, &[false; MAX_PROFILES]);
+        self.refresh_profiles(cx);
+    }
+
     pub fn apply_theme(&mut self, name: &str, cx: &mut Context<Self>) {
         self.settings.theme = name.to_string();
         theme::set_theme(name);
@@ -1666,6 +2107,7 @@ impl AppView {
             "braintell" => self.brain_tell_submit(window, cx),
             "chat" => self.chat_submit(window, cx),
             "fleetprompt" => self.fleet_prompt_send(window, cx),
+            "taskadd" => self.task_add_from_input(cx),
             "search" | "promptsearch" => {}
             "peer" => {
                 let raw = self.input_text("peer").to_string();
@@ -1731,6 +2173,8 @@ impl AppView {
                         "Enter the 6-digit pairing code shown on the other PC.",
                         pal().amber,
                     );
+                } else if !pair_code_valid(&pc, &code) {
+                    self.toast("The pairing code must be 6 digits.", pal().amber);
                 } else {
                     self.pair_with_pc(&pc, &code, cx);
                 }
@@ -1788,6 +2232,67 @@ impl AppView {
         pick_message_target(targets, self.msg_target.as_deref(), self.active_tab)
     }
 
+    /// Last auto-pair status line for the FLEET sharing strip.
+    pub fn auto_pair_line(&self) -> Option<String> {
+        self.auto_pair_msg.lock().ok().and_then(|g| g.last.clone())
+    }
+
+    /// Clear the auto-pair status line (share off, auto-pair off, unpair).
+    pub fn clear_auto_pair(&mut self) {
+        if let Ok(mut g) = self.auto_pair_msg.lock() {
+            *g = AutoPairState::default();
+        }
+    }
+
+    /// Keep `msg_target` on an offered target when the chosen chat goes away.
+    /// Runs from the tick so render never changes model state.
+    fn sync_msg_target(&mut self) {
+        let targets = self.message_targets();
+        if let Some(sel) = self.selected_message_target(&targets) {
+            let target = sel.target.clone();
+            if self.msg_target.as_deref() != Some(target.as_str()) {
+                self.msg_target = Some(target);
+            }
+        }
+    }
+
+    /// Add a task from the VISUAL OVERVIEW task box.
+    pub fn task_add_from_input(&mut self, cx: &mut Context<Self>) {
+        let title = self.input_text("taskadd").trim().to_string();
+        if title.is_empty() {
+            self.toast("Type a task first.", pal().amber);
+            cx.notify();
+            return;
+        }
+        match crate::autopilot::add(&title, "", "", "user", now_ms()) {
+            Ok(t) => {
+                self.clear_input("taskadd");
+                bd_log!(info, "autopilot", "task added from UI: {}", t.id);
+                self.toast(format!("Task added: {}", t.title), pal().lime);
+            }
+            Err(e) => self.toast(format!("Could not add task: {}", e), pal().rose),
+        }
+        cx.notify();
+    }
+
+    /// Mark a task done from the VISUAL OVERVIEW task list.
+    pub fn task_finish_ui(&mut self, id: &str, cx: &mut Context<Self>) {
+        match crate::autopilot::finish(id, "done from UI", true, now_ms()) {
+            Ok(_) => self.toast("Task marked done.", pal().lime),
+            Err(e) => self.toast(format!("Could not finish task: {}", e), pal().rose),
+        }
+        cx.notify();
+    }
+
+    /// Reopen a task from the VISUAL OVERVIEW task list.
+    pub fn task_reopen_ui(&mut self, id: &str, cx: &mut Context<Self>) {
+        match crate::autopilot::reopen(id, now_ms()) {
+            Ok(_) => self.toast("Task reopened.", pal().cyan),
+            Err(e) => self.toast(format!("Could not reopen task: {}", e), pal().rose),
+        }
+        cx.notify();
+    }
+
     /// FLEET quick prompt: send the typed text to the selected chat on this PC
     /// or on an online paired PC. The reply lands in MESSAGES and DECK's panel.
     pub fn fleet_prompt_send(&mut self, window: &mut Window, cx: &mut Context<Self>) {
@@ -2281,6 +2786,46 @@ impl AppView {
         cx.notify();
     }
 
+    /// FLEET quick prompt CANCEL: cancel the pending message for the current
+    /// wait with the same router cancel path as FLEET → AGENT MESSAGES, then
+    /// clear the waiting row.
+    pub fn fleet_prompt_cancel(&mut self, cx: &mut Context<Self>) {
+        let Some(w) = self.msg_wait.clone() else {
+            return;
+        };
+        let pending_id = self
+            .control
+            .message_rows()
+            .0
+            .iter()
+            .rev()
+            .find(|r| {
+                self.msg_target
+                    .as_deref()
+                    .map(|t| t == r.target)
+                    .unwrap_or(false)
+                    || one_line(&r.preview, 56) == w.preview
+            })
+            .map(|r| r.id.clone());
+        if let Some(id) = pending_id {
+            let res = self.control.handle_cancel(&id);
+            if res.get("ok").and_then(|v| v.as_bool()) == Some(true) {
+                self.toast(format!("Cancelled #{}", id), pal().amber);
+            } else {
+                let e = res
+                    .get("error")
+                    .and_then(|e| e.as_str())
+                    .unwrap_or("could not cancel the message")
+                    .to_string();
+                self.toast(e, pal().rose);
+            }
+        } else {
+            self.toast("Nothing pending to cancel.", pal().amber);
+        }
+        self.msg_wait = None;
+        cx.notify();
+    }
+
     // ------------------------------------------------------------------ sessions
 
     pub fn focus_terminal(&mut self, slot: usize, window: &mut Window, cx: &mut Context<Self>) {
@@ -2329,6 +2874,13 @@ impl AppView {
         }
         let account = tab_account(slot);
         let label = self.tab_name(slot);
+        if let Some(reason) = self.account_block_reason(account) {
+            if focus {
+                self.toast(reason, pal().amber);
+                cx.notify();
+            }
+            return false;
+        }
         if self.sessions[slot].is_some() {
             if focus {
                 self.active_tab = Some(slot);
@@ -2406,6 +2958,7 @@ impl AppView {
                 config::default_cwd()
             }
         };
+        let cwd = crate::platform::strip_win_prefix_str(&cwd);
         let _ = std::fs::create_dir_all(&profile.config_dir);
         // A quiet brain start must not overwrite the user's last folder.
         if focus || !self.is_brain_tab(slot) {
@@ -2507,6 +3060,13 @@ impl AppView {
             return false;
         }
         let account = tab_account(slot);
+        if let Some(reason) = self.account_block_reason(account) {
+            if window.is_some() {
+                self.toast(reason, pal().amber);
+                cx.notify();
+            }
+            return false;
+        }
         let profile = self.profiles[account].clone();
         if !profile.logged_in && crate::account_limits::cli_cap_reached(&self.settings) {
             let msg = self
@@ -3017,6 +3577,9 @@ impl AppView {
         self.sync_fleet_server();
         self.last_snapshot_ms = 0;
         self.last_auto_pair_ms = 0;
+        if !on {
+            self.clear_auto_pair();
+        }
         if on {
             if let Some(err) = &self.fleet_error {
                 let e = err.clone();
@@ -3093,17 +3656,20 @@ impl AppView {
             {
                 self.settings.removed_peers.push(n.clone());
             }
-            if let Some(beacon) = self
+            let peer = self
                 .peer_states
                 .iter()
                 .filter_map(|s| s.snapshot.as_ref())
-                .find(|s| s.machine_name.eq_ignore_ascii_case(&n))
-                .map(|s| s.beacon_id.clone())
-                .filter(|b| !b.is_empty())
-                && !self.settings.removed_peers.contains(&beacon)
-            {
-                self.settings.removed_peers.push(beacon);
+                .find(|s| s.machine_name.eq_ignore_ascii_case(&n));
+            if let Some(peer) = peer {
+                for id in [&peer.beacon_id, &peer.machine_id] {
+                    let id = id.trim();
+                    if !id.is_empty() && !self.settings.removed_peers.iter().any(|x| x == id) {
+                        self.settings.removed_peers.push(id.to_string());
+                    }
+                }
             }
+            self.clear_auto_pair();
             self.save_settings();
             self.toast(
                 format!(
@@ -3121,6 +3687,7 @@ impl AppView {
         self.settings.auto_pair = on;
         self.save_settings();
         self.last_auto_pair_ms = 0;
+        self.clear_auto_pair();
         self.toast(
             if on {
                 "Auto-pair is on: BuffDeck pairs with LAN PCs automatically."
@@ -3348,8 +3915,12 @@ impl AppView {
             if crate::peers::find_peer(&list, &peer_name).is_some() {
                 continue;
             }
+            let peer_machine = snap.machine_id.trim();
             if self.settings.removed_peers.iter().any(|x| {
-                x == peer_beacon || x == &st.addr || x.eq_ignore_ascii_case(&peer_name)
+                x == peer_beacon
+                    || x == &st.addr
+                    || x.eq_ignore_ascii_case(&peer_name)
+                    || (!peer_machine.is_empty() && x == peer_machine)
             }) {
                 continue;
             }
@@ -3373,7 +3944,8 @@ impl AppView {
                     &own_addr,
                 ) && let Ok(mut g) = msg.lock()
                 {
-                    *g = Some(format!("Paired with {} on the LAN.", peer_name));
+                    g.last = Some(format!("Paired with {} on the LAN.", peer_name));
+                    g.fresh = true;
                 }
             });
         }
@@ -3389,6 +3961,7 @@ impl AppView {
         let accounts: Vec<RouteAccount> = self
             .profiles
             .iter()
+            .filter(|p| self.settings.account_on(p.slot) && !self.settings.account_locked(p.slot))
             .map(|p| {
                 let live = self.live_for(p.slot);
                 RouteAccount {
@@ -5161,6 +5734,16 @@ impl AppView {
     /// Start the desk layout (desktop pane(s) + terminal in a 36% right column)
     /// on a background thread; `tick` shows the result toast.
     pub fn open_desk_action(&mut self, cx: &mut Context<Self>) {
+        self.open_desk_run(false, cx);
+    }
+
+    /// Opt-in: the desk layout plus a second Freebuff Desktop window with its
+    /// own profile folder (DESK 2 button / `desk-two-open`). Not the default.
+    pub fn open_desk_two_action(&mut self, cx: &mut Context<Self>) {
+        self.open_desk_run(true, cx);
+    }
+
+    fn open_desk_run(&mut self, second: bool, cx: &mut Context<Self>) {
         if self.desk_inflight {
             self.toast("Opening the desk layout…", pal().muted);
             cx.notify();
@@ -5176,7 +5759,11 @@ impl AppView {
             } else {
                 None
             };
-            let st = crate::desktop_pane::open_desk(cwd_opt);
+            let st = if second {
+                crate::desktop_pane::open_desk_second(cwd_opt)
+            } else {
+                crate::desktop_pane::open_desk(cwd_opt)
+            };
             if let Ok(mut g) = slot.lock() {
                 *g = Some(st);
             }
@@ -5563,6 +6150,7 @@ impl AppView {
                 None => self.toast("No chat selected.", pal().muted),
             },
             "desk-open" => self.open_desk_action(cx),
+            "desk-two-open" => self.open_desk_two_action(cx),
             "import-latest-chat" => {
                 self.import_latest_chat(window, cx);
             }
@@ -5632,7 +6220,12 @@ impl AppView {
             // accounts are live, use a free extra chat tab (active account first).
             let free: Vec<usize> = (0..MAX_CHAT_TABS)
                 .filter(|t| {
-                    !self.is_brain_tab(*t) && self.sessions[*t].is_none() && self.live[*t].is_none()
+                    let account = tab_account(*t);
+                    self.settings.account_on(account)
+                        && !self.settings.account_locked(account)
+                        && !self.is_brain_tab(*t)
+                        && self.sessions[*t].is_none()
+                        && self.live[*t].is_none()
                 })
                 .collect();
             let active_account = self.active_account();
@@ -5926,6 +6519,18 @@ impl AppView {
                     }
                     None => (crate::login::LoginInfo::default(), false),
                 };
+                let was_active = self.login_auto[slot].is_active();
+                if !was_active && info.on_login {
+                    bd_log!(
+                        info,
+                        "login",
+                        "login screen detected for {} (needs_enter={}, waiting={}, url={})",
+                        self.tab_name(slot),
+                        info.needs_enter,
+                        info.waiting,
+                        info.url.is_some()
+                    );
+                }
                 let events = self.login_auto[slot].tick(
                     now,
                     info.on_login,
@@ -5936,9 +6541,16 @@ impl AppView {
                 for event in events {
                     match event {
                         crate::login::LoginEvent::PressEnter => {
+                            bd_log!(info, "login", "pressing Enter for {}", self.tab_name(slot));
                             self.send_key_bytes(slot, b"\r", cx);
                         }
                         crate::login::LoginEvent::OpenUrl(url) => {
+                            bd_log!(
+                                info,
+                                "login",
+                                "opening login URL for {}",
+                                self.tab_name(slot)
+                            );
                             let queued = crate::login::spawn_open_url(&url);
                             if queued {
                                 self.toast(
@@ -5954,6 +6566,7 @@ impl AppView {
                             dirty = true;
                         }
                         crate::login::LoginEvent::SignedIn => {
+                            bd_log!(info, "login", "signed in for {}", self.tab_name(slot));
                             let was_plain = self.live[slot].as_ref().is_some_and(|l| l.plain_login);
                             self.last_profiles_refresh_ms = 0;
                             self.refresh_profiles(cx);
@@ -5979,6 +6592,7 @@ impl AppView {
                             dirty = true;
                         }
                         crate::login::LoginEvent::Stuck => {
+                            bd_log!(info, "login", "login stuck for {}", self.tab_name(slot));
                             let was_plain = self.live[slot].as_ref().is_some_and(|l| l.plain_login);
                             let logged = self.profiles.get(account).is_some_and(|p| p.logged_in);
                             if !was_plain && !logged {
@@ -6128,6 +6742,10 @@ impl AppView {
         if self.night_tick(now, cx) {
             dirty = true;
         }
+        // Away/night auto-dispatch: send the next pending task to an idle account.
+        if self.tick_auto_dispatch(now, cx) {
+            dirty = true;
+        }
 
         // Keep the helper-facing queue snapshot fresh (active tab, working,
         // alive, and the in-flight flag change without a queue mutation).
@@ -6174,9 +6792,7 @@ impl AppView {
             if before
                 .iter()
                 .zip(self.profiles.iter())
-                .any(|(a, b)| {
-                    a.logged_in != b.logged_in || a.email != b.email || a.held != b.held
-                })
+                .any(|(a, b)| a.logged_in != b.logged_in || a.email != b.email || a.held != b.held)
             {
                 dirty = true;
             }
@@ -6253,13 +6869,31 @@ impl AppView {
         }
 
         // LAN auto-pair: pair with online LAN PCs without a code.
+        self.sync_msg_target();
         self.sync_auto_pair(now);
-        let ap_msg = self.auto_pair_msg.lock().ok().and_then(|mut g| g.take());
+        let ap_msg = self.auto_pair_msg.lock().ok().and_then(|mut g| {
+            if g.fresh {
+                g.fresh = false;
+                g.last.clone()
+            } else {
+                None
+            }
+        });
         if let Some(msg) = ap_msg {
             self.toast(msg, pal().lime);
             dirty = true;
         }
 
+        // Unread mail counts for the local accounts (FLEET cards).
+        if now - self.last_mail_counts_ms > 2000 {
+            self.last_mail_counts_ms = now;
+            let counts = crate::mail::unread_counts();
+            if counts != self.mail_unread {
+                self.mail_unread = counts;
+                dirty = true;
+            }
+        }
+
         // Publish our own snapshot periodically.
         if now - self.last_snapshot_ms > 1500 {
             self.rebuild_snapshot();
@@ -6907,9 +7541,12 @@ impl AppView {
             .into_any_element()
     }
 
-    fn render_topbar(&mut self, _window: &mut Window, cx: &mut Context<Self>) -> impl IntoElement {
+    fn render_topbar(&mut self, window: &mut Window, cx: &mut Context<Self>) -> impl IntoElement {
         let p = pal();
         let now = now_ms();
+        let vw = f32::from(window.viewport_size().width);
+        let compact = vw < 900.0;
+        let tiny = vw < 480.0;
         let machine = if self.settings.machine_name.trim().is_empty() {
             config::hostname()
         } else {
@@ -6938,8 +7575,8 @@ impl AppView {
             .flex_none()
             .flex()
             .items_center()
-            .gap_3()
-            .px(px(16.))
+            .gap(if compact { px(8.) } else { px(12.) })
+            .px(if compact { px(10.) } else { px(16.) })
             .bg(hx(p.bg_deep))
             .border_b_1()
             .border_color(hx(p.border))
@@ -6970,17 +7607,22 @@ impl AppView {
                                     .child("B"),
                             ),
                     )
-                    .child(
-                        div()
-                            .font_family(FONT_MONO)
-                            .font_weight(FontWeight::BOLD)
-                            .text_size(px(17.))
-                            .text_color(hx(p.text))
-                            .child("BUFFDECK"),
-                    ),
-            )
-            // PC chip
-            .child(
+                    .when(!tiny, |el| {
+                        el.child(
+                            div()
+                                .font_family(FONT_MONO)
+                                .font_weight(FontWeight::BOLD)
+                                .text_size(px(17.))
+                                .text_color(hx(p.text))
+                                .child("BUFFDECK"),
+                        )
+                    }),
+            );
+
+        // PC, live status and peer chips stay on wide windows only, so the
+        // top bar keeps one quiet row on a narrow window.
+        if !compact {
+            bar = bar.child(
                 div()
                     .flex()
                     .items_center()
@@ -7000,9 +7642,8 @@ impl AppView {
                             .text_color(hx(p.text))
                             .child(machine),
                     ),
-            )
-            // live status chip
-            .child(
+            );
+            bar = bar.child(
                 div()
                     .flex()
                     .items_center()
@@ -7023,8 +7664,9 @@ impl AppView {
                             .child(status_text),
                     ),
             );
+        }
 
-        if peers_online > 0 {
+        if peers_online > 0 && !compact {
             bar = bar.child(
                 div()
                     .flex()
@@ -7054,10 +7696,98 @@ impl AppView {
 
         bar = bar.child(div().flex_1());
 
+        // Brain chip: one quiet status light for the autonomous brain, shown on
+        // every screen while the brain is on or night mode is active. Click
+        // opens the brain dialog.
+        let bs = self.control.brain_status();
+        let brain_enabled = bs.get("enabled").and_then(|x| x.as_bool()).unwrap_or(false);
+        if brain_enabled || self.night_on {
+            let away = bs.get("away").and_then(|x| x.as_bool()).unwrap_or(false);
+            let sleeping = bs
+                .get("sleeping")
+                .and_then(|x| x.as_bool())
+                .unwrap_or(false);
+            let working = bs.get("working").and_then(|x| x.as_bool()).unwrap_or(false);
+            let alive = bs.get("alive").and_then(|x| x.as_bool()).unwrap_or(false);
+            let acct = bs
+                .get("account_label")
+                .and_then(|x| x.as_str())
+                .unwrap_or("a1")
+                .to_ascii_uppercase();
+            let tasks = bs
+                .get("tasks_pending")
+                .and_then(|x| x.as_u64())
+                .unwrap_or(0);
+            let mail = bs.get("mail_unread").and_then(|x| x.as_u64()).unwrap_or(0);
+            let (chip_color, off, state_word) = if self.night_on {
+                (p.amber, false, "NIGHT")
+            } else if away {
+                (p.amber, false, if sleeping { "IDLE" } else { "AWAY" })
+            } else if working {
+                (p.lime, false, "WORKING")
+            } else if alive {
+                (p.cyan, false, "READY")
+            } else {
+                (p.muted, true, "STANDBY")
+            };
+            let mut chip = div()
+                .id("brain-chip")
+                .h(px(28.))
+                .px(px(10.))
+                .rounded(px(8.))
+                .flex()
+                .items_center()
+                .gap_1()
+                .cursor_pointer()
+                .border_1()
+                .bg(if off {
+                    hx(p.bg_deep)
+                } else {
+                    hxa(chip_color, 0.10)
+                })
+                .border_color(if off {
+                    hx(p.border)
+                } else {
+                    hxa(chip_color, 0.45)
+                })
+                .hover(|s| s.bg(hxa(chip_color, 0.16)))
+                .font_family(FONT_MONO)
+                .font_weight(FontWeight::SEMIBOLD)
+                .text_size(px(9.5))
+                .text_color(hx(if off { p.muted } else { chip_color }))
+                .child(icon(IconName::Sparkles, chip_color, 13.))
+                .child(if compact {
+                    "BRAIN".to_string()
+                } else {
+                    format!("BRAIN {} · {}", acct, state_word)
+                })
+                .on_click(cx.listener(|this, _, window, cx| this.open_brain_dialog(window, cx)));
+            if !compact {
+                if tasks > 0 {
+                    chip = chip.child(pill(
+                        format!("{} TASK{}", tasks, if tasks == 1 { "" } else { "S" }),
+                        chip_color,
+                        0.12,
+                        chip_color,
+                    ));
+                }
+                if mail > 0 {
+                    chip = chip.child(pill(format!("{} MAIL", mail), p.violet, 0.12, p.violet));
+                }
+            }
+            bar = bar.child(chip);
+        }
+
         let toast_el: Option<Div> = match &self.toast {
             Some((msg, color, ts)) if now - ts < 7000 => Some(
                 div()
-                    .max_w(px(460.))
+                    .max_w(if tiny {
+                        px(120.)
+                    } else if compact {
+                        px(200.)
+                    } else {
+                        px(460.)
+                    })
                     .h(px(30.))
                     .px(px(12.))
                     .rounded(px(8.))
@@ -7082,6 +7812,17 @@ impl AppView {
         }
 
         let night_on = self.night_on;
+        let night_label = if night_on {
+            if compact {
+                format!("NIGHT · A{}", self.brain_account_index() + 1)
+            } else {
+                "NIGHT MODE · ON".to_string()
+            }
+        } else if compact {
+            "NIGHT".to_string()
+        } else {
+            "NIGHT MODE".to_string()
+        };
         bar = bar.child(
             div()
                 .id("night-chip")
@@ -7110,33 +7851,35 @@ impl AppView {
                     if night_on { p.amber } else { p.muted },
                     13.,
                 ))
-                .child(if night_on { "NIGHT MODE · ON" } else { "NIGHT MODE" })
+                .child(night_label)
                 .on_click(cx.listener(|this, _, _, cx| this.night_toggle(cx))),
         );
         bar = bar.child(self.render_bell_button(cx));
-        bar = bar.child(
-            div().flex().items_center().gap_2().child(
-                div()
-                    .flex()
-                    .flex_col()
-                    .items_end()
-                    .child(
-                        div()
-                            .font_family(FONT_MONO)
-                            .font_weight(FontWeight::BOLD)
-                            .text_size(px(15.))
-                            .text_color(hx(p.text))
-                            .child(fmt_clock(now)),
-                    )
-                    .child(
-                        div()
-                            .font_family(FONT_MONO)
-                            .text_size(px(9.))
-                            .text_color(hx(p.muted))
-                            .child(short_date(now)),
-                    ),
-            ),
-        );
+        if !compact {
+            bar = bar.child(
+                div().flex().items_center().gap_2().child(
+                    div()
+                        .flex()
+                        .flex_col()
+                        .items_end()
+                        .child(
+                            div()
+                                .font_family(FONT_MONO)
+                                .font_weight(FontWeight::BOLD)
+                                .text_size(px(15.))
+                                .text_color(hx(p.text))
+                                .child(fmt_clock(now)),
+                        )
+                        .child(
+                            div()
+                                .font_family(FONT_MONO)
+                                .text_size(px(9.))
+                                .text_color(hx(p.muted))
+                                .child(short_date(now)),
+                        ),
+                ),
+            );
+        }
         bar
     }
 
@@ -7169,9 +7912,9 @@ impl AppView {
         div()
             .id(format!("rail-{}", nav.idx()))
             .relative()
-            .w(px(46.))
-            .h(px(46.))
-            .rounded(px(11.))
+            .w(px(48.))
+            .h(px(50.))
+            .rounded(px(12.))
             .flex()
             .flex_col()
             .items_center()
@@ -7188,12 +7931,12 @@ impl AppView {
                 this.nav = nav;
                 cx.notify();
             }))
-            .child(icon(nav.icon(), if active { accent } else { p.muted }, 17.))
+            .child(icon(nav.icon(), if active { accent } else { p.muted }, 18.))
             .child(
                 div()
                     .font_family(FONT_MONO)
                     .font_weight(FontWeight::SEMIBOLD)
-                    .text_size(px(7.5))
+                    .text_size(px(8.5))
                     .text_color(hx(if active { accent } else { p.muted }))
                     .child(nav.label()),
             )
@@ -7234,7 +7977,71 @@ impl AppView {
             .bg(hx(p.bg_deep))
             .border_r_1()
             .border_color(hx(p.border))
-            .children(Nav::ALL.iter().map(|n| self.rail_item(*n, cx)))
+            .children(Nav::PRIMARY.iter().map(|n| self.rail_item(*n, cx)))
+            .child({
+                let show_more = self.nav_more_open || !self.nav.is_primary();
+                let queued: usize = self.prompt_queues.iter().map(|q| q.items.len()).sum();
+                let extra_badge = queued + self.queue_recovery.len();
+                let mut more = div()
+                    .id("rail-more")
+                    .relative()
+                    .w(px(48.))
+                    .h(px(38.))
+                    .rounded(px(9.))
+                    .flex()
+                    .flex_col()
+                    .items_center()
+                    .justify_center()
+                    .gap_0p5()
+                    .cursor_pointer()
+                    .hover(|s| s.bg(hxa(p.text, 0.06)))
+                    .on_click(cx.listener(|this, _, _, cx| {
+                        this.nav_more_open = !this.nav_more_open;
+                        cx.notify();
+                    }))
+                    .child(icon(
+                        if show_more {
+                            IconName::ChevronUp
+                        } else {
+                            IconName::ChevronDown
+                        },
+                        p.muted,
+                        13.,
+                    ))
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .font_weight(FontWeight::SEMIBOLD)
+                            .text_size(px(7.5))
+                            .text_color(hx(p.muted))
+                            .child(if show_more { "LESS" } else { "MORE" }),
+                    );
+                if !show_more && extra_badge > 0 {
+                    more = more.child(
+                        div()
+                            .absolute()
+                            .top(px(1.))
+                            .right(px(2.))
+                            .min_w(px(13.))
+                            .h(px(13.))
+                            .px(px(3.))
+                            .rounded(px(999.))
+                            .flex()
+                            .items_center()
+                            .justify_center()
+                            .bg(hx(p.cyan))
+                            .font_family(FONT_MONO)
+                            .font_weight(FontWeight::BOLD)
+                            .text_size(px(7.5))
+                            .text_color(hx(p.bg_deep))
+                            .child(format!("{}", extra_badge.min(99))),
+                    );
+                }
+                more
+            })
+            .when(self.nav_more_open || !self.nav.is_primary(), |el| {
+                el.children(Nav::MORE.iter().map(|n| self.rail_item(*n, cx)))
+            })
             .child(div().flex_1())
             .child(
                 div()
@@ -7462,7 +8269,12 @@ impl Render for AppView {
             .size_full()
             .flex()
             .flex_col()
-            .bg(hx(p.bg))
+            // Soft vertical wash: a little lighter at the top, calm at the base.
+            .bg(linear_gradient(
+                180.,
+                linear_color_stop(hsa(theme::mix(p.bg, p.panel, 0.55), 1.0), 0.0),
+                linear_color_stop(hsa(p.bg, 1.0), 0.55),
+            ))
             .text_color(hx(p.text))
             .font_family(FONT_UI)
             .text_size(px(13.))
@@ -7530,7 +8342,7 @@ impl Render for AppView {
 mod tests {
     use super::{
         MsgOutcome, MsgTarget, RouteAccount, RoutePeer, Routes, log_settings_error,
-        message_targets_from_routes, msg_reply_from_response, pick_message_target,
+        message_targets_from_routes, msg_reply_from_response, pair_code_valid, pick_message_target,
     };
 
     #[test]
@@ -7714,4 +8526,16 @@ mod tests {
         assert!(targets[0].live && targets[0].working && !targets[0].remote);
         assert!(targets[1].remote && !targets[1].live);
     }
+
+    #[test]
+    fn pair_form_needs_a_pc_name_and_a_six_digit_code() {
+        assert!(pair_code_valid("ASUS-TUF-Z790", "123456"));
+        assert!(pair_code_valid("  PC-B  ", " 000000 "));
+        assert!(!pair_code_valid("", "123456"));
+        assert!(!pair_code_valid("   ", "123456"));
+        assert!(!pair_code_valid("PC-B", ""));
+        assert!(!pair_code_valid("PC-B", "12345"));
+        assert!(!pair_code_valid("PC-B", "1234567"));
+        assert!(!pair_code_valid("PC-B", "12a456"));
+    }
 }
diff --git a/src/attachments.rs b/src/attachments.rs
index 666bfd5..228abaa 100644
--- a/src/attachments.rs
+++ b/src/attachments.rs
@@ -394,14 +394,20 @@ mod tests {
             },
         ];
         let suffix = prompt_suffix(&files, inbox);
+        let p1 = inbox.join("patch.diff");
+        let p2 = inbox.join("log.txt");
         assert_eq!(
             suffix,
-            "\n\nAttached files:\n- /home/u/.config/buffdeck/inbox/m1/patch.diff (1.2 KB)\n- /home/u/.config/buffdeck/inbox/m1/log.txt (512 B)"
+            format!(
+                "\n\nAttached files:\n- {} (1.2 KB)\n- {} (512 B)",
+                p1.display(),
+                p2.display()
+            )
         );
         assert_eq!(prompt_suffix(&[], inbox), "");
         assert_eq!(
             copy_path_text(&files, inbox),
-            "/home/u/.config/buffdeck/inbox/m1/patch.diff\n/home/u/.config/buffdeck/inbox/m1/log.txt"
+            format!("{}\n{}", p1.display(), p2.display())
         );
         assert_eq!(copy_path_text(&[], inbox), "");
     }
diff --git a/src/autopilot.rs b/src/autopilot.rs
new file mode 100644
index 0000000..81fc4a9
--- /dev/null
+++ b/src/autopilot.rs
@@ -0,0 +1,589 @@
+//! Autopilot task store: a small persistent list of work items the brain (or a
+//! human) can add, claim, and finish. It also picks which signed-in, idle
+//! account should take the next task.
+//!
+//! Cost model: task operations are file writes. Nothing here starts a chat,
+//! types a prompt, or calls an LLM.
+
+use serde::{Deserialize, Serialize};
+use std::fs;
+use std::path::PathBuf;
+use std::sync::Mutex;
+
+/// One process-wide lock for every task read-modify-write.
+static TASKS_LOCK: Mutex<()> = Mutex::new(());
+
+/// Most tasks kept in the file.
+pub const MAX_TASKS: usize = 500;
+/// Longest task title.
+pub const MAX_TITLE_CHARS: usize = 200;
+/// Longest task detail.
+pub const MAX_DETAIL_CHARS: usize = 2000;
+/// Longest task result.
+pub const MAX_RESULT_CHARS: usize = 2000;
+/// A task is dispatched at most this many times; after that it stays pending
+/// for a human to look at.
+pub const MAX_TASK_TRIES: u32 = 3;
+
+#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
+pub struct Task {
+    pub id: String,
+    pub title: String,
+    pub detail: String,
+    #[serde(default)]
+    pub project: String,
+    pub status: String,
+    #[serde(default)]
+    pub account: String,
+    #[serde(default)]
+    pub result: String,
+    #[serde(default)]
+    pub from: String,
+    /// `high`, `normal` or `low`. `task next` picks high first, then oldest.
+    #[serde(default = "default_priority")]
+    pub priority: String,
+    #[serde(default)]
+    pub tries: u32,
+    pub created_at: i64,
+    #[serde(default)]
+    pub updated_at: i64,
+}
+
+#[derive(Clone, Debug, Default, Serialize, Deserialize)]
+struct TasksFile {
+    #[serde(default)]
+    next: u64,
+    #[serde(default)]
+    tasks: Vec<Task>,
+}
+
+pub fn tasks_path() -> PathBuf {
+    crate::config::buffdeck_home().join("tasks.json")
+}
+
+fn load_file() -> TasksFile {
+    let Ok(text) = fs::read_to_string(tasks_path()) else {
+        return TasksFile::default();
+    };
+    serde_json::from_str::<TasksFile>(&text).unwrap_or_default()
+}
+
+fn save_file(f: &TasksFile) -> Result<(), String> {
+    let path = tasks_path();
+    if let Some(parent) = path.parent() {
+        fs::create_dir_all(parent).map_err(|e| e.to_string())?;
+    }
+    let body = serde_json::to_string_pretty(f).map_err(|e| e.to_string())?;
+    let tmp = path.with_extension(format!("json.tmp.{}", std::process::id()));
+    fs::write(&tmp, body.as_bytes()).map_err(|e| e.to_string())?;
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::PermissionsExt;
+        let _ = fs::set_permissions(&tmp, fs::Permissions::from_mode(0o600));
+    }
+    fs::rename(&tmp, &path).map_err(|e| {
+        let _ = fs::remove_file(&tmp);
+        e.to_string()
+    })
+}
+
+fn default_priority() -> String {
+    "normal".into()
+}
+
+/// Clean a task priority: `high`, `normal` or `low`; anything else is `normal`.
+pub fn clean_priority(raw: &str) -> String {
+    match raw.trim().to_ascii_lowercase().as_str() {
+        "high" | "h" | "urgent" | "1" => "high".into(),
+        "low" | "l" | "3" => "low".into(),
+        _ => "normal".into(),
+    }
+}
+
+fn priority_rank(p: &str) -> u8 {
+    match p {
+        "high" => 0,
+        "low" => 2,
+        _ => 1,
+    }
+}
+
+fn one_line(raw: &str, max: usize) -> String {
+    crate::control::truncate_chars(&crate::control::collapse_text(raw), max)
+}
+
+/// Add a pending task with normal priority. The title must not be empty.
+pub fn add(title: &str, detail: &str, project: &str, from: &str, at: i64) -> Result<Task, String> {
+    add_with_priority(title, detail, project, from, "normal", at)
+}
+
+/// Add a pending task with a priority (`high`, `normal` or `low`).
+pub fn add_with_priority(
+    title: &str,
+    detail: &str,
+    project: &str,
+    from: &str,
+    priority: &str,
+    at: i64,
+) -> Result<Task, String> {
+    let title = one_line(title, MAX_TITLE_CHARS);
+    if title.is_empty() {
+        return Err("empty task title".into());
+    }
+    let detail = one_line(detail, MAX_DETAIL_CHARS);
+    let project: String = project.trim().chars().take(200).collect();
+    let from: String = from.trim().chars().take(80).collect();
+    let _guard = TASKS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let mut f = load_file();
+    f.next = f.next.max(f.tasks.len() as u64).saturating_add(1);
+    let r = crate::peers::random_bytes(4);
+    let hex: String = r.iter().map(|b| format!("{:02x}", b)).collect();
+    let task = Task {
+        id: format!("t{}{}", f.next, hex),
+        title,
+        detail,
+        project,
+        status: "pending".into(),
+        account: String::new(),
+        result: String::new(),
+        from,
+        priority: clean_priority(priority),
+        tries: 0,
+        created_at: at,
+        updated_at: at,
+    };
+    f.tasks.push(task.clone());
+    while f.tasks.len() > MAX_TASKS {
+        // Prefer dropping the oldest finished task; only drop active work if
+        // nothing finished is left.
+        let fin = f
+            .tasks
+            .iter()
+            .position(|t| t.status == "done" || t.status == "failed");
+        if let Some(pos) = fin {
+            f.tasks.remove(pos);
+        } else {
+            let active = f
+                .tasks
+                .iter()
+                .position(|t| t.status == "pending" || t.status == "claimed");
+            match active {
+                Some(pos) if f.tasks.len() > 1 => {
+                    f.tasks.remove(pos);
+                }
+                _ => break,
+            }
+        }
+    }
+    save_file(&f)?;
+    Ok(task)
+}
+
+/// Tasks oldest first, optionally filtered by exact status and/or project.
+pub fn list(status: Option<&str>, project: Option<&str>) -> Vec<Task> {
+    let want_status = status
+        .map(|s| s.trim().to_ascii_lowercase())
+        .filter(|s| !s.is_empty());
+    let want_project = project
+        .map(|s| s.trim().to_ascii_lowercase())
+        .filter(|s| !s.is_empty());
+    let _guard = TASKS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    load_file()
+        .tasks
+        .into_iter()
+        .filter(|t| {
+            want_status
+                .as_ref()
+                .map(|w| t.status.to_ascii_lowercase() == *w)
+                .unwrap_or(true)
+        })
+        .filter(|t| {
+            want_project
+                .as_ref()
+                .map(|w| t.project.to_ascii_lowercase() == *w)
+                .unwrap_or(true)
+        })
+        .collect()
+}
+
+/// Next pending task: high priority first, then normal, then low; oldest
+/// first inside the same priority.
+pub fn next_pending() -> Option<Task> {
+    let _guard = TASKS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    load_file()
+        .tasks
+        .into_iter()
+        .filter(|t| t.status == "pending")
+        .min_by_key(|t| (priority_rank(&t.priority), t.created_at, t.id.clone()))
+}
+
+/// Next pending task that can still be dispatched: skips tasks that already
+/// used all their tries (`MAX_TASK_TRIES`). Same priority order as
+/// `next_pending`.
+pub fn next_dispatchable() -> Option<Task> {
+    let _guard = TASKS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    load_file()
+        .tasks
+        .into_iter()
+        .filter(|t| t.status == "pending" && t.tries < MAX_TASK_TRIES)
+        .min_by_key(|t| (priority_rank(&t.priority), t.created_at, t.id.clone()))
+}
+
+/// Should BuffDeck dispatch the next task on its own this tick? `active` is
+/// away or night mode. `next_ms` is the earliest time for the next attempt.
+pub fn auto_dispatch_due(
+    now: i64,
+    next_ms: i64,
+    pending: usize,
+    idle_accounts: usize,
+    active: bool,
+) -> bool {
+    active && pending > 0 && idle_accounts > 0 && now >= next_ms
+}
+
+/// Prompt sent to an account that takes a dispatched task. It names the task
+/// and the exact commands that close it.
+#[cfg(test)]
+pub fn task_prompt(t: &Task) -> String {
+    task_prompt_with_memory(t, &[])
+}
+
+/// Like `task_prompt`, with up to three recent memory lines for context.
+pub fn task_prompt_with_memory(t: &Task, memory: &[String]) -> String {
+    let mut s = format!("Task {}: {}", t.id, t.title);
+    if !t.detail.trim().is_empty() {
+        s.push_str(&format!(". {}", t.detail.trim()));
+    }
+    if !memory.is_empty() {
+        let ctx: Vec<String> = memory.iter().take(3).map(|m| one_line(m, 90)).collect();
+        s.push_str(&format!(". Context from memory: {}", ctx.join(" | ")));
+    }
+    s.push_str(&format!(
+        ". Do this task now. When done, run: buffdeck-msg task done {} \"<one-line result>\". If blocked, run: buffdeck-msg task fail {} \"<why>\".",
+        t.id, t.id
+    ));
+    s
+}
+
+/// Claim a pending task for one account.
+pub fn claim(id: &str, account: &str, now: i64) -> Result<Task, String> {
+    let _guard = TASKS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let mut f = load_file();
+    let Some(t) = f.tasks.iter_mut().find(|t| t.id == id) else {
+        return Err("task not found".into());
+    };
+    if t.status != "pending" {
+        return Err("task not pending".into());
+    }
+    t.status = "claimed".into();
+    t.account = account.trim().chars().take(64).collect();
+    t.updated_at = now;
+    t.tries = t.tries.saturating_add(1);
+    let out = t.clone();
+    save_file(&f)?;
+    Ok(out)
+}
+
+/// Finish a claimed or pending task as done (ok = true) or failed.
+pub fn finish(id: &str, result: &str, ok: bool, now: i64) -> Result<Task, String> {
+    let _guard = TASKS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let mut f = load_file();
+    let Some(t) = f.tasks.iter_mut().find(|t| t.id == id) else {
+        return Err("task not found".into());
+    };
+    if t.status != "claimed" && t.status != "pending" {
+        return Err("task is already finished".into());
+    }
+    t.result = one_line(result, MAX_RESULT_CHARS);
+    t.status = if ok { "done".into() } else { "failed".into() };
+    t.updated_at = now;
+    let out = t.clone();
+    save_file(&f)?;
+    // Record the outcome in shared memory so the brain and other accounts see
+    // it without anyone calling `memory add`.
+    let from = if out.account.is_empty() {
+        "buffdeck".to_string()
+    } else {
+        out.account.clone()
+    };
+    let mut text = format!("task {} {}: {}", out.id, out.status, out.title);
+    if !out.result.is_empty() {
+        text.push_str(&format!(" — {}", out.result));
+    }
+    let _ = crate::memory::add("status", &out.project, &from, &text, now);
+    Ok(out)
+}
+
+/// Put a task back to pending and clear its account and result.
+pub fn reopen(id: &str, now: i64) -> Result<Task, String> {
+    let _guard = TASKS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let mut f = load_file();
+    let Some(t) = f.tasks.iter_mut().find(|t| t.id == id) else {
+        return Err("task not found".into());
+    };
+    t.status = "pending".into();
+    t.account.clear();
+    t.result.clear();
+    t.updated_at = now;
+    let out = t.clone();
+    save_file(&f)?;
+    Ok(out)
+}
+
+/// Delete a task.
+pub fn remove(id: &str) -> Result<(), String> {
+    let _guard = TASKS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let mut f = load_file();
+    let before = f.tasks.len();
+    f.tasks.retain(|t| t.id != id);
+    if f.tasks.len() == before {
+        return Err("task not found".into());
+    }
+    save_file(&f)
+}
+
+/// Pick the best account for the next task: a signed-in, not-busy slot with
+/// the lowest token use today. Ties go to the lowest slot. `None` when every
+/// account is offline or busy.
+pub fn pick_account(candidates: &[(usize, bool, bool, u64)]) -> Option<usize> {
+    candidates
+        .iter()
+        .filter(|(_, logged_in, busy, _)| *logged_in && !*busy)
+        .min_by_key(|(slot, _, _, tokens)| (*tokens, *slot))
+        .map(|(slot, _, _, _)| *slot)
+}
+
+#[cfg(test)]
+mod tests {
+    use super::*;
+
+    fn with_home<T>(tag: &str, f: impl FnOnce() -> T) -> T {
+        let _guard = crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner());
+        let home = std::env::temp_dir().join(format!(
+            "bd_autopilot_test_{}_{}_{}",
+            tag,
+            std::process::id(),
+            std::time::SystemTime::now()
+                .duration_since(std::time::UNIX_EPOCH)
+                .map(|d| d.as_nanos())
+                .unwrap_or(0)
+        ));
+        let _ = fs::remove_dir_all(&home);
+        fs::create_dir_all(&home).unwrap();
+        let prev = std::env::var_os("BUFFDECK_HOME");
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let out = f();
+        match prev {
+            Some(v) => unsafe { std::env::set_var("BUFFDECK_HOME", v) },
+            None => unsafe { std::env::remove_var("BUFFDECK_HOME") },
+        }
+        let _ = fs::remove_dir_all(&home);
+        out
+    }
+
+    #[test]
+    fn add_list_and_next_order() {
+        with_home("order", || {
+            let now = 1_700_000_000_000i64;
+            let a = add(" first task ", "do one\nthen two", "proj-a", "pc/a1", now).unwrap();
+            let b = add("second", "", "proj-b", "pc/a2", now + 1).unwrap();
+            assert_eq!(a.status, "pending");
+            assert_eq!(a.title, "first task");
+            assert_eq!(a.detail, "do one then two");
+            assert!(a.id.starts_with('t'));
+            assert_eq!(list(None, None).len(), 2);
+            assert_eq!(list(Some("PENDING"), None).len(), 2);
+            assert_eq!(list(Some("pending"), Some("proj-a")).len(), 1);
+            assert_eq!(list(None, Some("PROJ-A"))[0].id, a.id);
+            assert_eq!(b.title, "second");
+            assert_eq!(next_pending().unwrap().id, a.id);
+            // Empty title and whitespace title are refused.
+            assert!(
+                add("   ", "x", "", "", now)
+                    .unwrap_err()
+                    .contains("empty task title")
+            );
+        });
+    }
+
+    #[test]
+    fn claim_finish_reopen_and_remove() {
+        with_home("flow", || {
+            let now = 1_700_000_000_000i64;
+            let a = add("task a", "detail", "", "", now).unwrap();
+            let claimed = claim(&a.id, " a2 ", now + 1).unwrap();
+            assert_eq!(claimed.status, "claimed");
+            assert_eq!(claimed.account, "a2");
+            assert_eq!(claimed.tries, 1);
+            // A claimed task is not pending anymore.
+            assert!(
+                claim(&a.id, "a1", now + 2)
+                    .unwrap_err()
+                    .contains("not pending")
+            );
+            assert!(
+                claim("t999nope", "a1", now)
+                    .unwrap_err()
+                    .contains("not found")
+            );
+            let done = finish(&a.id, "all good\nand clean", true, now + 3).unwrap();
+            assert_eq!(done.status, "done");
+            assert_eq!(done.result, "all good and clean");
+            assert!(finish(&a.id, "x", true, now + 4).is_err());
+            // Reopen clears account and result and makes it pending again.
+            let re = reopen(&a.id, now + 5).unwrap();
+            assert_eq!(re.status, "pending");
+            assert!(re.account.is_empty());
+            assert!(re.result.is_empty());
+            assert_eq!(re.tries, 1);
+            let failed = finish(&re.id, "boom", false, now + 6).unwrap();
+            assert_eq!(failed.status, "failed");
+            assert_eq!(list(Some("failed"), None).len(), 1);
+            remove(&re.id).unwrap();
+            assert!(list(None, None).is_empty());
+            assert!(remove(&re.id).is_err());
+        });
+    }
+
+    #[test]
+    fn cap_keeps_active_work() {
+        with_home("cap", || {
+            let now = 1_700_000_000_000i64;
+            let mut first = None;
+            for i in 0..(MAX_TASKS + 5) {
+                let t = add(&format!("task {}", i), "", "", "", now + i as i64).unwrap();
+                if i == 0 {
+                    first = Some(t.clone());
+                }
+                if i < 10 {
+                    claim(&t.id, "a1", now + i as i64).unwrap();
+                    finish(&t.id, "ok", true, now + i as i64).unwrap();
+                }
+            }
+            let all = list(None, None);
+            assert_eq!(all.len(), MAX_TASKS);
+            // Pending and claimed tasks survive; the oldest finished ones are dropped first.
+            let first_id = first.unwrap().id;
+            assert!(!all.iter().any(|t| t.id == first_id));
+            assert_eq!(
+                all.iter().filter(|t| t.status == "pending").count(),
+                MAX_TASKS - 5
+            );
+            assert_eq!(all.last().unwrap().title, format!("task {}", MAX_TASKS + 4));
+        });
+    }
+
+    #[test]
+    fn pick_account_prefers_idle_lowest_tokens() {
+        let c = vec![
+            (0, true, false, 900u64),
+            (1, true, true, 0),
+            (2, true, false, 100),
+            (3, false, false, 0),
+        ];
+        assert_eq!(pick_account(&c), Some(2));
+        // Tie on tokens goes to the lowest slot.
+        let tie = vec![(3, true, false, 50u64), (1, true, false, 50)];
+        assert_eq!(pick_account(&tie), Some(1));
+        // Everyone offline or busy gives None.
+        assert_eq!(
+            pick_account(&[(0, true, true, 0), (1, false, false, 0)]),
+            None
+        );
+        assert_eq!(pick_account(&[]), None);
+    }
+
+    #[test]
+    fn concurrent_add_loses_no_tasks() {
+        with_home("concurrent", || {
+            let now = 1_700_000_000_000i64;
+            let mut handles = Vec::new();
+            for t in 0..8 {
+                handles.push(std::thread::spawn(move || {
+                    for i in 0..5 {
+                        add(
+                            &format!("from {}-{}", t, i),
+                            "",
+                            "",
+                            &format!("pc/a{}", t + 1),
+                            now + i as i64,
+                        )
+                        .unwrap();
+                    }
+                }));
+            }
+            for h in handles {
+                h.join().unwrap();
+            }
+            let all = list(None, None);
+            assert_eq!(all.len(), 40);
+            let mut titles: Vec<String> = all.into_iter().map(|t| t.title).collect();
+            titles.sort();
+            titles.dedup();
+            assert_eq!(titles.len(), 40);
+        });
+    }
+
+    #[test]
+    fn dispatch_skips_exhausted_tasks_and_records_memory() {
+        with_home("dispatch", || {
+            let now = 1_700_000_000_000i64;
+            let a = add_with_priority("retry me", "", "proj-x", "pc/a1", "normal", now).unwrap();
+            for i in 0..MAX_TASK_TRIES {
+                claim(&a.id, "a1", now + i as i64).unwrap();
+                reopen(&a.id, now + i as i64).unwrap();
+            }
+            // tries is now MAX_TASK_TRIES: dispatch skips it, it stays pending.
+            assert!(next_dispatchable().is_none());
+            assert!(next_pending().is_some());
+            let b = add_with_priority("fresh", "", "proj-x", "pc/a1", "low", now + 10).unwrap();
+            assert_eq!(next_dispatchable().unwrap().id, b.id);
+            // Finishing a task writes a status note to shared memory.
+            claim(&b.id, "a2", now + 11).unwrap();
+            finish(&b.id, "all good", true, now + 12).unwrap();
+            let notes = crate::memory::notes(Some("proj-x"), None, 5);
+            assert!(notes.iter().any(|n| {
+                n.text.contains(&format!("task {} done: fresh", b.id))
+                    && n.text.contains("all good")
+            }));
+            // auto_dispatch_due: needs active mode, pending work, an idle account, and time.
+            assert!(auto_dispatch_due(now, now, 1, 1, true));
+            assert!(!auto_dispatch_due(now, now + 1, 1, 1, true));
+            assert!(!auto_dispatch_due(now, now, 0, 1, true));
+            assert!(!auto_dispatch_due(now, now, 1, 0, true));
+            assert!(!auto_dispatch_due(now, now, 1, 1, false));
+            let p = task_prompt_with_memory(&b, &["decision: use hold".into()]);
+            assert!(p.contains("Context from memory: decision: use hold"));
+        });
+    }
+
+    #[test]
+    fn priority_orders_next_pending_and_prompt_names_close_commands() {
+        with_home("priority", || {
+            let now = 1_700_000_000_000i64;
+            let low = add_with_priority("low one", "", "", "pc/a1", "low", now).unwrap();
+            let normal =
+                add_with_priority("normal one", "", "", "pc/a1", "normal", now + 1).unwrap();
+            let high = add_with_priority("high one", "detail here", "", "pc/a1", "urgent", now + 2)
+                .unwrap();
+            assert_eq!(high.priority, "high");
+            assert_eq!(low.priority, "low");
+            assert_eq!(clean_priority("nonsense"), "normal");
+            // High goes first even when it is newest.
+            assert_eq!(next_pending().unwrap().id, high.id);
+            claim(&high.id, "a1", now + 3).unwrap();
+            // Then normal before low.
+            assert_eq!(next_pending().unwrap().id, normal.id);
+            claim(&normal.id, "a1", now + 4).unwrap();
+            assert_eq!(next_pending().unwrap().id, low.id);
+            let prompt = task_prompt(&high);
+            assert!(prompt.contains("Task "));
+            assert!(prompt.contains("high one"));
+            assert!(prompt.contains("detail here"));
+            assert!(prompt.contains(&format!("buffdeck-msg task done {}", high.id)));
+            assert!(prompt.contains(&format!("buffdeck-msg task fail {}", high.id)));
+        });
+    }
+}
diff --git a/src/brain.rs b/src/brain.rs
index 2268ad2..d8b0228 100644
--- a/src/brain.rs
+++ b/src/brain.rs
@@ -23,6 +23,8 @@ use crate::util::now_ms;
 
 /// Longest user instruction or queued brain prompt (characters).
 pub const MAX_BRAIN_TEXT_CHARS: usize = 2000;
+/// Minimum gap between two automatic task dispatches in away/night mode.
+const AUTO_DISPATCH_GAP_MS: i64 = 15_000;
 
 /// What BuffDeck wakes the brain chat for.
 #[derive(Clone, Debug, PartialEq, Eq)]
@@ -52,6 +54,20 @@ pub struct BrainContext {
     pub sleeping: bool,
     /// Night mode is on: the user is asleep and the brain works the task list.
     pub night: bool,
+    /// Pending tasks in the autopilot list.
+    pub tasks_pending: usize,
+    /// Claimed tasks in the autopilot list.
+    pub tasks_claimed: usize,
+    /// Title of the next pending task (highest priority, oldest first).
+    pub next_task: Option<String>,
+    /// Unread mail for the brain account.
+    pub mail_unread: usize,
+    /// Prompts waiting in the prompt queues across tabs.
+    pub queue_waiting: usize,
+    /// Signed-in accounts with no working chat, as `aN` labels.
+    pub idle_accounts: Vec<String>,
+    /// The newest memory notes, `kind: text`.
+    pub memory_recent: Vec<String>,
 }
 
 /// The extra chat tab reserved for the brain of `account` (its first extra
@@ -107,16 +123,24 @@ You coordinate the user's projects and BuffDeck chat tabs.
   folder and open it.
 - `buffdeck-msg projmap` — open or focus ProjMap.
 - `buffdeck-msg send-to-pc <path>` — put a folder on the Windows PC clipboard.
+- `buffdeck-msg task add <title> [--detail <text>] [--project P]` / `task list`
+  / `task next` / `task done <id> [result]` / `task fail <id> [why]` — the
+  shared task list. Claim the next task with `task next`, close it with
+  `task done`, and record the outcome in memory.
+- `buffdeck-msg memory add <kind> <text> [--project P]` / `memory read` /
+  `memory search <words>` — shared notes, decisions, status and handoffs.
+  Never store secrets in the task list or memory.
 - `buffdeck-msg brain status|idle|wake|away on|away off|ask \"text\"`.
 - `buffdeck-msg queue add [--tab N] \"text\"` — add a ready prompt to a tab's
   prompt queue (tabs are 1-based: a1=1, a2=2 …). For a prompt assist request,
   add each shaped prompt yourself with this command.
-- NIGHT MODE: when prompted that night mode is on, the user is asleep. Read
-  `<buffdeck repo>/docs/NIGHT-TASKS.md` and work through its tasks one at a
-  time with small safe steps. Check `buffdeck-msg mail read` and
-  `buffdeck-msg queue list`; dispatch work with send/ask. Never change
-  account, fleet, pairing, or remote-control settings and never approve
-  remote control.
+- NIGHT MODE: when prompted that night mode is on, the user is asleep. You
+  are the lead agent: read `NIGHT-TASKS.md` in this brain folder and work its
+  tasks one at a time with small safe steps; when none are left, keep the
+  user's projects moving with list, mail, bus, queue, send and ask. Keep
+  `MORNING.md` in this folder updated (done, running, what to check first).
+  Never change account, fleet, pairing, or remote-control settings and never
+  approve remote control.
 - You can also read and edit files inside project folders with your own tools.
 
 ## Rules
@@ -198,6 +222,27 @@ fn clip(s: &str, max: usize) -> String {
     out
 }
 
+/// Why a sleeping brain should wake, if anything new arrived since it went
+/// idle. `seen_*` are the counters saved when it went idle.
+pub fn wake_reason(
+    tasks_pending: usize,
+    mail_unread: usize,
+    bus_seq: u64,
+    seen_tasks: usize,
+    seen_mail: usize,
+    seen_bus: u64,
+) -> Option<&'static str> {
+    if tasks_pending > seen_tasks {
+        Some("new task")
+    } else if mail_unread > seen_mail {
+        Some("new mail")
+    } else if bus_seq > seen_bus {
+        Some("new bus message")
+    } else {
+        None
+    }
+}
+
 /// Build the one-line prompt typed into the brain chat. It stays single-line so
 /// the CLI submits it as one turn even when bracketed paste is off.
 pub fn build_prompt(prompt: &BrainPrompt, ctx: &BrainContext, tick: u32) -> String {
@@ -211,34 +256,72 @@ pub fn build_prompt(prompt: &BrainPrompt, ctx: &BrainContext, tick: u32) -> Stri
     } else {
         ctx.projects.join("; ")
     };
+    let mut work = format!(
+        "Work: tasks {} pending/{} claimed",
+        ctx.tasks_pending, ctx.tasks_claimed
+    );
+    if let Some(t) = &ctx.next_task {
+        work.push_str(&format!(" (next: \"{}\")", collapse(&clip(t, 44))));
+    }
+    work.push_str(&format!(
+        "; mail {} unread; queue {}; idle accounts {}",
+        ctx.mail_unread,
+        ctx.queue_waiting,
+        if ctx.idle_accounts.is_empty() {
+            "none".to_string()
+        } else {
+            ctx.idle_accounts.join(",")
+        }
+    ));
+    if !ctx.memory_recent.is_empty() {
+        let mem: Vec<String> = ctx
+            .memory_recent
+            .iter()
+            .take(2)
+            .map(|m| collapse(&clip(m, 48)))
+            .collect();
+        work.push_str(&format!("; memory: {}", mem.join(" | ")));
+    }
+    work.push('.');
     let state = format!(
-        "State: account {}; away {}; sleeping {}; live chats: {}; projects: {}.",
+        "State: account {}; away {}; sleeping {}; live chats: {}; projects: {}. {}",
         collapse(&ctx.account_name),
         if ctx.away { "on" } else { "off" },
         if ctx.sleeping { "yes" } else { "no" },
-        collapse(&clip(&tabs, 420)),
-        collapse(&clip(&projects, 220)),
+        collapse(&clip(&tabs, 340)),
+        collapse(&clip(&projects, 160)),
+        work,
     );
     match prompt {
         BrainPrompt::User(text) => {
             let text = collapse(text);
             format!(
-                "[BuffDeck brain · user] {} {} Do this now. Use buffdeck-msg (list, ask/send aN, open-folder, new-project, projmap, brain idle/wake/status) to coordinate work. Keep your reply short.",
+                "[BuffDeck brain · user] {} {} Do this now. Use buffdeck-msg (list, ask/send aN, open-folder, new-project, projmap, task dispatch, brain idle/wake/status) to coordinate work. Keep your reply short.",
                 // Keep room for the state block inside one compact line.
                 clip(&text, 900),
                 state
             )
         }
-        BrainPrompt::AwayTick => format!(
-            "[BuffDeck brain · away tick #{}] Away mode is on: the user is gone. {}{} Do the single most useful next step for these projects, or dispatch it with buffdeck-msg ask/send. Do not repeat work already in progress. If nothing is useful right now, run: buffdeck-msg brain idle. Keep your reply short.",
-            tick.max(1),
-            state,
-            if ctx.night {
-                " NIGHT MODE is on: the user is asleep. Check mail and the prompt queue, keep useful work going in small safe steps, and work through docs/NIGHT-TASKS.md."
+        BrainPrompt::AwayTick => {
+            let first = if ctx.tasks_pending > 0 {
+                "Start with buffdeck-msg task next (or task dispatch) for the queued task first;"
+            } else if ctx.mail_unread > 0 {
+                "Read buffdeck-msg mail read first;"
             } else {
-                ""
-            }
-        ),
+                "Check buffdeck-msg task next for a queued task first;"
+            };
+            format!(
+                "[BuffDeck brain · away tick #{}] Away mode is on: the user is gone. {}{} {} otherwise do the single most useful next step for these projects, or dispatch it with buffdeck-msg ask/send. Do not repeat work already in progress. If nothing is useful right now, run: buffdeck-msg brain idle. Keep your reply short.",
+                tick.max(1),
+                state,
+                first,
+                if ctx.night {
+                    " NIGHT MODE is on: the user is asleep. Lead the other agents: check mail, bus and the prompt queue, keep useful work going in safe steps, and keep NIGHT-TASKS.md and MORNING.md in this brain folder up to date."
+                } else {
+                    ""
+                }
+            )
+        }
     }
 }
 
@@ -278,7 +361,11 @@ impl AppView {
     pub fn brain_auto_candidate(&self) -> Option<usize> {
         let today = crate::stats::today_tokens_by_slot(&self.chats);
         let candidates: Vec<(usize, u64)> = (0..MAX_PROFILES)
-            .filter(|a| self.profiles.get(*a).is_some_and(|p| p.logged_in))
+            .filter(|a| {
+                self.settings.account_on(*a)
+                    && !self.settings.account_locked(*a)
+                    && self.profiles.get(*a).is_some_and(|p| p.logged_in)
+            })
             .map(|a| (a, today.get(a).copied().unwrap_or(0)))
             .collect();
         pick_auto_account(&candidates)
@@ -370,6 +457,20 @@ impl AppView {
                 break;
             }
         }
+        let tasks = crate::autopilot::list(None, None);
+        let tasks_pending = tasks.iter().filter(|t| t.status == "pending").count();
+        let tasks_claimed = tasks.iter().filter(|t| t.status == "claimed").count();
+        let next_task = crate::autopilot::next_pending().map(|t| t.title);
+        let mail_unread = crate::mail::unread_counts()
+            .get(account)
+            .copied()
+            .unwrap_or(0);
+        let queue_waiting: usize = self.prompt_queues.iter().map(|q| q.items.len()).sum();
+        let idle_accounts = self.idle_account_labels();
+        let memory_recent: Vec<String> = crate::memory::notes(None, None, 2)
+            .iter()
+            .map(|n| format!("{}: {}", n.kind, n.text))
+            .collect();
         BrainContext {
             account_name: self.brain_profile_name(account),
             tabs,
@@ -377,6 +478,13 @@ impl AppView {
             away: self.brain_away,
             sleeping: self.brain_sleeping,
             night: self.night_on,
+            tasks_pending,
+            tasks_claimed,
+            next_task,
+            mail_unread,
+            queue_waiting,
+            idle_accounts,
+            memory_recent,
         }
     }
 
@@ -387,6 +495,12 @@ impl AppView {
         let live = self.live.get(tab).and_then(|l| l.as_ref());
         let alive = live.is_some_and(|l| l.session.alive());
         let working = live.is_some_and(|l| l.working && l.session.alive());
+        let ctx = self.brain_context();
+        let night_left_ms = if self.night_on && self.night_started_ms > 0 {
+            (self.night_started_ms + crate::night::NIGHT_MAX_MS - now_ms()).max(0)
+        } else {
+            0
+        };
         json!({
             "ok": true,
             "enabled": self.settings.brain_enabled,
@@ -405,6 +519,16 @@ impl AppView {
             "ticks": self.brain_ticks,
             "last_prompt_ms": self.brain_last_prompt_ms,
             "note": self.brain_last_note,
+            "tasks_pending": ctx.tasks_pending,
+            "tasks_claimed": ctx.tasks_claimed,
+            "next_task": ctx.next_task,
+            "mail_unread": ctx.mail_unread,
+            "queue_waiting": ctx.queue_waiting,
+            "idle_accounts": ctx.idle_accounts,
+            "night_left_ms": night_left_ms,
+            "auto_dispatch": self.settings.auto_dispatch,
+            "night_schedule_start": self.settings.night_schedule_start,
+            "night_schedule_end": self.settings.night_schedule_end,
         })
     }
 
@@ -427,6 +551,14 @@ impl AppView {
 
     /// Refuse a logged-out account with one clear toast and note.
     fn brain_require_login(&mut self, account: usize, cx: &mut Context<Self>) -> bool {
+        if let Some(reason) = self.account_block_reason(account) {
+            self.toast(reason.clone(), pal().amber);
+            self.brain_last_note = reason.clone();
+            bd_log!(info, "brain", "blocked: {}", reason);
+            self.publish_brain_status();
+            cx.notify();
+            return false;
+        }
         if self.profiles.get(account).is_some_and(|p| p.logged_in) {
             return true;
         }
@@ -717,11 +849,136 @@ impl AppView {
         true
     }
 
+    /// Signed-in accounts with no working chat, as `aN` labels.
+    fn idle_account_labels(&self) -> Vec<String> {
+        let mut out = Vec::new();
+        for a in 0..MAX_PROFILES {
+            if !self.settings.account_on(a)
+                || self.settings.account_locked(a)
+                || !self.profiles.get(a).is_some_and(|p| p.logged_in)
+            {
+                continue;
+            }
+            let busy = account_tabs(a).any(|t| {
+                self.live
+                    .get(t)
+                    .and_then(|l| l.as_ref())
+                    .is_some_and(|l| l.session.alive() && l.working)
+            });
+            if !busy {
+                out.push(format!("a{}", a + 1));
+            }
+        }
+        out
+    }
+
+    /// Away/night auto-dispatch: BuffDeck sends the next pending task to an
+    /// idle signed-in account on its own, at most once per gap. Skips tasks
+    /// that used all their tries. Returns true when a task was dispatched.
+    pub fn tick_auto_dispatch(&mut self, now: i64, cx: &mut Context<Self>) -> bool {
+        if !self.settings.auto_dispatch || !self.settings.brain_enabled {
+            return false;
+        }
+        let active = self.brain_away || self.night_on;
+        if !active {
+            return false;
+        }
+        let pending = crate::autopilot::list(Some("pending"), None)
+            .iter()
+            .filter(|t| t.tries < crate::autopilot::MAX_TASK_TRIES)
+            .count();
+        let idle = self.idle_account_labels().len();
+        if !crate::autopilot::auto_dispatch_due(
+            now,
+            self.auto_dispatch_next_ms,
+            pending,
+            idle,
+            active,
+        ) {
+            return false;
+        }
+        self.auto_dispatch_next_ms = now + AUTO_DISPATCH_GAP_MS;
+        let out = self.control.handle_task_dispatch(None);
+        if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+            let task = &out["task"];
+            if !task.is_null() {
+                let id = task.get("id").and_then(|x| x.as_str()).unwrap_or("?");
+                let acct = out.get("account").and_then(|x| x.as_str()).unwrap_or("?");
+                let title = task.get("title").and_then(|x| x.as_str()).unwrap_or("");
+                self.brain_last_note = format!(
+                    "Auto-dispatched {} to {}: {}",
+                    id,
+                    acct,
+                    crate::util::one_line(title, 40)
+                );
+                bd_log!(info, "brain", "auto-dispatched task {} to {}", id, acct);
+                self.toast(
+                    format!(
+                        "Auto-dispatched {} to {}: {}",
+                        id,
+                        acct,
+                        crate::util::one_line(title, 40)
+                    ),
+                    pal().lime,
+                );
+                self.publish_brain_status();
+                cx.notify();
+                return true;
+            }
+        } else {
+            let err = out
+                .get("error")
+                .and_then(|x| x.as_str())
+                .unwrap_or("dispatch failed");
+            bd_log!(info, "brain", "auto-dispatch skipped: {}", err);
+        }
+        false
+    }
+
+    /// Brain dialog: turn auto-dispatch on or off.
+    pub fn brain_toggle_auto_dispatch(&mut self, cx: &mut Context<Self>) {
+        self.settings.auto_dispatch = !self.settings.auto_dispatch;
+        self.save_settings();
+        let on = self.settings.auto_dispatch;
+        let msg = if on {
+            "Auto-dispatch ON: away and night mode send tasks to idle accounts"
+        } else {
+            "Auto-dispatch OFF"
+        };
+        self.brain_last_note = msg.into();
+        bd_log!(
+            info,
+            "brain",
+            "auto-dispatch {}",
+            if on { "on" } else { "off" }
+        );
+        self.toast(msg, if on { pal().lime } else { pal().muted });
+        self.publish_brain_status();
+        cx.notify();
+    }
+
+    /// Counters used to wake a sleeping brain when new work arrives:
+    /// (pending tasks, unread mail for the brain account, bus head seq).
+    fn brain_work_snapshot(&self) -> (usize, usize, u64) {
+        let account = self.brain_account_index();
+        let tasks = crate::autopilot::list(Some("pending"), None).len();
+        let mail = crate::mail::unread_counts()
+            .get(account)
+            .copied()
+            .unwrap_or(0);
+        let bus = crate::bus::head_seq();
+        (tasks, mail, bus)
+    }
+
     /// Pause away ticks (also called by the brain itself).
     pub fn brain_idle(&mut self, cx: &mut Context<Self>) {
         if !self.settings.brain_enabled {
             return;
         }
+        let (tasks, mail, bus) = self.brain_work_snapshot();
+        self.brain_seen_tasks = tasks;
+        self.brain_seen_mail = mail;
+        self.brain_seen_bus = bus;
         self.brain_sleeping = true;
         self.brain_pending
             .retain(|q| matches!(q.prompt, BrainPrompt::User(_)));
@@ -754,6 +1011,56 @@ impl AppView {
         cx.notify();
     }
 
+    /// Brain dialog: wake a sleeping brain now.
+    pub fn brain_wake_now(&mut self, cx: &mut Context<Self>) {
+        if !self.settings.brain_enabled {
+            self.toast("Brain is off.", pal().muted);
+            return;
+        }
+        self.brain_sleeping = false;
+        if self.brain_away {
+            self.brain_next_tick_ms = now_ms() + 500;
+        }
+        self.brain_last_note = "Brain awake".into();
+        bd_log!(info, "brain", "woken from the brain dialog");
+        self.publish_brain_status();
+        self.toast("Brain awake.", pal().lime);
+        cx.notify();
+    }
+
+    /// Brain dialog: claim the next pending task and send it to the best idle
+    /// signed-in account.
+    pub fn brain_dispatch_next(&mut self, cx: &mut Context<Self>) {
+        let out = self.control.handle_task_dispatch(None);
+        if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+            let task = &out["task"];
+            if task.is_null() {
+                self.toast("No pending tasks.", pal().muted);
+            } else {
+                let id = task.get("id").and_then(|x| x.as_str()).unwrap_or("?");
+                let acct = out.get("account").and_then(|x| x.as_str()).unwrap_or("?");
+                let title = task.get("title").and_then(|x| x.as_str()).unwrap_or("");
+                self.toast(
+                    format!(
+                        "Dispatched {} to {}: {}",
+                        id,
+                        acct,
+                        crate::util::one_line(title, 40)
+                    ),
+                    pal().lime,
+                );
+            }
+        } else {
+            let err = out
+                .get("error")
+                .and_then(|x| x.as_str())
+                .unwrap_or("dispatch failed");
+            self.toast(format!("Task dispatch: {}", err), pal().amber);
+        }
+        self.publish_brain_status();
+        cx.notify();
+    }
+
     /// Send one instruction to the brain chat. With `focus`, the dialog closes
     /// on success and the brain chat is focused; without it the brain starts
     /// quietly and the user stays where they are (CLI calls).
@@ -949,6 +1256,47 @@ impl AppView {
                     let on = cmd.get("on").and_then(|v| v.as_bool()).unwrap_or(false);
                     self.night_set(on, cx);
                 }
+                "night-schedule" => {
+                    let start = cmd
+                        .get("start")
+                        .and_then(|v| v.as_str())
+                        .unwrap_or("")
+                        .to_string();
+                    let end = cmd
+                        .get("end")
+                        .and_then(|v| v.as_str())
+                        .unwrap_or("")
+                        .to_string();
+                    self.settings.night_schedule_start = start.clone();
+                    self.settings.night_schedule_end = end.clone();
+                    self.save_settings();
+                    self.night_sched_try_ms = 0;
+                    let msg = if start.is_empty() || end.is_empty() {
+                        "Night schedule off".to_string()
+                    } else {
+                        format!("Night schedule: {} → {} (local time)", start, end)
+                    };
+                    self.brain_last_note = msg.clone();
+                    bd_log!(info, "night", "{}", msg);
+                    self.toast(msg, pal().cyan);
+                    self.publish_brain_status();
+                    cx.notify();
+                }
+                "autodispatch" => {
+                    let on = cmd.get("on").and_then(|v| v.as_bool()).unwrap_or(true);
+                    self.settings.auto_dispatch = on;
+                    self.save_settings();
+                    let msg = if on {
+                        "Auto-dispatch ON"
+                    } else {
+                        "Auto-dispatch OFF"
+                    };
+                    self.brain_last_note = msg.into();
+                    bd_log!(info, "brain", "{}", msg);
+                    self.toast(msg, if on { pal().lime } else { pal().muted });
+                    self.publish_brain_status();
+                    cx.notify();
+                }
                 "away" => {
                     let on = cmd.get("on").and_then(|v| v.as_bool()).unwrap_or(false);
                     self.brain_set_away(on, cx);
@@ -993,6 +1341,9 @@ impl AppView {
     /// brain is off (a few bool checks and a small status publish).
     pub fn tick_brain(&mut self, now: i64, cx: &mut Context<Self>) -> bool {
         let mut changed = false;
+        if !self.brain_away {
+            self.brain_quota_hits = 0;
+        }
         if !self.settings.brain_enabled {
             if self.brain_away || self.brain_sleeping || !self.brain_pending.is_empty() {
                 self.brain_away = false;
@@ -1012,17 +1363,102 @@ impl AppView {
             .is_some_and(|l| l.session.alive());
         let tab_has_session = self.sessions.get(tab).and_then(|s| s.as_ref()).is_some();
 
-        // A brain chat that ends while away turns away mode off (no restart loop).
+        // Quota guard: when the brain screen shows a quota or rate-limit error
+        // on two ticks in a row, stop away and night ticks instead of retrying
+        // in a loop. A user instruction still wakes the brain.
+        if self.brain_away && tab_alive {
+            let quota = self
+                .live
+                .get(tab)
+                .and_then(|l| l.as_ref())
+                .map(|l| l.snapshot.text.as_str())
+                .and_then(quota_error_in);
+            if let Some(reason) = quota {
+                self.brain_quota_hits += 1;
+                if self.brain_quota_hits >= 2 {
+                    self.brain_away = false;
+                    self.brain_sleeping = false;
+                    self.brain_auto_started = false;
+                    self.brain_next_tick_ms = 0;
+                    self.brain_pending
+                        .retain(|q| matches!(q.prompt, BrainPrompt::User(_)));
+                    self.brain_last_note = format!("Brain paused: {} (quota guard)", reason);
+                    bd_log!(info, "brain", "paused away/night ticks: {}", reason);
+                    self.toast(
+                        format!("Brain paused: {}. Away mode is off.", reason),
+                        pal().amber,
+                    );
+                    if self.night_on {
+                        self.night_set(false, cx);
+                    }
+                    changed = true;
+                }
+            } else {
+                self.brain_quota_hits = 0;
+            }
+        }
+
+        // Auto-wake: a sleeping brain wakes when new work arrives (a pending
+        // task, unread mail for its account, or a new bus message).
+        if self.brain_away && self.brain_sleeping {
+            let (tasks, mail, bus) = self.brain_work_snapshot();
+            if let Some(reason) = wake_reason(
+                tasks,
+                mail,
+                bus,
+                self.brain_seen_tasks,
+                self.brain_seen_mail,
+                self.brain_seen_bus,
+            ) {
+                self.brain_sleeping = false;
+                self.brain_next_tick_ms = now + 500;
+                self.brain_last_note = format!("Brain woken: {}", reason);
+                bd_log!(info, "brain", "woken by {}", reason);
+                changed = true;
+            }
+        }
+
+        // A brain chat that ends while away turns away mode off (no restart
+        // loop), except in night mode: there BuffDeck restarts it a few times
+        // so one crash does not stop the whole night.
         if self.brain_away && !tab_alive && self.brain_auto_started && tab_has_session {
-            self.brain_away = false;
-            self.brain_sleeping = false;
-            self.brain_auto_started = false;
-            self.brain_next_tick_ms = 0;
-            self.brain_pending
-                .retain(|q| matches!(q.prompt, BrainPrompt::User(_)));
-            self.brain_last_note = "Brain chat ended; away mode off".into();
-            bd_log!(info, "brain", "away mode off: brain chat ended");
-            changed = true;
+            if self.night_on && self.night_restarts < crate::night::NIGHT_MAX_RESTARTS {
+                self.night_restarts += 1;
+                let n = self.night_restarts;
+                self.brain_clear_dead_tab(tab, cx);
+                self.brain_auto_started = false;
+                self.brain_sleeping = false;
+                self.brain_ticks = 0;
+                self.brain_quota_hits = 0;
+                self.brain_pending
+                    .retain(|q| matches!(q.prompt, BrainPrompt::User(_)));
+                self.brain_last_note = format!(
+                    "Night mode: restarting the brain chat ({}/{})",
+                    n,
+                    crate::night::NIGHT_MAX_RESTARTS
+                );
+                bd_log!(
+                    info,
+                    "brain",
+                    "night mode: brain chat ended; restart {}/{}",
+                    n,
+                    crate::night::NIGHT_MAX_RESTARTS
+                );
+                changed = true;
+            } else {
+                self.brain_away = false;
+                self.brain_sleeping = false;
+                self.brain_auto_started = false;
+                self.brain_next_tick_ms = 0;
+                self.brain_pending
+                    .retain(|q| matches!(q.prompt, BrainPrompt::User(_)));
+                self.brain_last_note = "Brain chat ended; away mode off".into();
+                bd_log!(info, "brain", "away mode off: brain chat ended");
+                if self.night_on {
+                    self.night_set(false, cx);
+                }
+                changed = true;
+            }
         }
 
         // Away mode: start (or restart a dead) brain chat quietly once per away
@@ -1213,11 +1649,31 @@ impl AppView {
     }
 }
 
+/// Return a short reason when the brain screen shows a quota or rate-limit
+/// error, so away and night ticks can stop instead of retrying in a loop.
+pub fn quota_error_in(text: &str) -> Option<&'static str> {
+    let lower = text.to_ascii_lowercase();
+    for (needle, reason) in [
+        ("usage limit", "usage limit reached"),
+        ("rate limit", "rate limit reached"),
+        ("too many requests", "too many requests"),
+        ("quota exceeded", "quota exceeded"),
+        ("out of credits", "out of credits"),
+        ("credit limit", "credit limit reached"),
+        ("limit reached", "limit reached"),
+    ] {
+        if lower.contains(needle) {
+            return Some(reason);
+        }
+    }
+    None
+}
+
 #[cfg(test)]
 mod tests {
     use super::{
         BrainContext, BrainPrompt, brain_tab_for, build_prompt, ensure_office, interval_ms,
-        parse_account_token, pick_auto_account, playbook,
+        parse_account_token, pick_auto_account, playbook, quota_error_in, wake_reason,
     };
     use crate::config::{EXTRA_CHAT_TABS, MAX_PROFILES, Settings};
 
@@ -1232,6 +1688,13 @@ mod tests {
             away: true,
             sleeping: false,
             night: false,
+            tasks_pending: 0,
+            tasks_claimed: 0,
+            next_task: None,
+            mail_unread: 0,
+            queue_waiting: 0,
+            idle_accounts: vec!["a2".into()],
+            memory_recent: Vec::new(),
         }
     }
 
@@ -1283,13 +1746,17 @@ mod tests {
         day.night = false;
         let day_prompt = build_prompt(&BrainPrompt::AwayTick, &day, 2);
         assert!(!day_prompt.contains("NIGHT MODE"));
-        assert!(day_prompt.len() < 1400, "day tick stays compact: {}", day_prompt.len());
+        assert!(
+            day_prompt.len() < 1400,
+            "day tick stays compact: {}",
+            day_prompt.len()
+        );
 
         let mut night = ctx();
         night.night = true;
         let night_prompt = build_prompt(&BrainPrompt::AwayTick, &night, 2);
         assert!(night_prompt.contains("NIGHT MODE is on"));
-        assert!(night_prompt.contains("docs/NIGHT-TASKS.md"));
+        assert!(night_prompt.contains("NIGHT-TASKS.md"));
         assert!(!night_prompt.contains('\n'), "prompt must be one line");
         assert!(
             night_prompt.len() < 1400,
@@ -1298,6 +1765,47 @@ mod tests {
         );
     }
 
+    #[test]
+    fn wake_reason_fires_only_on_new_work() {
+        assert_eq!(wake_reason(0, 0, 10, 0, 0, 10), None);
+        assert_eq!(wake_reason(1, 0, 10, 0, 0, 10), Some("new task"));
+        assert_eq!(wake_reason(0, 2, 10, 0, 1, 10), Some("new mail"));
+        assert_eq!(wake_reason(0, 0, 11, 0, 0, 10), Some("new bus message"));
+        // A task wins over mail and bus when several arrive together.
+        assert_eq!(wake_reason(2, 2, 12, 1, 1, 10), Some("new task"));
+        // Counters that went down (task done, mail read) do not wake.
+        assert_eq!(wake_reason(0, 0, 5, 3, 4, 10), None);
+    }
+
+    #[test]
+    fn prompt_carries_work_state_and_adapts_the_tick() {
+        let mut c = ctx();
+        c.tasks_pending = 2;
+        c.tasks_claimed = 1;
+        c.next_task = Some("Fix the login flow".into());
+        c.mail_unread = 3;
+        c.queue_waiting = 1;
+        c.idle_accounts = vec!["a2".into(), "a3".into()];
+        c.memory_recent = vec!["decision: use hold".into()];
+        let p = build_prompt(&BrainPrompt::AwayTick, &c, 1);
+        assert!(p.contains("tasks 2 pending/1 claimed"));
+        assert!(p.contains("next: \"Fix the login flow\""));
+        assert!(p.contains("mail 3 unread"));
+        assert!(p.contains("queue 1"));
+        assert!(p.contains("idle accounts a2,a3"));
+        assert!(p.contains("memory: decision: use hold"));
+        assert!(p.contains("Start with buffdeck-msg task next"));
+        assert!(p.len() < 1400, "tick stays compact: {}", p.len());
+        // No tasks, mail waiting: the tick points at mail first.
+        let mut m = ctx();
+        m.mail_unread = 2;
+        let pm = build_prompt(&BrainPrompt::AwayTick, &m, 1);
+        assert!(pm.contains("Read buffdeck-msg mail read first"));
+        // Nothing waiting: the tick keeps the generic task check.
+        let pn = build_prompt(&BrainPrompt::AwayTick, &ctx(), 1);
+        assert!(pn.contains("Check buffdeck-msg task next"));
+    }
+
     #[test]
     fn brain_prompt_clips_long_instructions_and_lists() {
         let mut c = ctx();
@@ -1327,7 +1835,11 @@ mod tests {
         assert!(!p.contains('\n'));
         assert!(p.len() < 900, "assist stays compact: {}", p.len());
         let long = super::prompt_assist_instruction("x", 1, &"word ".repeat(300));
-        assert!(long.len() < 900, "long assist stays compact: {}", long.len());
+        assert!(
+            long.len() < 900,
+            "long assist stays compact: {}",
+            long.len()
+        );
         assert!(long.contains('…'));
     }
 
@@ -1390,6 +1902,31 @@ mod tests {
         unsafe { std::env::remove_var("BUFFDECK_BRAIN_TICK_MS") };
     }
 
+    #[test]
+    fn quota_errors_are_detected_and_normal_text_is_not() {
+        assert_eq!(
+            quota_error_in("Error: usage limit reached for today"),
+            Some("usage limit reached")
+        );
+        assert_eq!(
+            quota_error_in("429 Too Many Requests"),
+            Some("too many requests")
+        );
+        assert_eq!(
+            quota_error_in("You are out of credits"),
+            Some("out of credits")
+        );
+        assert_eq!(
+            quota_error_in("quota exceeded, try later"),
+            Some("quota exceeded")
+        );
+        assert_eq!(quota_error_in("Away tick #3 sent"), None);
+        assert_eq!(
+            quota_error_in("move a task after a limit or quota error"),
+            None
+        );
+    }
+
     #[test]
     fn office_folder_has_the_playbook() {
         let _env_guard = crate::util::TEST_ENV_LOCK
diff --git a/src/bus.rs b/src/bus.rs
index 04a61be..9fa3a04 100644
--- a/src/bus.rs
+++ b/src/bus.rs
@@ -9,6 +9,11 @@
 use serde::{Deserialize, Serialize};
 use std::fs;
 use std::path::PathBuf;
+use std::sync::Mutex;
+
+/// One process-wide lock for every bus read-modify-write, so concurrent
+/// requests (fleet threads, local ctl threads) never overwrite each other.
+static BUS_LOCK: Mutex<()> = Mutex::new(());
 
 /// Longest bus text (one line, same limit as agent messages).
 pub const MAX_BUS_TEXT: usize = 2000;
@@ -102,6 +107,7 @@ pub fn append(id: &str, topic: &str, from: &str, text: &str, at: i64) -> Result<
         return Err("empty bus text".into());
     }
     let from: String = from.trim().chars().take(80).collect();
+    let _guard = BUS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
     let mut f = load_file();
     let id = if id.trim().is_empty() {
         let r = crate::peers::random_bytes(4);
@@ -234,7 +240,10 @@ mod tests {
             assert!(append("", "build", "pc-a/a1", "   ", now + 4).is_err());
             assert!(append("", "!!!", "pc-a/a1", "x", now + 4).is_err());
             assert_eq!(clean_topic(" Build-2 ").unwrap(), "build-2");
-            assert_eq!(clean_topic("a".repeat(80).as_str()).unwrap().len(), MAX_TOPIC_CHARS);
+            assert_eq!(
+                clean_topic("a".repeat(80).as_str()).unwrap().len(),
+                MAX_TOPIC_CHARS
+            );
         });
     }
 
@@ -298,4 +307,39 @@ mod tests {
             assert_eq!(evs.last().unwrap().text, format!("e{}", MAX_BUS_EVENTS + 4));
         });
     }
+
+    #[test]
+    fn concurrent_append_loses_no_events() {
+        with_home("concurrent", || {
+            let now = 1_700_000_000_000i64;
+            let mut handles = Vec::new();
+            for t in 0..8u64 {
+                handles.push(std::thread::spawn(move || {
+                    for i in 0..5u64 {
+                        append(
+                            "",
+                            "general",
+                            &format!("pc-a/t{}", t),
+                            &format!("ev-{}-{}", t, i),
+                            now + (t * 5 + i) as i64,
+                        )
+                        .unwrap();
+                    }
+                }));
+            }
+            for h in handles {
+                h.join().unwrap();
+            }
+            let evs = events();
+            assert_eq!(evs.len(), 40);
+            let seqs: Vec<u64> = evs.iter().map(|e| e.seq).collect();
+            assert_eq!(seqs, (1..=40).collect::<Vec<u64>>());
+            for t in 0..8u64 {
+                for i in 0..5u64 {
+                    let want = format!("ev-{}-{}", t, i);
+                    assert!(evs.iter().any(|e| e.text == want), "missing {}", want);
+                }
+            }
+        });
+    }
 }
diff --git a/src/checks.rs b/src/checks.rs
index 3a7204c..2f085bf 100644
--- a/src/checks.rs
+++ b/src/checks.rs
@@ -62,10 +62,27 @@ impl CheckRow {
 }
 
 fn is_executable(path: &Path) -> bool {
-    use std::os::unix::fs::PermissionsExt;
-    fs::metadata(path)
-        .map(|m| m.is_file() && m.permissions().mode() & 0o111 != 0)
-        .unwrap_or(false)
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::PermissionsExt;
+        fs::metadata(path)
+            .map(|m| m.is_file() && m.permissions().mode() & 0o111 != 0)
+            .unwrap_or(false)
+    }
+    #[cfg(not(unix))]
+    {
+        let ok_ext = path
+            .extension()
+            .and_then(|e| e.to_str())
+            .map(|e| {
+                matches!(
+                    e.to_ascii_lowercase().as_str(),
+                    "exe" | "cmd" | "bat" | "com"
+                )
+            })
+            .unwrap_or(false);
+        path.is_file() && ok_ext
+    }
 }
 
 /// PID of a live BuffDeck that holds `instance.lock`, if any.
diff --git a/src/claims.rs b/src/claims.rs
new file mode 100644
index 0000000..e939ff5
--- /dev/null
+++ b/src/claims.rs
@@ -0,0 +1,338 @@
+//! Shared file claims with expiry: one agent claims a file path before it
+//! edits, and another agent sees who holds it. Claims expire on their own so a
+//! dead agent never blocks work for long. Local file plus the control/helper
+//! layer; nothing here starts a chat, types a prompt, or calls an LLM.
+
+use serde::{Deserialize, Serialize};
+use std::fs;
+use std::path::PathBuf;
+use std::sync::Mutex;
+
+/// One process-wide lock for every claims read-modify-write.
+static CLAIMS_LOCK: Mutex<()> = Mutex::new(());
+
+/// Longest stored path.
+pub const MAX_CLAIM_CHARS: usize = 200;
+/// Default claim length (10 minutes).
+pub const DEFAULT_CLAIM_TTL_MS: i64 = 600_000;
+/// Longest claim length (4 hours).
+pub const MAX_CLAIM_TTL_MS: i64 = 4 * 60 * 60 * 1000;
+
+#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
+pub struct Claim {
+    pub path: String,
+    pub owner: String,
+    #[serde(default)]
+    pub note: String,
+    pub since_ms: i64,
+    pub until_ms: i64,
+}
+
+#[derive(Clone, Debug, Default, Serialize, Deserialize)]
+struct ClaimFile {
+    #[serde(default)]
+    claims: Vec<Claim>,
+}
+
+pub fn claims_path() -> PathBuf {
+    crate::config::buffdeck_home().join("claims.json")
+}
+
+fn load_file() -> ClaimFile {
+    let Ok(text) = fs::read_to_string(claims_path()) else {
+        return ClaimFile::default();
+    };
+    serde_json::from_str::<ClaimFile>(&text).unwrap_or_default()
+}
+
+fn save_file(f: &ClaimFile) -> Result<(), String> {
+    let path = claims_path();
+    if let Some(parent) = path.parent() {
+        fs::create_dir_all(parent).map_err(|e| e.to_string())?;
+    }
+    let body = serde_json::to_string_pretty(f).map_err(|e| e.to_string())?;
+    let tmp = path.with_extension(format!("json.tmp.{}", std::process::id()));
+    fs::write(&tmp, body.as_bytes()).map_err(|e| e.to_string())?;
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::PermissionsExt;
+        let _ = fs::set_permissions(&tmp, fs::Permissions::from_mode(0o600));
+    }
+    fs::rename(&tmp, &path).map_err(|e| {
+        let _ = fs::remove_file(&tmp);
+        e.to_string()
+    })
+}
+
+/// Clean a claim path: trim, forward slashes, no leading `./`, no duplicate or
+/// trailing slashes, at most MAX_CLAIM_CHARS chars.
+pub fn clean_path(raw: &str) -> String {
+    let mut s: String = raw
+        .trim()
+        .replace('\\', "/")
+        .chars()
+        .take(MAX_CLAIM_CHARS.saturating_mul(2))
+        .collect();
+    while let Some(rest) = s.strip_prefix("./") {
+        s = rest.to_string();
+    }
+    while s.contains("//") {
+        s = s.replace("//", "/");
+    }
+    let s = s.trim_end_matches('/').to_string();
+    s.chars().take(MAX_CLAIM_CHARS).collect()
+}
+
+fn clean_owner(raw: &str) -> String {
+    raw.trim().chars().take(80).collect()
+}
+
+/// Claim a path for `owner` until `now + ttl_ms`. Refused when another owner
+/// holds an active claim for the same clean path. The same owner renews.
+pub fn claim(path: &str, owner: &str, note: &str, now: i64, ttl_ms: i64) -> Result<Claim, String> {
+    let _guard = CLAIMS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let path = clean_path(path);
+    if path.is_empty() {
+        return Err("empty claim path".into());
+    }
+    let owner = clean_owner(owner);
+    if owner.is_empty() {
+        return Err("claim needs an owner".into());
+    }
+    let ttl = ttl_ms.clamp(1_000, MAX_CLAIM_TTL_MS);
+    let note: String = note.trim().chars().take(MAX_CLAIM_CHARS).collect();
+    let mut f = load_file();
+    f.claims.retain(|c| c.until_ms > now);
+    if let Some(existing) = f.claims.iter_mut().find(|c| c.path == path) {
+        if clean_owner(&existing.owner) != owner {
+            return Err(format!("{} is claimed by {}", path, existing.owner));
+        }
+        existing.until_ms = now.saturating_add(ttl);
+        if !note.is_empty() {
+            existing.note = note;
+        }
+        let out = existing.clone();
+        f.claims.sort_by(|a, b| a.path.cmp(&b.path));
+        save_file(&f)?;
+        return Ok(out);
+    }
+    let c = Claim {
+        path,
+        owner,
+        note,
+        since_ms: now,
+        until_ms: now.saturating_add(ttl),
+    };
+    f.claims.push(c.clone());
+    f.claims.sort_by(|a, b| a.path.cmp(&b.path));
+    save_file(&f)?;
+    Ok(c)
+}
+
+/// Release a path if `owner` holds an active claim for it.
+pub fn release(path: &str, owner: &str, now: i64) -> bool {
+    let _guard = CLAIMS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let path = clean_path(path);
+    let owner = clean_owner(owner);
+    if path.is_empty() || owner.is_empty() {
+        return false;
+    }
+    let mut f = load_file();
+    let before = f.claims.len();
+    let mut removed = false;
+    f.claims.retain(|c| {
+        let live = c.until_ms > now;
+        let mine = c.path == path && clean_owner(&c.owner) == owner;
+        if live && mine {
+            removed = true;
+        }
+        !(live && mine)
+    });
+    if f.claims.len() != before || f.claims.iter().any(|c| c.until_ms <= now) {
+        let _ = save_file(&f);
+    }
+    removed
+}
+
+/// Active claims at `now`, sorted by path. Expired claims are dropped on disk.
+pub fn active(now: i64) -> Vec<Claim> {
+    let _guard = CLAIMS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let mut f = load_file();
+    let before = f.claims.len();
+    f.claims.retain(|c| c.until_ms > now);
+    if f.claims.len() != before {
+        let _ = save_file(&f);
+    }
+    f.claims.sort_by(|a, b| a.path.cmp(&b.path));
+    f.claims
+}
+
+/// Active claim for `path`, if any.
+#[allow(dead_code)] // public helper for callers that check a path before editing
+pub fn owner_of(path: &str, now: i64) -> Option<Claim> {
+    let _guard = CLAIMS_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let path = clean_path(path);
+    if path.is_empty() {
+        return None;
+    }
+    load_file()
+        .claims
+        .into_iter()
+        .find(|c| c.path == path && c.until_ms > now)
+}
+
+#[cfg(test)]
+mod tests {
+    use super::*;
+
+    fn with_home<T>(tag: &str, f: impl FnOnce() -> T) -> T {
+        let _guard = crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner());
+        let home = std::env::temp_dir().join(format!(
+            "bd_claims_test_{}_{}_{}",
+            tag,
+            std::process::id(),
+            std::time::SystemTime::now()
+                .duration_since(std::time::UNIX_EPOCH)
+                .map(|d| d.as_nanos())
+                .unwrap_or(0)
+        ));
+        let _ = fs::remove_dir_all(&home);
+        fs::create_dir_all(&home).unwrap();
+        let prev = std::env::var_os("BUFFDECK_HOME");
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let out = f();
+        match prev {
+            Some(v) => unsafe { std::env::set_var("BUFFDECK_HOME", v) },
+            None => unsafe { std::env::remove_var("BUFFDECK_HOME") },
+        }
+        let _ = fs::remove_dir_all(&home);
+        out
+    }
+
+    #[test]
+    fn claim_blocks_other_owner_and_same_owner_renews() {
+        with_home("basic", || {
+            let now = 1_700_000_000_000i64;
+            assert!(active(now).is_empty());
+            let c = claim(
+                "src/app.rs",
+                "linux/a1",
+                "layout",
+                now,
+                DEFAULT_CLAIM_TTL_MS,
+            )
+            .unwrap();
+            assert_eq!(c.path, "src/app.rs");
+            assert_eq!(c.owner, "linux/a1");
+            assert_eq!(c.note, "layout");
+            assert_eq!(c.since_ms, now);
+            assert_eq!(c.until_ms, now + DEFAULT_CLAIM_TTL_MS);
+            // Another owner is refused and the message names the holder.
+            let err = claim(
+                "src/app.rs",
+                "windows/a2",
+                "",
+                now + 1_000,
+                DEFAULT_CLAIM_TTL_MS,
+            )
+            .unwrap_err();
+            assert!(err.contains("is claimed by linux/a1"), "{}", err);
+            // Same owner renews: since_ms stays, until_ms extends.
+            let c2 = claim("src/app.rs", "linux/a1", "", now + 5_000, 30_000).unwrap();
+            assert_eq!(c2.since_ms, now);
+            assert_eq!(c2.until_ms, now + 5_000 + 30_000);
+            assert_eq!(c2.note, "layout");
+            // After expiry another owner may claim.
+            let later = now + 5_000 + 30_000 + 1;
+            assert_eq!(owner_of("src/app.rs", later), None);
+            let c3 = claim("src/app.rs", "windows/a2", "take over", later, 10_000).unwrap();
+            assert_eq!(c3.owner, "windows/a2");
+            assert_eq!(active(later).len(), 1);
+            // Release only works for the owner.
+            assert!(!release("src/app.rs", "linux/a1", later + 1));
+            assert!(release("src/app.rs", "windows/a2", later + 1));
+            assert!(active(later + 1).is_empty());
+        });
+    }
+
+    #[test]
+    fn path_cleaning_and_refusals() {
+        with_home("paths", || {
+            let now = 1_700_000_000_000i64;
+            assert_eq!(clean_path("  ./src//app.rs/ "), "src/app.rs");
+            assert_eq!(clean_path(".\\src\\views\\deck.rs"), "src/views/deck.rs");
+            assert_eq!(clean_path("././a//b/"), "a/b");
+            assert_eq!(clean_path("   "), "");
+            assert_eq!(
+                clean_path(&"a".repeat(400)).chars().count(),
+                MAX_CLAIM_CHARS
+            );
+            // Same path written two ways is one claim.
+            let _ = claim("./src//app.rs", "linux/a1", "", now, 60_000).unwrap();
+            let err = claim("src/app.rs/", "windows/a2", "", now + 1, 60_000).unwrap_err();
+            assert!(err.contains("claimed by linux/a1"), "{}", err);
+            assert!(claim("   ", "linux/a1", "", now, 60_000).is_err());
+            assert!(claim("src/x.rs", "  ", "", now, 60_000).is_err());
+            // Tiny TTL clamps up to 1s; huge TTL clamps to the max.
+            let c = claim("big.rs", "linux/a1", "", now, i64::MAX).unwrap();
+            assert_eq!(c.until_ms, now + MAX_CLAIM_TTL_MS);
+            let c = claim("small.rs", "linux/a1", "", now, 1).unwrap();
+            assert_eq!(c.until_ms, now + 1_000);
+        });
+    }
+
+    #[test]
+    fn active_sorts_and_drops_expired() {
+        with_home("active", || {
+            let now = 1_700_000_000_000i64;
+            let _ = claim("z.rs", "linux/a1", "", now, 60_000).unwrap();
+            let _ = claim("a.rs", "linux/a2", "", now, 10_000).unwrap();
+            let _ = claim("m.rs", "linux/a3", "", now, 60_000).unwrap();
+            let list = active(now + 1);
+            let paths: Vec<&str> = list.iter().map(|c| c.path.as_str()).collect();
+            assert_eq!(paths, vec!["a.rs", "m.rs", "z.rs"]);
+            // After a.rs expires only the two live claims remain.
+            let list = active(now + 20_000);
+            let paths: Vec<&str> = list.iter().map(|c| c.path.as_str()).collect();
+            assert_eq!(paths, vec!["m.rs", "z.rs"]);
+        });
+    }
+
+    #[test]
+    fn concurrent_claim_same_path_has_one_winner() {
+        with_home("race", || {
+            let now = 1_700_000_000_000i64;
+            let home = crate::config::buffdeck_home();
+            let handles: Vec<_> = (0..8)
+                .map(|i| {
+                    let home = home.clone();
+                    std::thread::spawn(move || {
+                        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+                        claim(
+                            "src/shared.rs",
+                            &format!("agent-{}", i),
+                            "",
+                            now,
+                            DEFAULT_CLAIM_TTL_MS,
+                        )
+                        .is_ok()
+                    })
+                })
+                .collect();
+            let wins: usize = handles
+                .into_iter()
+                .map(|h| h.join().unwrap())
+                .filter(|ok| *ok)
+                .count();
+            assert_eq!(wins, 1, "exactly one owner wins a path race");
+            let list = active(now + 1);
+            assert_eq!(list.len(), 1);
+            assert_eq!(list[0].path, "src/shared.rs");
+            // The file is still valid JSON and the winner can renew.
+            let winner = list[0].owner.clone();
+            assert!(claim("src/shared.rs", &winner, "", now + 1, DEFAULT_CLAIM_TTL_MS).is_ok());
+        });
+    }
+}
diff --git a/src/cli_release.rs b/src/cli_release.rs
index 2978e3c..4103034 100644
--- a/src/cli_release.rs
+++ b/src/cli_release.rs
@@ -172,9 +172,7 @@ pub fn detect_version(cli_bin: &Path) -> Option<String> {
         Ok(out) => out,
         Err(_) => {
             if !handle.is_finished() {
-                unsafe {
-                    libc::kill(pid as i32, libc::SIGKILL);
-                }
+                crate::platform::kill_pid(pid);
             }
             let _ = handle.join();
             return None;
@@ -330,12 +328,12 @@ pub fn rollback(cli_bin: &Path) -> Result<(), String> {
 #[cfg(test)]
 mod tests {
     use super::*;
-    use std::os::unix::fs::PermissionsExt;
 
+    #[cfg(unix)]
     fn script(dir: &Path, name: &str, body: &str) -> PathBuf {
         let p = dir.join(name);
         std::fs::write(&p, body).unwrap();
-        std::fs::set_permissions(&p, std::fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(&p);
         p
     }
 
@@ -412,6 +410,7 @@ mod tests {
         );
     }
 
+    #[cfg(unix)]
     #[test]
     fn detect_version_runs_the_binary() {
         let d = tmp("detect");
@@ -429,6 +428,7 @@ mod tests {
         let _ = std::fs::remove_dir_all(&d);
     }
 
+    #[cfg(unix)]
     #[test]
     fn cached_version_reuses_cache_and_refreshes() {
         let d = tmp("cache");
@@ -475,7 +475,7 @@ mod tests {
             ),
         )
         .unwrap();
-        std::fs::set_permissions(&cli, std::fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(&cli);
         assert_eq!(
             cached_version(&cache, &cli, 10_000, 12_500),
             Some("v0.2.40".to_string())
@@ -510,13 +510,13 @@ mod tests {
         let cli = d.join("freebuff");
         let new_bin = d.join("freebuff.new");
         std::fs::write(&cli, b"old").unwrap();
-        std::fs::set_permissions(&cli, std::fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(&cli);
         assert_eq!(prev_path(&cli), d.join("freebuff.prev"));
         // Missing new binary is refused and changes nothing.
         assert!(swap_with_prev(&new_bin, &cli).is_err());
         assert_eq!(std::fs::read(&cli).unwrap(), b"old");
         std::fs::write(&new_bin, b"new").unwrap();
-        std::fs::set_permissions(&new_bin, std::fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(&new_bin);
         swap_with_prev(&new_bin, &cli).unwrap();
         assert_eq!(std::fs::read(&cli).unwrap(), b"new");
         assert_eq!(std::fs::read(prev_path(&cli)).unwrap(), b"old");
diff --git a/src/config.rs b/src/config.rs
index c78177c..3a54ea8 100644
--- a/src/config.rs
+++ b/src/config.rs
@@ -5,6 +5,8 @@ use std::path::{Path, PathBuf};
 
 pub const VERSION: &str = env!("CARGO_PKG_VERSION");
 pub const MAX_PROFILES: usize = 4;
+/// Accounts that can be on at the same time (normal use is two accounts).
+pub const MAX_ENABLED_ACCOUNTS: usize = 2;
 /// Pseudo-slot for chats from the Freebuff desktop app (unified into history and stats).
 pub const DESKTOP_SLOT: usize = MAX_PROFILES;
 pub const PROFILE_INPUT_IDS: [&str; MAX_PROFILES] =
@@ -111,6 +113,13 @@ pub struct Settings {
     /// Pair with other BuffDeck PCs on the LAN automatically (no code). Off: manual pairing only.
     pub auto_pair: bool,
     pub profile_names: Vec<String>,
+    /// Account slots that are on. Accounts 1 and 2 are on by default; accounts 3
+    /// and 4 are opt-in (off, greyed out). At most `MAX_ENABLED_ACCOUNTS` are on.
+    #[serde(default = "default_enabled_accounts")]
+    pub enabled_accounts: [bool; MAX_PROFILES],
+    /// Optional lock: this account slot cannot start or get messages until unlocked.
+    #[serde(default)]
+    pub locked_account: Option<usize>,
     /// Old shared LAN message key. Migrated once into `peers.json` as the paired
     /// peer `legacy`; omitted from settings.json when empty.
     #[serde(skip_serializing_if = "String::is_empty")]
@@ -155,6 +164,15 @@ pub struct Settings {
     /// Seconds between away heartbeat prompts while the brain is idle.
     #[serde(default = "default_brain_interval_secs")]
     pub brain_interval_secs: u64,
+    /// Away/night mode: BuffDeck dispatches pending tasks to idle accounts on
+    /// its own (default on).
+    #[serde(default = "default_true")]
+    pub auto_dispatch: bool,
+    /// Scheduled night mode: local `HH:MM` start and end (empty = off).
+    #[serde(default)]
+    pub night_schedule_start: String,
+    #[serde(default)]
+    pub night_schedule_end: String,
     /// Opt-in prompt queue (v10). Off by default: live tabs keep normal
     /// terminal typing. On: the PROMPT QUEUE panel holds prompts and sends one
     /// after each turn finishes.
@@ -174,6 +192,15 @@ fn default_brain_interval_secs() -> u64 {
     DEFAULT_BRAIN_INTERVAL_SECS
 }
 
+fn default_true() -> bool {
+    true
+}
+
+/// Accounts 1 and 2 are on by default; accounts 3 and 4 are opt-in.
+fn default_enabled_accounts() -> [bool; MAX_PROFILES] {
+    [true, true, false, false]
+}
+
 impl Default for Settings {
     fn default() -> Self {
         Self {
@@ -185,6 +212,8 @@ impl Default for Settings {
             removed_peers: Vec::new(),
             auto_pair: true,
             profile_names: Vec::new(),
+            enabled_accounts: default_enabled_accounts(),
+            locked_account: None,
             msg_key: String::new(),
             hide_fleet_prompts: false,
             layout: LayoutCfg::default(),
@@ -203,6 +232,9 @@ impl Default for Settings {
             brain_account: 0,
             brain_auto: false,
             brain_interval_secs: DEFAULT_BRAIN_INTERVAL_SECS,
+            auto_dispatch: true,
+            night_schedule_start: String::new(),
+            night_schedule_end: String::new(),
             queue_enabled: false,
             more_accounts: false,
         }
@@ -210,9 +242,19 @@ impl Default for Settings {
 }
 
 pub fn home_dir() -> PathBuf {
-    std::env::var_os("HOME")
-        .map(PathBuf::from)
-        .unwrap_or_else(|| PathBuf::from("/"))
+    if let Some(v) = std::env::var_os("HOME")
+        && !v.is_empty()
+    {
+        return PathBuf::from(v);
+    }
+    // Windows desktop launches have no HOME; use the profile folder.
+    #[cfg(windows)]
+    if let Some(v) = std::env::var_os("USERPROFILE")
+        && !v.is_empty()
+    {
+        return PathBuf::from(v);
+    }
+    PathBuf::from("/")
 }
 
 pub fn buffdeck_home() -> PathBuf {
@@ -249,6 +291,7 @@ pub fn load_settings() -> Settings {
         s.fleet_port = DEFAULT_FLEET_PORT;
     }
     sanitize_brain_settings(&mut s);
+    sanitize_account_settings(&mut s);
     migrate_layout(&mut s, had_layout_version);
     s
 }
@@ -264,6 +307,40 @@ fn sanitize_brain_settings(s: &mut Settings) {
         .clamp(MIN_BRAIN_INTERVAL_SECS, MAX_BRAIN_INTERVAL_SECS);
 }
 
+/// Keep at most `MAX_ENABLED_ACCOUNTS` accounts on; drop a lock on an off slot.
+fn sanitize_account_settings(s: &mut Settings) {
+    let mut on = 0usize;
+    for enabled in s.enabled_accounts.iter_mut() {
+        if *enabled {
+            on += 1;
+            if on > MAX_ENABLED_ACCOUNTS {
+                *enabled = false;
+            }
+        }
+    }
+    if s.locked_account
+        .is_some_and(|slot| slot >= MAX_PROFILES || !s.enabled_accounts[slot])
+    {
+        s.locked_account = None;
+    }
+    // An off account must not stay the brain account (no background use).
+    if s.brain_enabled && !s.enabled_accounts[s.brain_account.min(MAX_PROFILES - 1)] {
+        s.brain_enabled = false;
+    }
+}
+
+impl Settings {
+    /// True when an account slot is on (not greyed out).
+    pub fn account_on(&self, slot: usize) -> bool {
+        slot < MAX_PROFILES && self.enabled_accounts.get(slot).copied().unwrap_or(false)
+    }
+
+    /// True when an on account slot is locked.
+    pub fn account_locked(&self, slot: usize) -> bool {
+        self.account_on(slot) && self.locked_account == Some(slot)
+    }
+}
+
 /// Migrate old sidebar layouts and drop unknown panel ids.
 fn migrate_layout(s: &mut Settings, had_layout_version: bool) {
     // One-time migration to the calmer default layout. Reset the version so
@@ -341,6 +418,11 @@ pub fn hostname() -> String {
     {
         return v.trim().to_string();
     }
+    if let Ok(v) = std::env::var("COMPUTERNAME")
+        && !v.trim().is_empty()
+    {
+        return v.trim().to_string();
+    }
     for p in ["/proc/sys/kernel/hostname", "/etc/hostname"] {
         if let Ok(t) = fs::read_to_string(p) {
             let t = t.trim();
@@ -414,7 +496,18 @@ pub fn cli_bin() -> PathBuf {
     {
         return PathBuf::from(v);
     }
-    default_cli_dir().join("freebuff")
+    let p = default_cli_dir().join("freebuff");
+    if p.is_file() {
+        return p;
+    }
+    #[cfg(windows)]
+    {
+        let exe = default_cli_dir().join("freebuff.exe");
+        if exe.is_file() {
+            return exe;
+        }
+    }
+    p
 }
 
 pub fn cli_installed() -> bool {
@@ -525,7 +618,7 @@ pub fn clean_cwd(input: &str) -> String {
         s = home_dir().join(rest).to_string_lossy().to_string();
     }
     let p = PathBuf::from(&s);
-    let p = fs::canonicalize(&p).unwrap_or(p);
+    let p = crate::platform::strip_win_prefix(fs::canonicalize(&p).unwrap_or(p));
     p.to_string_lossy().to_string()
 }
 
@@ -683,6 +776,47 @@ mod tests {
         assert!(!on.layout.collapsed.iter().any(|c| c == "queue"));
     }
 
+    #[test]
+    fn account_guard_defaults_and_limit() {
+        let s = Settings::default();
+        assert_eq!(s.enabled_accounts, [true, true, false, false]);
+        assert_eq!(s.locked_account, None);
+        assert!(s.account_on(0) && s.account_on(1));
+        assert!(!s.account_on(2) && !s.account_on(3));
+        assert!(!s.account_locked(0));
+        // Old settings files without account keys load with accounts 3 and 4 off.
+        let mut old = settings_from(r#"{"theme":"neon"}"#);
+        sanitize_account_settings(&mut old);
+        assert_eq!(old.enabled_accounts, [true, true, false, false]);
+        // A file with all four on is cut to two.
+        let mut all =
+            settings_from(r#"{"enabled_accounts":[true,true,true,true],"locked_account":3}"#);
+        sanitize_account_settings(&mut all);
+        assert_eq!(all.enabled_accounts, [true, true, false, false]);
+        assert_eq!(all.locked_account, None, "a lock on an off slot is dropped");
+        // A lock on an on slot stays.
+        let mut locked = settings_from(r#"{"locked_account":1}"#);
+        sanitize_account_settings(&mut locked);
+        assert_eq!(locked.locked_account, Some(1));
+        assert!(locked.account_locked(1));
+        assert!(!locked.account_locked(0));
+        // Out-of-range locks are dropped.
+        let mut wild = settings_from(r#"{"locked_account":99}"#);
+        sanitize_account_settings(&mut wild);
+        assert_eq!(wild.locked_account, None);
+        // A brain on an off account is turned off when settings load.
+        let mut brain = settings_from(
+            r#"{"enabled_accounts":[false,true,true,false],"brain_enabled":true,"brain_account":0}"#,
+        );
+        sanitize_account_settings(&mut brain);
+        assert!(!brain.brain_enabled, "brain on an off account must be off");
+        let mut brain_on = settings_from(
+            r#"{"enabled_accounts":[false,true,true,false],"brain_enabled":true,"brain_account":2}"#,
+        );
+        sanitize_account_settings(&mut brain_on);
+        assert!(brain_on.brain_enabled, "brain on an on account stays on");
+    }
+
     #[test]
     fn layout_v2_keeps_hidden_message_hidden() {
         let mut s = settings_from(
diff --git a/src/control.rs b/src/control.rs
index 5d573f0..bd6698e 100644
--- a/src/control.rs
+++ b/src/control.rs
@@ -1100,12 +1100,11 @@ pub fn helper_dir() -> std::path::PathBuf {
 }
 
 fn write_executable(path: &Path, text: &str) {
-    use std::os::unix::fs::PermissionsExt;
     if let Ok(mut f) = fs::File::create(path) {
         let _ = f.write_all(text.as_bytes());
         let _ = f.flush();
     }
-    let _ = fs::set_permissions(path, fs::Permissions::from_mode(0o755));
+    crate::platform::make_executable(path);
 }
 
 /// Install the `buffdeck-msg` wrapper for the agent shells. It finds `buffdeck` through
@@ -1122,6 +1121,16 @@ pub fn install_helper() {
     let dir = helper_dir();
     let _ = fs::create_dir_all(&dir);
     write_executable(&dir.join(HELPER_NAME), &script);
+    // Windows shells (cmd, PowerShell) look for .cmd/.exe, not the extensionless sh script.
+    #[cfg(windows)]
+    {
+        let exe_win = exe.to_string_lossy().replace('%', "%%");
+        let cmd_script = format!(
+            "@echo off\r\nrem BuffDeck agent message helper (installed by BuffDeck).\r\nif defined BUFFDECK_BIN if exist \"%BUFFDECK_BIN%\" (\r\n  \"%BUFFDECK_BIN%\" msg %*\r\n  exit /b %errorlevel%\r\n)\r\n\"{}\" msg %*\r\n",
+            exe_win
+        );
+        write_executable(&dir.join("buffdeck-msg.cmd"), &cmd_script);
+    }
     // Also expose it in ~/.local/bin (usually on PATH) for shells outside BuffDeck tabs.
     // Skipped for test homes (BUFFDECK_HOME set) so tests never touch the user's home.
     if std::env::var_os("BUFFDECK_HOME").is_none() {
@@ -1164,8 +1173,7 @@ impl Control {
             let path = ctl_env_path();
             let text = format!("BUFFDECK_CTL_PORT={}\nBUFFDECK_CTL_TOKEN={}\n", port, token);
             if fs::write(&path, text).is_ok() {
-                use std::os::unix::fs::PermissionsExt;
-                let _ = fs::set_permissions(&path, fs::Permissions::from_mode(0o600));
+                crate::platform::set_private(&path);
             }
         }
         let (out_tx, out_rx) = mpsc::channel::<Outbound>();
@@ -2433,11 +2441,13 @@ impl Control {
             };
             n.chars().take(40).collect()
         };
-        if settings
-            .removed_peers
-            .iter()
-            .any(|x| x == beacon || x == addr || x.eq_ignore_ascii_case(&peer_name))
-        {
+        let peer_machine = snap.machine_id.trim();
+        if settings.removed_peers.iter().any(|x| {
+            x == beacon
+                || x == addr
+                || x.eq_ignore_ascii_case(&peer_name)
+                || (!peer_machine.is_empty() && x == peer_machine)
+        }) {
             return (403, err_json("this PC was removed on this PC"));
         }
         let key_hex = i.key_hex.trim();
@@ -2647,6 +2657,7 @@ impl Control {
             .map(crate::mail::slot_tag)
             .unwrap_or_else(|| "user".into());
         let from_label = format!("{}/{}", local_name, from_tail);
+        let settings = config::load_settings();
         let mut sent: Vec<Value> = Vec::new();
         let mut errors: Vec<String> = Vec::new();
         for t in &targets {
@@ -2703,6 +2714,10 @@ impl Control {
                     errors.push(format!("a{} is not logged in", slot + 1));
                     continue;
                 }
+                if !settings.account_on(slot) || settings.account_locked(slot) {
+                    errors.push(format!("a{} is off or locked", slot + 1));
+                    continue;
+                }
                 match crate::mail::deliver(&from_label, slot, &text, now_ms()) {
                     Ok(m) => sent.push(json!({"to": t, "ok": true, "id": m.id})),
                     Err(e) => errors.push(format!("{}: {}", t, e)),
@@ -2802,7 +2817,8 @@ impl Control {
     /// `POST /ctl/bus-status`: event count per topic and the head sequence.
     pub fn handle_bus_status(&self) -> Value {
         let evs = crate::bus::events();
-        let mut topics: std::collections::BTreeMap<String, usize> = std::collections::BTreeMap::new();
+        let mut topics: std::collections::BTreeMap<String, usize> =
+            std::collections::BTreeMap::new();
         for e in &evs {
             *topics.entry(e.topic.clone()).or_insert(0) += 1;
         }
@@ -2813,6 +2829,451 @@ impl Control {
         json!({"ok": true, "total": evs.len(), "head": crate::bus::head_seq(), "topics": list})
     }
 
+    /// `POST /ctl/bus-pull`: pull new bus events from paired PCs and merge
+    /// them locally (duplicates are ignored). Empty `peer` pulls from every
+    /// paired PC. Advances the per-peer cursor to the peer's head.
+    pub fn handle_bus_pull(&self, peer: Option<&str>) -> Value {
+        let (local_name, routes) = {
+            let Ok(g) = self.inner.lock() else {
+                return err_json("state error");
+            };
+            (g.routes.pc_name.clone(), g.routes.clone())
+        };
+        let local_name = if local_name.trim().is_empty() {
+            config::hostname()
+        } else {
+            local_name.trim().to_string()
+        };
+        let list = peers::load_peers();
+        let want = peer.map(|s| s.trim()).filter(|s| !s.is_empty());
+        if let Some(name) = want {
+            let Some(p) = routes.peers.iter().find(|p| p.name == name) else {
+                return err_json(&format!("unknown peer {}", name));
+            };
+            if peers::find_peer(&list, &p.name).is_none() {
+                return err_json(&format!("{} is not a paired PC", name));
+            }
+            return match self.pull_bus_from_peer(&p.name, &p.addr, &local_name) {
+                Ok(v) => v,
+                Err(e) => err_json(&e),
+            };
+        }
+        let mut results: Vec<Value> = Vec::new();
+        let mut errors: Vec<String> = Vec::new();
+        for p in &routes.peers {
+            if peers::find_peer(&list, &p.name).is_none() {
+                continue;
+            }
+            match self.pull_bus_from_peer(&p.name, &p.addr, &local_name) {
+                Ok(v) => results.push(v),
+                Err(e) => errors.push(format!("{}: {}", p.name, e)),
+            }
+        }
+        json!({"ok": true, "results": results, "errors": errors})
+    }
+
+    /// Pull bus events from one paired PC since its cursor and merge them.
+    fn pull_bus_from_peer(
+        &self,
+        peer: &str,
+        addr: &str,
+        local_name: &str,
+    ) -> Result<Value, String> {
+        let since = crate::xpc::cursor_for(peer);
+        let body = json!({"since": since}).to_string();
+        let url = format!("http://{}/bus-pull", addr.trim());
+        let resp = signed_post_json(&url, &body, 3000, peer, local_name)?;
+        let v: Value = serde_json::from_str(&resp).map_err(|e| e.to_string())?;
+        let now = now_ms();
+        let mut merged = 0usize;
+        let mut count = 0usize;
+        if let Some(evs) = v.get("events").and_then(|e| e.as_array()) {
+            for e in evs {
+                let id = e.get("id").and_then(|x| x.as_str()).unwrap_or("");
+                let topic = e.get("topic").and_then(|x| x.as_str()).unwrap_or("");
+                let from = e.get("from").and_then(|x| x.as_str()).unwrap_or("");
+                let text = e.get("text").and_then(|x| x.as_str()).unwrap_or("");
+                let raw_at = e.get("at").and_then(|x| x.as_i64()).unwrap_or(0);
+                let at = if raw_at > 0 {
+                    raw_at.clamp(now - 5 * 60_000, now + 60_000)
+                } else {
+                    now
+                };
+                count += 1;
+                if crate::bus::append(id, topic, from, text, at).is_ok() {
+                    merged += 1;
+                    if topic == "coordinator"
+                        && let Ok(lease) =
+                            serde_json::from_str::<crate::xpc::CoordinatorLease>(text)
+                    {
+                        let _ = crate::xpc::apply_remote_lease(&lease, now_ms());
+                    }
+                }
+            }
+        }
+        let head = v.get("head").and_then(|x| x.as_u64()).unwrap_or(0);
+        let cursor = crate::xpc::set_cursor(peer, head).unwrap_or(head);
+        Ok(json!({
+            "ok": true,
+            "peer": peer,
+            "merged": merged,
+            "events": count,
+            "head": head,
+            "cursor": cursor,
+        }))
+    }
+
+    /// `POST /ctl/coord`: coordinator lease (claim, renew, status, release).
+    pub fn handle_coord(&self, action: &str, owner: Option<&str>, ttl_ms: Option<u64>) -> Value {
+        let owner = owner
+            .map(|s| s.trim().to_string())
+            .filter(|s| !s.is_empty())
+            .unwrap_or_else(|| self.local_actor_label(None));
+        let ttl = ttl_ms
+            .unwrap_or(crate::xpc::LEASE_TTL_MS as u64)
+            .clamp(1_000, 3_600_000) as i64;
+        let now = now_ms();
+        match action.trim().to_ascii_lowercase().as_str() {
+            "claim" | "renew" => {
+                let res = if action.trim().eq_ignore_ascii_case("renew") {
+                    crate::xpc::renew(&owner, now, ttl)
+                } else {
+                    crate::xpc::claim(&owner, now, ttl)
+                };
+                match res {
+                    Ok(lease) => {
+                        let text =
+                            json!({"owner": lease.owner, "until_ms": lease.until_ms}).to_string();
+                        let tail = lease.owner.rsplit('/').next().unwrap_or("user").to_string();
+                        if let Ok(ev) =
+                            crate::bus::append("", "coordinator", &lease.owner, &text, now)
+                        {
+                            let (local_name, routes) = {
+                                let Ok(g) = self.inner.lock() else {
+                                    return json!({"ok": true, "lease": lease});
+                                };
+                                (g.routes.pc_name.clone(), g.routes.clone())
+                            };
+                            let local_name = if local_name.trim().is_empty() {
+                                config::hostname()
+                            } else {
+                                local_name.trim().to_string()
+                            };
+                            let list = peers::load_peers();
+                            for p in &routes.peers {
+                                if peers::find_peer(&list, &p.name).is_none() {
+                                    continue;
+                                }
+                                let body = json!({
+                                    "id": ev.id,
+                                    "topic": ev.topic,
+                                    "from": tail,
+                                    "text": ev.text,
+                                    "at": ev.at,
+                                })
+                                .to_string();
+                                let url = format!("http://{}/bus", p.addr);
+                                let _ = signed_post_json(&url, &body, 2500, &p.name, &local_name);
+                            }
+                        }
+                        json!({"ok": true, "lease": lease})
+                    }
+                    Err(e) => err_json(&e),
+                }
+            }
+            "status" => {
+                let lease = crate::xpc::load_lease();
+                let active = crate::xpc::lease_active(lease.as_ref(), now);
+                let lease_value = match &lease {
+                    Some(l) => json!(l),
+                    None => Value::Null,
+                };
+                json!({
+                    "ok": true,
+                    "active": active,
+                    "lease": lease_value,
+                })
+            }
+            "release" => {
+                let released = crate::xpc::release(&owner, now);
+                json!({"ok": true, "released": released, "owner": owner})
+            }
+            other => err_json(&format!(
+                "unknown coord action '{}' (use claim, renew, status, release)",
+                other
+            )),
+        }
+    }
+
+    /// `POST /ctl/claim`: claim a file path with expiry so two agents do not
+    /// edit the same file. `owner` defaults to this PC/account label.
+    pub fn handle_claim(
+        &self,
+        path: &str,
+        owner: Option<&str>,
+        note: &str,
+        ttl_ms: Option<u64>,
+    ) -> Value {
+        let owner = owner
+            .map(|s| s.trim().to_string())
+            .filter(|s| !s.is_empty())
+            .unwrap_or_else(|| self.local_actor_label(None));
+        let ttl = ttl_ms
+            .unwrap_or(crate::claims::DEFAULT_CLAIM_TTL_MS as u64)
+            .clamp(1_000, crate::claims::MAX_CLAIM_TTL_MS as u64) as i64;
+        match crate::claims::claim(path, &owner, note, now_ms(), ttl) {
+            Ok(claim) => json!({"ok": true, "claim": claim}),
+            Err(e) => err_json(&e),
+        }
+    }
+
+    /// `POST /ctl/claim-release`: release a claim held by `owner` (default label).
+    pub fn handle_claim_release(&self, path: &str, owner: Option<&str>) -> Value {
+        let owner = owner
+            .map(|s| s.trim().to_string())
+            .filter(|s| !s.is_empty())
+            .unwrap_or_else(|| self.local_actor_label(None));
+        let released = crate::claims::release(path, &owner, now_ms());
+        json!({"ok": true, "released": released, "owner": owner})
+    }
+
+    /// `POST /ctl/claims`: active file claims, sorted by path.
+    pub fn handle_claims(&self) -> Value {
+        let claims = crate::claims::active(now_ms());
+        json!({"ok": true, "claims": claims})
+    }
+
+    /// Local sender label `{pc_name}/{aN|user}` for memory and task records.
+    fn local_actor_label(&self, from_slot: Option<usize>) -> String {
+        let name = self
+            .inner
+            .lock()
+            .map(|g| g.routes.pc_name.clone())
+            .unwrap_or_default();
+        let local_name = if name.trim().is_empty() {
+            config::hostname()
+        } else {
+            name.trim().to_string()
+        };
+        let from_tail = from_slot
+            .map(crate::mail::slot_tag)
+            .unwrap_or_else(|| "user".into());
+        format!("{}/{}", local_name, from_tail)
+    }
+
+    /// `POST /ctl/memory-add`: append one note to the shared memory log.
+    pub fn handle_memory_add(
+        &self,
+        kind: &str,
+        project: &str,
+        text: &str,
+        from_slot: Option<usize>,
+    ) -> Value {
+        let label = self.local_actor_label(from_slot);
+        match crate::memory::add(kind, project, &label, text, now_ms()) {
+            Ok(note) => json!({"ok": true, "note": note}),
+            Err(e) => err_json(&e),
+        }
+    }
+
+    /// `POST /ctl/memory-read`: notes newest last, optional project/kind filter.
+    pub fn handle_memory_read(
+        &self,
+        project: Option<&str>,
+        kind: Option<&str>,
+        limit: usize,
+    ) -> Value {
+        let notes = crate::memory::notes(project, kind, limit);
+        json!({"ok": true, "notes": notes})
+    }
+
+    /// `POST /ctl/memory-search`: notes matching a substring query.
+    pub fn handle_memory_search(&self, query: &str, project: Option<&str>, limit: usize) -> Value {
+        let notes = crate::memory::search(query, project, limit);
+        json!({"ok": true, "notes": notes})
+    }
+
+    /// `POST /ctl/task-add`: add one pending task to the autopilot task list.
+    #[cfg(test)]
+    pub fn handle_task_add(
+        &self,
+        title: &str,
+        detail: &str,
+        project: &str,
+        from_slot: Option<usize>,
+    ) -> Value {
+        self.handle_task_add_priority(title, detail, project, from_slot, "normal")
+    }
+
+    /// `POST /ctl/task-add` with a priority (`high`, `normal` or `low`).
+    pub fn handle_task_add_priority(
+        &self,
+        title: &str,
+        detail: &str,
+        project: &str,
+        from_slot: Option<usize>,
+        priority: &str,
+    ) -> Value {
+        let label = self.local_actor_label(from_slot);
+        match crate::autopilot::add_with_priority(
+            title,
+            detail,
+            project,
+            &label,
+            priority,
+            now_ms(),
+        ) {
+            Ok(task) => json!({"ok": true, "task": task}),
+            Err(e) => err_json(&e),
+        }
+    }
+
+    /// `POST /ctl/task-list`: tasks oldest first, optional status/project filter.
+    pub fn handle_task_list(&self, status: Option<&str>, project: Option<&str>) -> Value {
+        let tasks = crate::autopilot::list(status, project);
+        let pending = crate::autopilot::list(Some("pending"), None).len();
+        json!({"ok": true, "tasks": tasks, "pending": pending})
+    }
+
+    /// `POST /ctl/task-next`: claim the next pending task for the best idle
+    /// signed-in account (lowest token use today; ties go to the lowest slot).
+    pub fn handle_task_next(&self) -> Value {
+        let Some(task) = crate::autopilot::next_pending() else {
+            return json!({"ok": true, "task": Value::Null});
+        };
+        let accounts = self
+            .inner
+            .lock()
+            .map(|g| g.routes.accounts.clone())
+            .unwrap_or_default();
+        let mut cands: Vec<(usize, bool, bool, u64)> = Vec::with_capacity(MAX_PROFILES);
+        for slot in 0..MAX_PROFILES {
+            let row = accounts.iter().find(|a| a.slot == slot);
+            let logged_in = row.map(|a| a.logged_in).unwrap_or(false);
+            let busy = row.map(|a| a.working).unwrap_or(false) || self.has_auto_pending(slot);
+            cands.push((slot, logged_in, busy, 0));
+        }
+        let Some(slot) = crate::autopilot::pick_account(&cands) else {
+            return json!({"ok": false, "error": "no idle signed-in account", "task": task});
+        };
+        let tag = crate::mail::slot_tag(slot);
+        match crate::autopilot::claim(&task.id, &tag, now_ms()) {
+            Ok(claimed) => json!({"ok": true, "task": claimed, "account": tag}),
+            Err(e) => json!({"ok": false, "error": e, "task": task}),
+        }
+    }
+
+    /// `POST /ctl/task-dispatch`: claim the next pending task for the best idle
+    /// signed-in account (or the account named in `to`), then send it the task
+    /// prompt. The account closes the task with `buffdeck-msg task done|fail`.
+    /// If the send fails, the task goes back to pending.
+    pub fn handle_task_dispatch(&self, to: Option<&str>) -> Value {
+        let Some(task) = crate::autopilot::next_dispatchable() else {
+            return json!({"ok": true, "task": Value::Null});
+        };
+        let accounts = self
+            .inner
+            .lock()
+            .map(|g| g.routes.accounts.clone())
+            .unwrap_or_default();
+        let slot = if let Some(raw) = to.map(str::trim).filter(|s| !s.is_empty()) {
+            let Some(slot) = crate::mail::parse_slot(raw) else {
+                return json!({"ok": false, "error": "bad account (use a1..a4)", "task": task});
+            };
+            let row = accounts.iter().find(|a| a.slot == slot);
+            let logged_in = row.map(|a| a.logged_in).unwrap_or(false);
+            let busy = row.map(|a| a.working).unwrap_or(false) || self.has_auto_pending(slot);
+            if !logged_in {
+                return json!({"ok": false, "error": format!("a{} is not logged in", slot + 1), "task": task});
+            }
+            if busy {
+                return json!({"ok": false, "error": format!("a{} is busy", slot + 1), "task": task});
+            }
+            slot
+        } else {
+            let mut cands: Vec<(usize, bool, bool, u64)> = Vec::with_capacity(MAX_PROFILES);
+            for s in 0..MAX_PROFILES {
+                let row = accounts.iter().find(|a| a.slot == s);
+                let logged_in = row.map(|a| a.logged_in).unwrap_or(false);
+                let busy = row.map(|a| a.working).unwrap_or(false) || self.has_auto_pending(s);
+                cands.push((s, logged_in, busy, 0));
+            }
+            let Some(slot) = crate::autopilot::pick_account(&cands) else {
+                return json!({"ok": false, "error": "no idle signed-in account", "task": task});
+            };
+            slot
+        };
+        let tag = crate::mail::slot_tag(slot);
+        let claimed = match crate::autopilot::claim(&task.id, &tag, now_ms()) {
+            Ok(t) => t,
+            Err(e) => return json!({"ok": false, "error": e, "task": task}),
+        };
+        let memory: Vec<String> = if claimed.project.trim().is_empty() {
+            Vec::new()
+        } else {
+            crate::memory::notes(Some(&claimed.project), None, 3)
+                .iter()
+                .map(|n| format!("{}: {}", n.kind, n.text))
+                .collect()
+        };
+        let prompt = crate::autopilot::task_prompt_with_memory(&claimed, &memory);
+        let sent = self.handle_send(&tag, &prompt, None, false, 0);
+        if sent.get("ok").and_then(|b| b.as_bool()) != Some(true) {
+            let _ = crate::autopilot::reopen(&claimed.id, now_ms());
+            let err = sent
+                .get("error")
+                .and_then(|x| x.as_str())
+                .unwrap_or("send failed");
+            return json!({"ok": false, "error": format!("could not send task: {}", err), "task": task});
+        }
+        let msg_id = sent.get("id").and_then(|x| x.as_str()).unwrap_or("");
+        json!({"ok": true, "task": claimed, "account": tag, "message": msg_id})
+    }
+
+    /// `POST /ctl/task-claim`: claim a pending task for a named account.
+    pub fn handle_task_claim(&self, id: &str, account: &str) -> Value {
+        let account = account.trim();
+        if account.is_empty() {
+            return err_json("missing account");
+        }
+        match crate::autopilot::claim(id, account, now_ms()) {
+            Ok(task) => json!({"ok": true, "task": task, "account": task.account}),
+            Err(e) => err_json(&e),
+        }
+    }
+
+    /// `POST /ctl/task-done`: mark a task done with a short result.
+    pub fn handle_task_done(&self, id: &str, result: &str) -> Value {
+        match crate::autopilot::finish(id, result, true, now_ms()) {
+            Ok(task) => json!({"ok": true, "task": task}),
+            Err(e) => err_json(&e),
+        }
+    }
+
+    /// `POST /ctl/task-fail`: mark a task failed with a short result.
+    pub fn handle_task_fail(&self, id: &str, result: &str) -> Value {
+        match crate::autopilot::finish(id, result, false, now_ms()) {
+            Ok(task) => json!({"ok": true, "task": task}),
+            Err(e) => err_json(&e),
+        }
+    }
+
+    /// `POST /ctl/task-reopen`: put a task back to pending.
+    pub fn handle_task_reopen(&self, id: &str) -> Value {
+        match crate::autopilot::reopen(id, now_ms()) {
+            Ok(task) => json!({"ok": true, "task": task}),
+            Err(e) => err_json(&e),
+        }
+    }
+
+    /// `POST /ctl/task-rm`: delete a task.
+    pub fn handle_task_remove(&self, id: &str) -> Value {
+        match crate::autopilot::remove(id) {
+            Ok(()) => json!({"ok": true, "id": id}),
+            Err(e) => err_json(&e),
+        }
+    }
+
     /// Verify a signed `/msg` or `/msg-reply` request from a paired peer.
     fn verify_peer_request(
         &self,
@@ -2902,6 +3363,7 @@ impl Control {
             "/msg-reply" => self.handle_remote_reply(body),
             "/mail" => self.handle_remote_mail(&peer, body),
             "/bus" => self.handle_remote_bus(&peer, body),
+            "/bus-pull" => self.handle_remote_bus_pull(&peer, body),
             "/ctl-action" => self.handle_remote_action(&peer, body),
             _ => return (404, err_json("not found")),
         };
@@ -3208,7 +3670,15 @@ impl Control {
             return json!({
                 "ok": false,
                 "forbidden": true,
-                "error": format!("a{} is not logged in on this PC", m.slot + 1),
+                "error": format!("a{} is not logged in on this PC", m.slot + 1)
+            });
+        }
+        let settings = config::load_settings();
+        if !settings.account_on(m.slot) || settings.account_locked(m.slot) {
+            return json!({
+                "ok": false,
+                "forbidden": true,
+                "error": format!("a{} is off or locked on this PC", m.slot + 1),
             });
         }
         let from_tail: String = if m.from.trim().is_empty() {
@@ -3248,14 +3718,48 @@ impl Control {
             m.from.trim().chars().take(64).collect()
         };
         let from = format!("{}/{}", peer.trim(), from_tail);
-        let at = if m.at > 0 { m.at } else { now_ms() };
+        // Remote timestamps are only accepted near this PC's clock so a far-future
+        // `at` cannot bypass the per-sender rate limit or the saved-event cap.
+        let now = now_ms();
+        let at = if m.at > 0 {
+            m.at.clamp(now - 5 * 60_000, now + 60_000)
+        } else {
+            now
+        };
         match crate::bus::append(&m.id, &m.topic, &from, &m.text, at) {
-            Ok(ev) => json!({"ok": true, "seq": ev.seq, "id": ev.id}),
+            Ok(ev) => {
+                if ev.topic == "coordinator"
+                    && let Ok(lease) =
+                        serde_json::from_str::<crate::xpc::CoordinatorLease>(&ev.text)
+                {
+                    let _ = crate::xpc::apply_remote_lease(&lease, now_ms());
+                }
+                json!({"ok": true, "seq": ev.seq, "id": ev.id})
+            }
             Err(e) if e.contains("duplicate") => json!({"ok": true, "duplicate": true}),
             Err(e) => err_json(&e),
         }
     }
 
+    /// `POST /bus-pull` on the fleet server: events after `since` so a peer
+    /// that was offline can catch up. Caller is a signed paired peer.
+    pub fn handle_remote_bus_pull(&self, _peer: &str, body: &str) -> Value {
+        #[derive(Deserialize)]
+        struct PullIn {
+            #[serde(default)]
+            since: u64,
+        }
+        let since = serde_json::from_str::<PullIn>(body)
+            .map(|p| p.since)
+            .unwrap_or(0);
+        let events = crate::bus::read(None, since, 0);
+        json!({
+            "ok": true,
+            "events": events,
+            "head": crate::bus::head_seq(),
+        })
+    }
+
     /// `POST /msg-reply` on this PC's fleet server: a reply from another PC.
     /// Callers go through [`Control::handle_fleet_post`], which verifies the signature.
     pub fn handle_remote_reply(&self, body: &str) -> Value {
@@ -4665,18 +5169,12 @@ fn url_decode(s: &str) -> String {
 /// Write bytes to `path` (creating folders) with mode 0600.
 fn write_private(path: &Path, bytes: &[u8]) -> std::io::Result<()> {
     use std::io::Write as _;
-    use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};
     if let Some(dir) = path.parent() {
         fs::create_dir_all(dir)?;
     }
-    let mut f = fs::OpenOptions::new()
-        .write(true)
-        .create(true)
-        .truncate(true)
-        .mode(0o600)
-        .open(path)?;
+    let mut f = crate::platform::create_private(path)?;
     f.write_all(bytes)?;
-    let _ = fs::set_permissions(path, fs::Permissions::from_mode(0o600));
+    crate::platform::set_private(path);
     Ok(())
 }
 
@@ -5951,8 +6449,8 @@ fn open_folder_path_in(raw: &str, home: Option<&std::path::Path>) -> Option<Stri
 }
 
 fn open_folder_path(raw: &str) -> Option<String> {
-    let home = std::env::var_os("HOME").map(std::path::PathBuf::from);
-    open_folder_path_in(raw, home.as_deref())
+    let home = crate::config::home_dir();
+    open_folder_path_in(raw, Some(home.as_path()))
 }
 
 /// `POST /ctl/new-project`: run the preflight checks, create `root/name`
@@ -6174,9 +6672,48 @@ pub(crate) fn brain_command_from_json(body: &str) -> Result<Option<Value>, Strin
         "idle" | "sleep" => json!({"action": "idle"}),
         "wake" => json!({"action": "wake"}),
         "start" | "open" => json!({"action": "start"}),
+        "night-schedule" | "schedule" => {
+            let start = v
+                .get("start")
+                .and_then(|x| x.as_str())
+                .unwrap_or("")
+                .trim()
+                .to_string();
+            let end = v
+                .get("end")
+                .and_then(|x| x.as_str())
+                .unwrap_or("")
+                .trim()
+                .to_string();
+            if start.is_empty() && end.is_empty() {
+                return Ok(Some(
+                    json!({"action": "night-schedule", "start": "", "end": ""}),
+                ));
+            }
+            let Some(s) = crate::night::parse_hhmm(&start) else {
+                return Err("bad start time (use HH:MM, e.g. 23:00)".into());
+            };
+            let Some(e) = crate::night::parse_hhmm(&end) else {
+                return Err("bad end time (use HH:MM, e.g. 07:00)".into());
+            };
+            if s == e {
+                return Err("start and end must differ".into());
+            }
+            json!({
+                "action": "night-schedule",
+                "start": crate::night::fmt_hhmm(s),
+                "end": crate::night::fmt_hhmm(e)
+            })
+        }
+        "autodispatch" | "auto-dispatch" => {
+            let Some(on) = v.get("on").and_then(|x| x.as_bool()) else {
+                return Err("autodispatch needs on: true or on: false".into());
+            };
+            json!({"action": "autodispatch", "on": on})
+        }
         _ => {
             return Err(format!(
-                "unknown brain action '{}' (use status, on, off, away, night, ask, start, idle, wake)",
+                "unknown brain action '{}' (use status, on, off, away, night, night-schedule, autodispatch, ask, start, idle, wake)",
                 action
             ));
         }
@@ -6695,6 +7232,285 @@ fn handle_ctl_conn(ctl: Arc<Control>, mut stream: TcpStream) {
             let out = ctl.handle_bus_status();
             write_http(&mut stream, 200, "application/json", &out.to_string());
         }
+        ("POST", "/ctl/bus-pull") => {
+            let peer = serde_json::from_str::<Value>(&req.body)
+                .ok()
+                .and_then(|v| v.get("peer").and_then(|x| x.as_str()).map(String::from));
+            let out = ctl.handle_bus_pull(peer.as_deref());
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/coord") => {
+            let v = serde_json::from_str::<Value>(&req.body).unwrap_or(Value::Null);
+            let action = v.get("action").and_then(|x| x.as_str()).unwrap_or("status");
+            let owner = v.get("owner").and_then(|x| x.as_str());
+            let ttl_ms = v.get("ttl_ms").and_then(|x| x.as_u64());
+            let out = ctl.handle_coord(action, owner, ttl_ms);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/claim") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let path = v.get("path").and_then(|x| x.as_str()).unwrap_or("");
+            let owner = v.get("owner").and_then(|x| x.as_str());
+            let note = v.get("note").and_then(|x| x.as_str()).unwrap_or("");
+            let ttl_ms = v.get("ttl_ms").and_then(|x| x.as_u64());
+            let out = ctl.handle_claim(path, owner, note, ttl_ms);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/claim-release") => {
+            let v = serde_json::from_str::<Value>(&req.body).unwrap_or(Value::Null);
+            let path = v.get("path").and_then(|x| x.as_str()).unwrap_or("");
+            let owner = v.get("owner").and_then(|x| x.as_str());
+            let out = ctl.handle_claim_release(path, owner);
+            write_http(&mut stream, 200, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/claims") => {
+            let out = ctl.handle_claims();
+            write_http(&mut stream, 200, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/memory-add") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let kind = v.get("kind").and_then(|x| x.as_str()).unwrap_or("");
+            let project = v.get("project").and_then(|x| x.as_str()).unwrap_or("");
+            let text = v.get("text").and_then(|x| x.as_str()).unwrap_or("");
+            let from_slot = v
+                .get("from_slot")
+                .and_then(|x| x.as_u64())
+                .map(|n| n as usize)
+                .filter(|n| *n < MAX_PROFILES);
+            let out = ctl.handle_memory_add(kind, project, text, from_slot);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/memory-read") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let project = v.get("project").and_then(|x| x.as_str());
+            let kind = v.get("kind").and_then(|x| x.as_str());
+            let limit = v.get("limit").and_then(|x| x.as_u64()).unwrap_or(0) as usize;
+            let out = ctl.handle_memory_read(project, kind, limit);
+            write_http(&mut stream, 200, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/memory-search") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let query = v.get("query").and_then(|x| x.as_str()).unwrap_or("");
+            let project = v.get("project").and_then(|x| x.as_str());
+            let limit = v.get("limit").and_then(|x| x.as_u64()).unwrap_or(0) as usize;
+            let out = ctl.handle_memory_search(query, project, limit);
+            write_http(&mut stream, 200, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/task-add") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let title = v.get("title").and_then(|x| x.as_str()).unwrap_or("");
+            let detail = v.get("detail").and_then(|x| x.as_str()).unwrap_or("");
+            let project = v.get("project").and_then(|x| x.as_str()).unwrap_or("");
+            let from_slot = v
+                .get("from_slot")
+                .and_then(|x| x.as_u64())
+                .map(|n| n as usize)
+                .filter(|n| *n < MAX_PROFILES);
+            let priority = v
+                .get("priority")
+                .and_then(|x| x.as_str())
+                .unwrap_or("normal");
+            let out = ctl.handle_task_add_priority(title, detail, project, from_slot, priority);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/task-list") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let status = v.get("status").and_then(|x| x.as_str());
+            let project = v.get("project").and_then(|x| x.as_str());
+            let out = ctl.handle_task_list(status, project);
+            write_http(&mut stream, 200, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/task-next") => {
+            let out = ctl.handle_task_next();
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/task-dispatch") => {
+            let v: Value = serde_json::from_str(&req.body).unwrap_or(Value::Null);
+            let to = v.get("to").and_then(|x| x.as_str());
+            let out = ctl.handle_task_dispatch(to);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/task-claim") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let id = v.get("id").and_then(|x| x.as_str()).unwrap_or("");
+            let account = v.get("account").and_then(|x| x.as_str()).unwrap_or("");
+            let out = ctl.handle_task_claim(id, account);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/task-done") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let id = v.get("id").and_then(|x| x.as_str()).unwrap_or("");
+            let result = v.get("result").and_then(|x| x.as_str()).unwrap_or("");
+            let out = ctl.handle_task_done(id, result);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/task-fail") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let id = v.get("id").and_then(|x| x.as_str()).unwrap_or("");
+            let result = v.get("result").and_then(|x| x.as_str()).unwrap_or("");
+            let out = ctl.handle_task_fail(id, result);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/task-reopen") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let id = v.get("id").and_then(|x| x.as_str()).unwrap_or("");
+            let out = ctl.handle_task_reopen(id);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/task-rm") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let id = v.get("id").and_then(|x| x.as_str()).unwrap_or("");
+            let out = ctl.handle_task_remove(id);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
         ("POST", "/ctl/pair-show") => {
             let out = ctl.handle_pair_show();
             write_http(&mut stream, 200, "application/json", &out.to_string());
@@ -7575,17 +8391,18 @@ mod tests {
     #[test]
     fn open_folder_validates_and_queues() {
         let _guard = lock_env();
-        let home = format!("/tmp/bd_ctl_open_folder_{}", std::process::id());
+        let home = std::env::temp_dir().join(format!("bd_ctl_open_folder_{}", std::process::id()));
         let _ = fs::remove_dir_all(&home);
-        let dir = format!("{}/proj one", home);
-        fs::create_dir_all(&dir).unwrap();
-        unsafe { std::env::set_var("BUFFDECK_HOME", format!("{}/cfg", home)) };
+        let dir_path = home.join("proj one");
+        fs::create_dir_all(&dir_path).unwrap();
+        let dir = dir_path.to_string_lossy().into_owned();
+        unsafe { std::env::set_var("BUFFDECK_HOME", home.join("cfg")) };
 
-        let home_path = std::path::Path::new(&home);
+        let home_path = home.as_path();
         assert_eq!(open_folder_path_in("", Some(home_path)), None);
         assert_eq!(open_folder_path_in("relative/dir", Some(home_path)), None);
         assert_eq!(
-            open_folder_path_in(&format!("{}/missing", home), Some(home_path)),
+            open_folder_path_in(&home.join("missing").to_string_lossy(), Some(home_path)),
             None
         );
         assert_eq!(
@@ -7614,11 +8431,11 @@ mod tests {
     #[test]
     fn new_project_creates_structure_map_and_queues_open() {
         let _guard = lock_env();
-        let home = format!("/tmp/bd_ctl_new_project_{}", std::process::id());
+        let home = std::env::temp_dir().join(format!("bd_ctl_new_project_{}", std::process::id()));
         let _ = fs::remove_dir_all(&home);
-        let root = std::path::Path::new(&home).join("projects");
+        let root = home.join("projects");
         fs::create_dir_all(&root).unwrap();
-        unsafe { std::env::set_var("BUFFDECK_HOME", format!("{}/cfg", home)) };
+        unsafe { std::env::set_var("BUFFDECK_HOME", home.join("cfg")) };
         let ctl = Control::start();
 
         let bad = new_project_response(&ctl, &root, ".hidden", "", false);
@@ -8587,13 +9404,16 @@ mod tests {
         assert_eq!(legacy.key_hex, peers::key_to_hex(&expected));
         assert_eq!(legacy.trust, peers::TrustLevel::Messages);
         // peers.json is private.
-        use std::os::unix::fs::PermissionsExt;
-        let mode = fs::metadata(peers::peers_path())
-            .unwrap()
-            .permissions()
-            .mode()
-            & 0o777;
-        assert_eq!(mode, 0o600);
+        #[cfg(unix)]
+        {
+            use std::os::unix::fs::PermissionsExt;
+            let mode = fs::metadata(peers::peers_path())
+                .unwrap()
+                .permissions()
+                .mode()
+                & 0o777;
+            assert_eq!(mode, 0o600);
+        }
         // A second run keeps one legacy peer.
         settings.msg_key = "old-shared-secret".into();
         assert!(migrate_legacy_msg_key(&mut settings));
@@ -9035,12 +9855,10 @@ mod tests {
 
     #[test]
     fn attachments_roundtrip_local_and_remote() {
-        use std::os::unix::fs::PermissionsExt;
         let _guard = lock_env();
-        let home = format!("/tmp/bd_ctl_files_{}", std::process::id());
-        let _ = fs::remove_dir_all(&home);
-        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
-        let home_dir = std::path::PathBuf::from(&home);
+        let home_dir = std::env::temp_dir().join(format!("bd_ctl_files_{}", std::process::id()));
+        let _ = fs::remove_dir_all(&home_dir);
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home_dir) };
         let _ = fs::create_dir_all(home_dir.join("sub"));
         fs::write(home_dir.join("sub").join("note.txt"), b"hello file").unwrap();
         let ctl = Control::start();
@@ -9075,8 +9893,12 @@ mod tests {
             inj.text
         );
         assert_eq!(fs::read(&dest).unwrap(), b"hello file");
-        let mode = fs::metadata(&dest).unwrap().permissions().mode() & 0o777;
-        assert_eq!(mode, 0o600);
+        #[cfg(unix)]
+        {
+            use std::os::unix::fs::PermissionsExt;
+            let mode = fs::metadata(&dest).unwrap().permissions().mode() & 0o777;
+            assert_eq!(mode, 0o600);
+        }
         assert!(ctl.finish_turn(1, "answer with file", &inj.text));
         let _ = ctl.take_injections();
         let t = ctl
@@ -9151,8 +9973,12 @@ mod tests {
         let (st, out) = ctl.handle_fleet_file("message=mfile-1&name=reported.log", &h, b"12345");
         assert_eq!(st, 200, "out is {}", out);
         assert_eq!(fs::read(&real).unwrap(), b"12345");
-        let mode = fs::metadata(&real).unwrap().permissions().mode() & 0o777;
-        assert_eq!(mode, 0o600);
+        #[cfg(unix)]
+        {
+            use std::os::unix::fs::PermissionsExt;
+            let mode = fs::metadata(&real).unwrap().permissions().mode() & 0o777;
+            assert_eq!(mode, 0o600);
+        }
         // An undeclared file and a wrong size are refused.
         let h = signed_headers(
             "PC-B",
@@ -9212,7 +10038,7 @@ mod tests {
             "text is {}",
             text
         );
-        let _ = fs::remove_dir_all(&home);
+        let _ = fs::remove_dir_all(&home_dir);
     }
 
     #[test]
@@ -9475,11 +10301,10 @@ mod tests {
         assert!(queue_command_from_json(r#"{"action":"add","text":"   "}"#).is_err());
         assert!(queue_command_from_json(r#"{"action":"add","tab":12,"text":"x"}"#).is_err());
         assert!(queue_command_from_json(r#"{"action":"add","text":"x","tab":"1"}"#).is_err());
-        let assist = queue_command_from_json(
-            r#"{"action":"assist","tab":2,"text":"  plan the release  "}"#,
-        )
-        .unwrap()
-        .unwrap();
+        let assist =
+            queue_command_from_json(r#"{"action":"assist","tab":2,"text":"  plan the release  "}"#)
+                .unwrap()
+                .unwrap();
         assert_eq!(
             assist,
             json!({"action": "assist", "tab": 2, "text": "plan the release"})
@@ -9577,6 +10402,35 @@ mod tests {
         assert!(err.contains("unknown brain action"));
     }
 
+    #[test]
+    fn brain_night_action_validates_on_flag() {
+        let on = brain_command_from_json(r#"{"action":"night","on":true}"#)
+            .unwrap()
+            .unwrap();
+        assert_eq!(on["action"], "night");
+        assert_eq!(on["on"], true);
+        let off = brain_command_from_json(r#"{"action":"night","on":false}"#)
+            .unwrap()
+            .unwrap();
+        assert_eq!(off["action"], "night");
+        assert_eq!(off["on"], false);
+        // Case-insensitive action name works the same way.
+        let upper = brain_command_from_json(r#"{"action":"NIGHT","on":true}"#)
+            .unwrap()
+            .unwrap();
+        assert_eq!(upper["on"], true);
+        // Missing or non-bool `on` is refused with a clear error.
+        for body in [
+            r#"{"action":"night"}"#,
+            r#"{"action":"night","on":"true"}"#,
+            r#"{"action":"night","on":1}"#,
+            r#"{"action":"night","on":null}"#,
+        ] {
+            let err = brain_command_from_json(body).unwrap_err();
+            assert!(err.contains("night needs on: true or on: false"), "{}", err);
+        }
+    }
+
     #[test]
     fn brain_tab_sender_gets_reply_in_brain_tab() {
         let _guard = lock_env();
@@ -9699,20 +10553,12 @@ mod tests {
         let ctl = Control::start();
         let (st, _) = ctl.handle_pair_auto("not json", "127.0.0.1");
         assert_eq!(st, 400);
-        let (st, _) = ctl.handle_pair_auto(
-            r#"{"beacon_id":"bd-1","addr":"127.0.0.1:1"}"#,
-            "10.0.0.9",
-        );
+        let (st, _) =
+            ctl.handle_pair_auto(r#"{"beacon_id":"bd-1","addr":"127.0.0.1:1"}"#, "10.0.0.9");
         assert_eq!(st, 403);
-        let (st, _) = ctl.handle_pair_auto(
-            r#"{"beacon_id":"","addr":"127.0.0.1:1"}"#,
-            "127.0.0.1",
-        );
+        let (st, _) = ctl.handle_pair_auto(r#"{"beacon_id":"","addr":"127.0.0.1:1"}"#, "127.0.0.1");
         assert_eq!(st, 400);
-        let (st, _) = ctl.handle_pair_auto(
-            r#"{"beacon_id":"bd-1","addr":"nope"}"#,
-            "127.0.0.1",
-        );
+        let (st, _) = ctl.handle_pair_auto(r#"{"beacon_id":"bd-1","addr":"nope"}"#, "127.0.0.1");
         assert_eq!(st, 400);
         let _ = fs::remove_dir_all(&home);
     }
@@ -9732,6 +10578,12 @@ mod tests {
         assert_eq!(r["ok"], true, "resp is {}", r);
         let r = ctl.handle_mail_send("a3", "not logged in", Some(0));
         assert_eq!(r["ok"], false, "logged-out account must be refused: {}", r);
+        // A logged-in account that is off (opt-in) is refused too.
+        let mut routes = test_routes();
+        routes.accounts[2].logged_in = true;
+        ctl.set_routes(routes);
+        let r = ctl.handle_mail_send("a3", "off account", Some(0));
+        assert_eq!(r["ok"], false, "off account must be refused: {}", r);
         let r = ctl.handle_mail_status();
         assert_eq!(r["total"], 1);
         let r = ctl.handle_mail_read(Some(1), true);
@@ -9747,7 +10599,15 @@ mod tests {
         save_test_peer("PC-B", &TEST_PEER_KEY);
         let body = json!({"from": "a2", "slot": 0, "text": "from linux"}).to_string();
         let ts = now_ms();
-        let headers = signed_headers("PC-B", &TEST_PEER_KEY, "POST", "/mail", ts, "n-mail-1", &body);
+        let headers = signed_headers(
+            "PC-B",
+            &TEST_PEER_KEY,
+            "POST",
+            "/mail",
+            ts,
+            "n-mail-1",
+            &body,
+        );
         let (st, out) = ctl.handle_fleet_post("/mail", &headers, &body);
         assert_eq!(st, 200, "resp is {}", out);
         let r = ctl.handle_mail_read(Some(0), false);
@@ -9795,7 +10655,15 @@ mod tests {
         assert_eq!(r["events"][0]["text"], "linux build green");
         // Duplicate remote event is accepted but not stored twice.
         let ts2 = now_ms();
-        let headers2 = signed_headers("PC-B", &TEST_PEER_KEY, "POST", "/bus", ts2, "n-bus-2", &body);
+        let headers2 = signed_headers(
+            "PC-B",
+            &TEST_PEER_KEY,
+            "POST",
+            "/bus",
+            ts2,
+            "n-bus-2",
+            &body,
+        );
         let (st, out) = ctl.handle_fleet_post("/bus", &headers2, &body);
         assert_eq!(st, 200, "resp is {}", out);
         assert_eq!(out["duplicate"], true);
@@ -9803,4 +10671,261 @@ mod tests {
         assert_eq!(r["total"], 2);
         let _ = fs::remove_dir_all(&home);
     }
+
+    #[test]
+    fn remote_bus_clamps_sender_timestamp() {
+        let _guard = lock_env();
+        let home = format!("/tmp/bd_ctl_bus_ts_{}", std::process::id());
+        let _ = fs::remove_dir_all(&home);
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let ctl = Control::start();
+        ctl.set_routes(test_routes());
+        save_test_peer("PC-B", &TEST_PEER_KEY);
+        let far_future = now_ms() + 10 * 365 * 24 * 60 * 60 * 1000;
+        let send = |i: usize| -> (u16, Value) {
+            let body = json!({
+                "id": format!("ev-future-{}", i),
+                "topic": "build",
+                "from": "a2",
+                "text": format!("future {}", i),
+                "at": far_future
+            })
+            .to_string();
+            let ts = now_ms();
+            let headers = signed_headers(
+                "PC-B",
+                &TEST_PEER_KEY,
+                "POST",
+                "/bus",
+                ts,
+                &format!("n-future-{}", i),
+                &body,
+            );
+            ctl.handle_fleet_post("/bus", &headers, &body)
+        };
+        let before = now_ms();
+        let (st, out) = send(0);
+        assert_eq!(st, 200, "resp is {}", out);
+        let r = ctl.handle_bus_read(Some("build"), 0, 0);
+        let stored_at = r["events"][0]["at"].as_i64().unwrap();
+        assert!(
+            stored_at >= before && stored_at <= now_ms() + 60_000,
+            "stored at must be clamped near now, got {}",
+            stored_at
+        );
+        // A far-future timestamp must not bypass the per-sender rate limit.
+        for i in 1..crate::bus::BUS_RATE_PER_MIN {
+            let (st, out) = send(i);
+            assert_eq!(st, 200, "event {} resp is {}", i, out);
+        }
+        let (st, out) = send(crate::bus::BUS_RATE_PER_MIN);
+        assert_ne!(
+            st, 200,
+            "event beyond the rate limit must be refused: {}",
+            out
+        );
+        assert!(
+            out["error"].as_str().unwrap_or("").contains("rate limit"),
+            "unexpected error: {}",
+            out
+        );
+        let _ = fs::remove_dir_all(&home);
+    }
+
+    #[test]
+    fn pair_auto_refuses_removed_machine_id() {
+        let _guard = lock_env();
+        let home = format!("/tmp/bd_ctl_autopair_rm_{}", std::process::id());
+        let _ = fs::remove_dir_all(&home);
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let mut settings = config::load_settings();
+        settings.auto_pair = true;
+        settings.removed_peers = vec!["removed-machine-id".to_string()];
+        config::save_settings(&settings).unwrap();
+        let ctl = Control::start();
+        let listener = TcpListener::bind(("127.0.0.1", 0)).unwrap();
+        let port = listener.local_addr().unwrap().port();
+        let server = thread::spawn(move || {
+            let (mut s, _) = listener.accept().unwrap();
+            let _ = s.set_read_timeout(Some(Duration::from_millis(3000)));
+            let _ = read_http_request(&mut s, 64 * 1024);
+            let snap = json!({
+                "machine_id": "removed-machine-id",
+                "beacon_id": "bd-new-beacon-1234",
+                "machine_name": "RENAMED-PC"
+            })
+            .to_string();
+            write_http(&mut s, 200, "application/json", &snap);
+        });
+        let addr = format!("127.0.0.1:{}", port);
+        let body = json!({
+            "name": "RENAMED-PC",
+            "beacon_id": "bd-new-beacon-1234",
+            "addr": addr,
+            "key_hex": ""
+        })
+        .to_string();
+        let (st, out) = ctl.handle_pair_auto(&body, "127.0.0.1");
+        assert_eq!(st, 403, "resp is {}", out);
+        assert!(
+            out["error"].as_str().unwrap_or("").contains("removed"),
+            "unexpected error: {}",
+            out
+        );
+        let _ = server.join();
+        let _ = fs::remove_dir_all(&home);
+    }
+
+    #[test]
+    fn task_and_memory_flow_via_handlers() {
+        let _guard = lock_env();
+        let home = format!("/tmp/bd_ctl_autopilot_mem_{}", std::process::id());
+        let _ = fs::remove_dir_all(&home);
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let ctl = Control::start();
+        ctl.set_routes(test_routes());
+        // Memory: add -> read -> search.
+        let r = ctl.handle_memory_add("decision", "proj-a", "use one lock", Some(0));
+        assert_eq!(r["ok"], true, "resp is {}", r);
+        assert_eq!(r["note"]["kind"], "decision");
+        assert_eq!(r["note"]["from"], "pc-a/a1");
+        let r = ctl.handle_memory_read(Some("proj-a"), None, 0);
+        assert_eq!(r["notes"].as_array().unwrap().len(), 1);
+        let r = ctl.handle_memory_search("LOCK", None, 0);
+        assert_eq!(r["notes"].as_array().unwrap().len(), 1);
+        // Task: add -> next claims for a logged-in route account -> done.
+        let r = ctl.handle_task_add("ship feature", "detail here", "proj-a", Some(0));
+        assert_eq!(r["ok"], true, "resp is {}", r);
+        assert_eq!(r["task"]["status"], "pending");
+        let id = r["task"]["id"].as_str().unwrap().to_string();
+        let r = ctl.handle_task_list(Some("pending"), None);
+        assert_eq!(r["pending"], 1);
+        let r = ctl.handle_task_next();
+        assert_eq!(r["ok"], true, "resp is {}", r);
+        assert_eq!(r["account"], "a1");
+        assert_eq!(r["task"]["status"], "claimed");
+        let r = ctl.handle_task_done(&id, "done ok");
+        assert_eq!(r["ok"], true, "resp is {}", r);
+        assert_eq!(r["task"]["status"], "done");
+        assert_eq!(r["task"]["result"], "done ok");
+        // Nothing pending left: next returns a null task.
+        let r = ctl.handle_task_next();
+        assert_eq!(r["ok"], true, "resp is {}", r);
+        assert!(r["task"].is_null());
+        // Empty title is refused with ok=false.
+        let r = ctl.handle_task_add("   ", "", "", None);
+        assert_eq!(r["ok"], false, "resp is {}", r);
+        let _ = fs::remove_dir_all(&home);
+    }
+
+    #[test]
+    fn xpc_bus_pull_and_coordinator_lease() {
+        let _guard = lock_env();
+        let home = format!("/tmp/bd_ctl_xpc_{}", std::process::id());
+        let _ = fs::remove_dir_all(&home);
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let ctl = Control::start();
+        ctl.set_routes(test_routes());
+        // Remote pull returns events after since.
+        assert_eq!(ctl.handle_bus_post("build", "one", None)["ok"], true);
+        assert_eq!(ctl.handle_bus_post("build", "two", Some(0))["ok"], true);
+        let r = ctl.handle_remote_bus_pull("PC-B", "{\"since\":0}");
+        assert_eq!(r["ok"], true, "resp is {}", r);
+        assert_eq!(r["events"].as_array().unwrap().len(), 2);
+        assert_eq!(r["head"], 2);
+        let r = ctl.handle_remote_bus_pull("PC-B", "{\"since\":1}");
+        assert_eq!(r["events"].as_array().unwrap().len(), 1);
+        // Coord: claim, conflict, status, release.
+        let r = ctl.handle_coord("claim", Some("linux/a1"), Some(60_000));
+        assert_eq!(r["ok"], true, "resp is {}", r);
+        assert_eq!(r["lease"]["owner"], "linux/a1");
+        let r = ctl.handle_coord("claim", Some("windows/a2"), Some(60_000));
+        assert_eq!(r["ok"], false, "resp is {}", r);
+        assert!(
+            r["error"]
+                .as_str()
+                .unwrap_or("")
+                .contains("held by linux/a1"),
+            "resp is {}",
+            r
+        );
+        let r = ctl.handle_coord("status", None, None);
+        assert_eq!(r["ok"], true);
+        assert_eq!(r["active"], true);
+        assert_eq!(r["lease"]["owner"], "linux/a1");
+        let r = ctl.handle_coord("release", Some("linux/a1"), None);
+        assert_eq!(r["released"], true, "resp is {}", r);
+        let r = ctl.handle_coord("status", None, None);
+        assert_eq!(r["active"], false);
+        // A remote /bus event on topic coordinator with a later expiry moves the lease.
+        save_test_peer("PC-B", &TEST_PEER_KEY);
+        let future = now_ms() + 600_000;
+        let text = json!({"owner": "PC-B/a1", "until_ms": future}).to_string();
+        let body = json!({
+            "id": "ev-coord-1",
+            "topic": "coordinator",
+            "from": "a1",
+            "text": text,
+            "at": now_ms()
+        })
+        .to_string();
+        let ts = now_ms();
+        let headers = signed_headers(
+            "PC-B",
+            &TEST_PEER_KEY,
+            "POST",
+            "/bus",
+            ts,
+            "n-coord-1",
+            &body,
+        );
+        let (st, out) = ctl.handle_fleet_post("/bus", &headers, &body);
+        assert_eq!(st, 200, "resp is {}", out);
+        let r = ctl.handle_coord("status", None, None);
+        assert_eq!(r["active"], true, "resp is {}", r);
+        assert_eq!(r["lease"]["owner"], "PC-B/a1");
+        let _ = fs::remove_dir_all(&home);
+    }
+
+    #[test]
+    fn claim_flow_blocks_other_owner_and_releases() {
+        let _guard = lock_env();
+        let home = format!("/tmp/bd_ctl_claim_{}", std::process::id());
+        let _ = fs::remove_dir_all(&home);
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let ctl = Control::start();
+        ctl.set_routes(test_routes());
+        // First owner claims the path.
+        let r = ctl.handle_claim("src/app.rs", Some("linux/a1"), "layout", Some(60_000));
+        assert_eq!(r["ok"], true, "resp is {}", r);
+        assert_eq!(r["claim"]["path"], "src/app.rs");
+        assert_eq!(r["claim"]["owner"], "linux/a1");
+        // The list shows it.
+        let r = ctl.handle_claims();
+        assert_eq!(r["claims"].as_array().unwrap().len(), 1);
+        assert_eq!(r["claims"][0]["owner"], "linux/a1");
+        // A second owner is refused.
+        let r = ctl.handle_claim("./src//app.rs", Some("windows/a2"), "", Some(60_000));
+        assert_eq!(r["ok"], false, "resp is {}", r);
+        assert!(
+            r["error"]
+                .as_str()
+                .unwrap_or("")
+                .contains("claimed by linux/a1"),
+            "resp is {}",
+            r
+        );
+        // Release by the wrong owner does nothing.
+        let r = ctl.handle_claim_release("src/app.rs", Some("windows/a2"));
+        assert_eq!(r["released"], false, "resp is {}", r);
+        // Correct owner releases it.
+        let r = ctl.handle_claim_release("src/app.rs", Some("linux/a1"));
+        assert_eq!(r["released"], true, "resp is {}", r);
+        assert!(ctl.handle_claims()["claims"].as_array().unwrap().is_empty());
+        // Now the second owner can claim it.
+        let r = ctl.handle_claim("src/app.rs", Some("windows/a2"), "", Some(60_000));
+        assert_eq!(r["ok"], true, "resp is {}", r);
+        assert_eq!(r["claim"]["owner"], "windows/a2");
+        let _ = fs::remove_dir_all(&home);
+    }
 }
diff --git a/src/desktop.rs b/src/desktop.rs
index 895c410..b28ea8c 100644
--- a/src/desktop.rs
+++ b/src/desktop.rs
@@ -690,6 +690,9 @@ mod tests {
         assert_eq!(b, a);
         assert_eq!(cache.db_reads, 1, "unchanged db must not be reopened");
         // Add a row: the db file changes, so it is read once more.
+        // Windows file times tick in ~15 ms steps; wait one tick so the
+        // modification time of the db differs from the first scan.
+        std::thread::sleep(Duration::from_millis(30));
         {
             let conn = Connection::open(&db_path).unwrap();
             conn.execute_batch(
diff --git a/src/desktop_pane.rs b/src/desktop_pane.rs
index 7aaf0be..835a97f 100644
--- a/src/desktop_pane.rs
+++ b/src/desktop_pane.rs
@@ -18,6 +18,12 @@
 //! (bottom); with one desktop: desktop (top), terminal (bottom).
 //!
 //! CLI: `buffdeck --desktop-pane <status|show|stash|toggle|desk> [--json] [--cwd <dir>]`.
+//!
+//! On Windows the pane is tiled natively with Win32 (`SetWindowPos`), so no
+//! Hyprland is needed: `stash` hides the desktop window and `desk` stacks the
+//! desktops in the 36% right column (the desk terminal is Linux-only).
+
+#![cfg_attr(windows, allow(dead_code))]
 
 use serde_json::{Value, json};
 use std::path::{Path, PathBuf};
@@ -47,8 +53,7 @@ pub const MAX_DESK_DESKTOPS: usize = 2;
 /// Wait for the launched desk terminal window (ms).
 const TERM_WAIT_MS: u64 = 8_000;
 
-const USAGE: &str =
-    "usage: buffdeck --desktop-pane <status|show|stash|toggle|desk> [--json] [--cwd <dir>]";
+const USAGE: &str = "usage: buffdeck --desktop-pane <status|show|stash|toggle|desk|desk2> [--json] [--cwd <dir>]\n  desk   tile BuffDeck left and Freebuff Desktop right (one window per running app)\n  desk2  opt-in: also start a second Freebuff Desktop window (own profile) and stack both";
 
 #[derive(Clone, Copy, Debug, PartialEq, Eq)]
 pub enum PaneState {
@@ -143,7 +148,7 @@ impl PaneConfig {
         let hyprctl = env_nonempty("BUFFDECK_HYPRCTL_BIN").unwrap_or_else(|| "hyprctl".into());
         let app = env_nonempty("BUFFDECK_FREEBUFF_APP")
             .map(PathBuf::from)
-            .unwrap_or_else(|| home_dir().join(".local/bin/freebuff.AppImage"));
+            .unwrap_or_else(default_app_path);
         let ratio = env_nonempty("BUFFDECK_DESKTOP_RATIO")
             .and_then(|v| v.trim().parse::<f64>().ok())
             .filter(|r| r.is_finite() && (0.05..=20.0).contains(r))
@@ -173,6 +178,24 @@ fn home_dir() -> PathBuf {
         .unwrap_or_else(|| PathBuf::from("/"))
 }
 
+/// Default Freebuff Desktop app path for this OS.
+#[cfg(not(windows))]
+fn default_app_path() -> PathBuf {
+    home_dir().join(".local/bin/freebuff.AppImage")
+}
+
+/// Default Freebuff Desktop app path for this OS.
+#[cfg(windows)]
+fn default_app_path() -> PathBuf {
+    let local = std::env::var_os("LOCALAPPDATA")
+        .map(PathBuf::from)
+        .unwrap_or_else(|| home_dir().join(r"AppData\Local"));
+    local
+        .join("Programs")
+        .join("@codebufffreebuff-desktop")
+        .join("Freebuff.exe")
+}
+
 /// One Hyprland client (`hyprctl -j clients`), reduced to what the pane needs.
 #[derive(Clone, Debug, PartialEq)]
 struct Win {
@@ -1271,37 +1294,88 @@ fn real() -> (PaneConfig, RealRunner) {
 }
 
 /// Read-only pane status.
+#[cfg(not(windows))]
 pub fn status() -> PaneStatus {
     let (cfg, runner) = real();
     query_status(&runner, &cfg)
 }
 
+/// Read-only pane status.
+#[cfg(windows)]
+pub fn status() -> PaneStatus {
+    win::status()
+}
+
 /// Bring Freebuff Desktop beside BuffDeck (launching it when closed) at 62/38.
+#[cfg(not(windows))]
 pub fn show() -> PaneStatus {
     let (cfg, runner) = real();
     finish(&cfg, &runner, show_with(&runner, &cfg))
 }
 
+/// Bring Freebuff Desktop beside BuffDeck (launching it when closed) at 62/38.
+#[cfg(windows)]
+pub fn show() -> PaneStatus {
+    win::show()
+}
+
 /// Move Freebuff Desktop off the workspace to `special:desktop`.
+#[cfg(not(windows))]
 pub fn stash() -> PaneStatus {
     let (cfg, runner) = real();
     finish(&cfg, &runner, stash_with(&runner, &cfg))
 }
 
+/// Hide Freebuff Desktop (stash) on Windows.
+#[cfg(windows)]
+pub fn stash() -> PaneStatus {
+    win::stash()
+}
+
 /// Toggle the desktop pane: beside -> stash, otherwise -> show.
+#[cfg(not(windows))]
 pub fn toggle() -> PaneStatus {
     let (cfg, runner) = real();
     finish(&cfg, &runner, toggle_with(&runner, &cfg))
 }
 
+/// Toggle the desktop pane: beside -> stash, otherwise -> show.
+#[cfg(windows)]
+pub fn toggle() -> PaneStatus {
+    win::toggle()
+}
+
 /// Open the desk layout: BuffDeck left (64%); right column (36%) with desktop 1,
 /// a dedicated terminal (`buffdeck-desk`), and desktop 2. `cwd` is the folder
 /// for a newly opened desk terminal.
+#[cfg(not(windows))]
 pub fn open_desk(cwd: Option<&Path>) -> PaneStatus {
     let (cfg, runner) = real();
     finish(&cfg, &runner, desk_with(&runner, &cfg, cwd))
 }
 
+/// Open the desk layout on Windows: BuffDeck 64% left; desktops stacked in the
+/// 36% right column (no desk terminal).
+#[cfg(windows)]
+pub fn open_desk(cwd: Option<&Path>) -> PaneStatus {
+    win::open_desk_api(cwd)
+}
+
+/// Opt-in on Linux: same desk layout as `open_desk` (Hyprland can stack two
+/// running desktop windows already).
+#[cfg(not(windows))]
+pub fn open_desk_second(cwd: Option<&Path>) -> PaneStatus {
+    open_desk(cwd)
+}
+
+/// Opt-in on Windows: start a second Freebuff Desktop window with its own
+/// profile folder when fewer than two are running, then stack both in the desk
+/// column. Not the default: `desk` keeps one window per running app.
+#[cfg(windows)]
+pub fn open_desk_second(cwd: Option<&Path>) -> PaneStatus {
+    win::open_desk_second_api(cwd)
+}
+
 /// CLI entry point for `buffdeck --desktop-pane ...`; returns the exit code.
 pub fn cli(args: &[String]) -> i32 {
     let mut json = false;
@@ -1351,6 +1425,7 @@ pub fn cli(args: &[String]) -> i32 {
         "stash" => stash(),
         "toggle" => toggle(),
         "desk" => open_desk(cwd.as_deref()),
+        "desk2" => open_desk_second(cwd.as_deref()),
         other => {
             eprintln!("buffdeck --desktop-pane: unknown action {other}\n{USAGE}");
             return 2;
@@ -1364,6 +1439,904 @@ pub fn cli(args: &[String]) -> i32 {
     0
 }
 
+// ------------------------------------------------------------ Windows backend
+//
+// Native Win32 tiling for the desktop pane: no compositor or Hyprland needed.
+// Windows are found by process image (BuffDeck vs Freebuff Desktop) and placed
+// with SetWindowPos on the work area of the monitor that holds BuffDeck.
+// "Stash" hides the desktop window; "beside" keeps BuffDeck left (ratio share)
+// and Desktop right; "desk" gives BuffDeck 64% left and stacks the desktops in
+// the 36% right column (no desk terminal on Windows).
+
+#[cfg(windows)]
+#[allow(unsafe_op_in_unsafe_fn)]
+mod win {
+    use super::*;
+    use std::sync::Once;
+    use windows_sys::Win32::Foundation::{CloseHandle, HWND, LPARAM, RECT};
+    use windows_sys::Win32::Graphics::Gdi::{
+        GetMonitorInfoW, MONITOR_DEFAULTTONEAREST, MONITORINFO, MonitorFromWindow,
+    };
+    use windows_sys::Win32::System::Threading::{
+        OpenProcess, PROCESS_QUERY_LIMITED_INFORMATION, QueryFullProcessImageNameW,
+    };
+    use windows_sys::Win32::UI::HiDpi::{
+        DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2, SetProcessDpiAwarenessContext,
+    };
+    use windows_sys::Win32::UI::WindowsAndMessaging::{
+        EnumWindows, GW_OWNER, GWL_EXSTYLE, GWL_STYLE, GetClassNameW, GetSystemMetrics, GetWindow,
+        GetWindowLongPtrW, GetWindowPlacement, GetWindowRect, GetWindowTextW,
+        GetWindowThreadProcessId, IsIconic, IsWindowVisible, IsZoomed, SM_CXSCREEN, SM_CYSCREEN,
+        SW_HIDE, SW_RESTORE, SW_SHOWNOACTIVATE, SWP_NOACTIVATE, SWP_NOZORDER, SetWindowPos,
+        ShowWindow, WINDOWPLACEMENT, WS_CAPTION, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW,
+    };
+
+    /// Max pixel difference between a window edge and its target slot.
+    const TOLERANCE: i32 = 32;
+
+    #[derive(Clone, Copy, Debug, PartialEq, Eq)]
+    enum Kind {
+        Deck,
+        Desktop,
+    }
+
+    /// One top-level window owned by BuffDeck or Freebuff Desktop.
+    #[derive(Clone, Debug, PartialEq, Eq)]
+    struct W {
+        hwnd: isize,
+        pid: u32,
+        kind: Kind,
+        title: String,
+        visible: bool,
+        minimized: bool,
+        zoomed: bool,
+        x: i32,
+        y: i32,
+        w: i32,
+        h: i32,
+    }
+
+    /// Classify one executable path for the pane, or None for other apps.
+    fn win_kind(exe: &str, app: &Path) -> Option<Kind> {
+        let norm = exe.replace('/', "\\").to_ascii_lowercase();
+        let want = app
+            .to_string_lossy()
+            .replace('/', "\\")
+            .to_ascii_lowercase();
+        if !want.is_empty() && norm == want {
+            return Some(Kind::Desktop);
+        }
+        if norm.ends_with("\\@codebufffreebuff-desktop\\freebuff.exe") {
+            return Some(Kind::Desktop);
+        }
+        if norm.ends_with("\\buffdeck.exe") {
+            return Some(Kind::Deck);
+        }
+        None
+    }
+
+    /// BuffDeck left (ratio share) and Freebuff Desktop right.
+    fn split_panes(
+        work: (i32, i32, i32, i32),
+        ratio: f64,
+    ) -> ((i32, i32, i32, i32), (i32, i32, i32, i32)) {
+        let (x, y, w, h) = work;
+        let frac = (ratio / (1.0 + ratio)).clamp(0.05, 0.95);
+        let deck_w = ((w as f64) * frac).round() as i32;
+        ((x, y, deck_w, h), (x + deck_w, y, w - deck_w, h))
+    }
+
+    /// Desk layout: BuffDeck 64% left; desktops stacked in the 36% right column.
+    fn desk_panes(
+        work: (i32, i32, i32, i32),
+        desktops: usize,
+    ) -> ((i32, i32, i32, i32), Vec<(i32, i32, i32, i32)>) {
+        let (x, y, w, h) = work;
+        let deck_w = ((w as f64) * (1.0 - DESK_COLUMN_SHARE)).round() as i32;
+        let n = desktops.clamp(1, MAX_DESK_DESKTOPS) as i32;
+        let mut out = Vec::with_capacity(n as usize);
+        for i in 0..n {
+            let top = y + h * i / n;
+            let bottom = y + h * (i + 1) / n;
+            out.push((x + deck_w, top, w - deck_w, bottom - top));
+        }
+        ((x, y, deck_w, h), out)
+    }
+
+    fn near(a: (i32, i32, i32, i32), b: (i32, i32, i32, i32)) -> bool {
+        (a.0 - b.0).abs() <= TOLERANCE
+            && (a.1 - b.1).abs() <= TOLERANCE
+            && (a.2 - b.2).abs() <= TOLERANCE
+            && (a.3 - b.3).abs() <= TOLERANCE
+    }
+
+    /// True when the desktop window sits directly right of BuffDeck, same top/height.
+    fn beside(deck: &W, desktop: &W) -> bool {
+        desktop.visible
+            && !desktop.minimized
+            && !desktop.zoomed
+            && deck.w > 0
+            && desktop.w > 0
+            && (desktop.x - (deck.x + deck.w)).abs() <= TOLERANCE
+            && (desktop.y - deck.y).abs() <= TOLERANCE
+            && (desktop.h - deck.h).abs() <= TOLERANCE
+    }
+
+    fn pick_desktop<'a>(wins: &'a [W], deck: Option<&W>) -> Option<&'a W> {
+        let desks = || wins.iter().filter(|w| w.kind == Kind::Desktop);
+        if let Some(d) = deck
+            && let Some(w) = desks().find(|w| w.visible && !w.minimized && beside(d, w))
+        {
+            return Some(w);
+        }
+        desks()
+            .find(|w| w.visible && !w.minimized)
+            .or_else(|| desks().find(|w| w.visible))
+            .or_else(|| desks().next())
+    }
+
+    fn build(cfg: &PaneConfig, wins: &[W]) -> PaneStatus {
+        let deck = wins.iter().find(|w| w.kind == Kind::Deck);
+        let desktop = pick_desktop(wins, deck);
+        let state = match (deck, desktop) {
+            (None, _) => PaneState::NoDeck,
+            (Some(_), None) => PaneState::Closed,
+            (Some(_), Some(w)) if !w.visible || w.minimized => PaneState::Stashed,
+            (Some(d), Some(w)) if beside(d, w) => PaneState::Beside,
+            (Some(_), Some(_)) => PaneState::Separate,
+        };
+        let share = match (state, deck, desktop) {
+            (PaneState::Beside, Some(d), Some(w)) if d.w + w.w > 0 => {
+                Some(d.w as f64 / (d.w + w.w) as f64 * 100.0)
+            }
+            _ => None,
+        };
+        let message = match state {
+            PaneState::Beside => match share {
+                Some(pct) => format!(
+                    "Freebuff Desktop is beside BuffDeck ({pct:.0}% / {:.0}%)",
+                    100.0 - pct
+                ),
+                None => "Freebuff Desktop is beside BuffDeck".into(),
+            },
+            PaneState::Separate => {
+                "Freebuff Desktop is not tiled beside BuffDeck; run show to tile it".into()
+            }
+            PaneState::Stashed => {
+                "Freebuff Desktop is stashed (hidden or minimized); toggle or show brings it back"
+                    .into()
+            }
+            PaneState::Closed => {
+                "Freebuff Desktop is not running (show or toggle starts it)".into()
+            }
+            PaneState::NoDeck => "BuffDeck window not found; start BuffDeck first.".into(),
+            PaneState::Unavailable => "window control is not available".into(),
+        };
+        PaneStatus {
+            state,
+            desktop_running: desktop.is_some(),
+            desktop_on_deck_workspace: state == PaneState::Beside,
+            deck_workspace: None,
+            desktop_workspace: None,
+            deck_addr: deck.map(|w| format!("0x{:x}", w.hwnd)),
+            desktop_addr: desktop.map(|w| format!("0x{:x}", w.hwnd)),
+            ratio: cfg.ratio,
+            deck_share_pct: share,
+            floating: false,
+            message,
+        }
+    }
+
+    fn init_dpi() {
+        static ONCE: Once = Once::new();
+        ONCE.call_once(|| unsafe {
+            let _ = SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
+        });
+    }
+
+    fn to_hwnd(v: isize) -> HWND {
+        v as *mut core::ffi::c_void
+    }
+
+    unsafe fn process_exe(pid: u32) -> Option<String> {
+        let p = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
+        if p.is_null() {
+            return None;
+        }
+        let mut buf = [0u16; 1024];
+        let mut len = buf.len() as u32;
+        let ok = QueryFullProcessImageNameW(p, 0, buf.as_mut_ptr(), &mut len);
+        CloseHandle(p);
+        if ok == 0 {
+            return None;
+        }
+        Some(String::from_utf16_lossy(&buf[..len as usize]))
+    }
+
+    struct EnumCtx<'a> {
+        app: &'a Path,
+        out: Vec<W>,
+    }
+
+    unsafe extern "system" fn enum_proc(h: HWND, l: LPARAM) -> i32 {
+        let ctx = &mut *(l as *mut EnumCtx<'_>);
+        let ex = GetWindowLongPtrW(h, GWL_EXSTYLE) as u32;
+        let style = GetWindowLongPtrW(h, GWL_STYLE) as u32;
+        if ex & (WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE) != 0 || style & WS_CAPTION == 0 {
+            return 1;
+        }
+        if !GetWindow(h, GW_OWNER).is_null() {
+            return 1;
+        }
+        let mut cbuf = [0u16; 128];
+        let clen = GetClassNameW(h, cbuf.as_mut_ptr(), cbuf.len() as i32);
+        if String::from_utf16_lossy(&cbuf[..clen.max(0) as usize])
+            .eq_ignore_ascii_case("Chrome_WidgetWin_0")
+        {
+            return 1;
+        }
+        let mut tbuf = [0u16; 256];
+        let tlen = GetWindowTextW(h, tbuf.as_mut_ptr(), tbuf.len() as i32);
+        let title = String::from_utf16_lossy(&tbuf[..tlen.max(0) as usize]);
+        if title.is_empty() {
+            return 1;
+        }
+        let iconic = IsIconic(h) != 0;
+        let mut r: RECT = std::mem::zeroed();
+        if iconic {
+            // Minimized windows report a tiny off-screen rect; use the normal rect.
+            let mut wp: WINDOWPLACEMENT = std::mem::zeroed();
+            wp.length = std::mem::size_of::<WINDOWPLACEMENT>() as u32;
+            if GetWindowPlacement(h, &mut wp) == 0
+                || wp.rcNormalPosition.right <= wp.rcNormalPosition.left
+            {
+                return 1;
+            }
+            r = wp.rcNormalPosition;
+        } else if GetWindowRect(h, &mut r) == 0 {
+            return 1;
+        }
+        let (w, hgt) = (r.right - r.left, r.bottom - r.top);
+        if w < 200 || hgt < 120 {
+            return 1;
+        }
+        let mut pid = 0u32;
+        GetWindowThreadProcessId(h, &mut pid);
+        if pid == 0 {
+            return 1;
+        }
+        let Some(exe) = process_exe(pid) else {
+            return 1;
+        };
+        let Some(kind) = win_kind(&exe, ctx.app) else {
+            return 1;
+        };
+        ctx.out.push(W {
+            hwnd: h as isize,
+            pid,
+            kind,
+            title,
+            visible: IsWindowVisible(h) != 0,
+            minimized: iconic,
+            zoomed: IsZoomed(h) != 0,
+            x: r.left,
+            y: r.top,
+            w,
+            h: hgt,
+        });
+        1
+    }
+
+    fn read_windows(cfg: &PaneConfig) -> Vec<W> {
+        let mut ctx = EnumCtx {
+            app: cfg.app.as_path(),
+            out: Vec::new(),
+        };
+        unsafe {
+            EnumWindows(Some(enum_proc), &mut ctx as *mut EnumCtx<'_> as LPARAM);
+        }
+        ctx.out
+    }
+
+    unsafe fn work_area(anchor: HWND) -> (i32, i32, i32, i32) {
+        let mon = MonitorFromWindow(anchor, MONITOR_DEFAULTTONEAREST);
+        if !mon.is_null() {
+            let mut mi: MONITORINFO = std::mem::zeroed();
+            mi.cbSize = std::mem::size_of::<MONITORINFO>() as u32;
+            if GetMonitorInfoW(mon, &mut mi) != 0 {
+                let r = mi.rcWork;
+                return (r.left, r.top, r.right - r.left, r.bottom - r.top);
+            }
+        }
+        unsafe {
+            (
+                0,
+                0,
+                GetSystemMetrics(SM_CXSCREEN),
+                GetSystemMetrics(SM_CYSCREEN),
+            )
+        }
+    }
+
+    unsafe fn place(h: HWND, r: (i32, i32, i32, i32)) {
+        if IsIconic(h) != 0 || IsZoomed(h) != 0 {
+            ShowWindow(h, SW_RESTORE);
+        }
+        if IsWindowVisible(h) == 0 {
+            ShowWindow(h, SW_SHOWNOACTIVATE);
+        }
+        SetWindowPos(
+            h,
+            std::ptr::null_mut(),
+            r.0,
+            r.1,
+            r.2,
+            r.3,
+            SWP_NOZORDER | SWP_NOACTIVATE,
+        );
+    }
+
+    fn sleep_ms(ms: u64) {
+        std::thread::sleep(Duration::from_millis(ms));
+    }
+
+    fn launch(app: &Path) -> Result<(), String> {
+        Command::new(app)
+            .stdin(Stdio::null())
+            .stdout(Stdio::null())
+            .stderr(Stdio::null())
+            .spawn()
+            .map(|_| ())
+            .map_err(|e| format!("could not start {}: {e}", app.display()))
+    }
+
+    fn wait_for_desktop(cfg: &PaneConfig) -> (Vec<W>, bool, u64) {
+        let mut waited = 0u64;
+        loop {
+            sleep_ms(cfg.poll_ms);
+            waited = waited.saturating_add(cfg.poll_ms);
+            let wins = read_windows(cfg);
+            if wins.iter().any(|w| w.kind == Kind::Desktop) {
+                return (wins, true, waited);
+            }
+            if waited >= cfg.launch_wait_ms {
+                return (wins, false, waited);
+            }
+        }
+    }
+
+    /// Profile folder for the opt-in second Freebuff Desktop window.
+    fn second_desktop_dir() -> PathBuf {
+        crate::config::buffdeck_home().join("desk").join("b")
+    }
+
+    /// Start a second Freebuff Desktop with its own profile folder
+    /// (`--user-data-dir` + `FREEBUFF_DESKTOP_STATE_PATH`), like the deebuff
+    /// reference app does for its extra profiles. Opt-in only.
+    fn launch_second(app: &Path) -> Result<(), String> {
+        use std::os::windows::process::CommandExt;
+        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
+        let dir = second_desktop_dir();
+        std::fs::create_dir_all(&dir)
+            .map_err(|e| format!("could not create {}: {e}", dir.display()))?;
+        let userdata = dir.join("userdata");
+        let state = dir.join("state");
+        let cwd = crate::config::default_cwd();
+        // Start-Process detaches the new window from our stdio/handles, so a
+        // CLI run of `desk2` returns at once.
+        let quote = |s: String| s.replace('\'', "''");
+        let script = format!(
+            "Start-Process -FilePath '{}' -ArgumentList '{}' -WorkingDirectory '{}'",
+            quote(app.display().to_string()),
+            quote(format!("--user-data-dir={}", userdata.display())),
+            quote(cwd)
+        );
+        Command::new("powershell.exe")
+            .args(["-NoProfile", "-NonInteractive", "-Command", &script])
+            .env("FREEBUFF_DESKTOP_STATE_PATH", &state)
+            .creation_flags(CREATE_NO_WINDOW)
+            .stdin(Stdio::null())
+            .stdout(Stdio::null())
+            .stderr(Stdio::null())
+            .status()
+            .map_err(|e| format!("could not start a second Freebuff Desktop: {e}"))?;
+        Ok(())
+    }
+
+    fn wait_for_new_desktop(
+        cfg: &PaneConfig,
+        before: &[isize],
+        max_wait_ms: u64,
+    ) -> (Vec<W>, bool, u64) {
+        let mut waited = 0u64;
+        loop {
+            sleep_ms(cfg.poll_ms);
+            waited = waited.saturating_add(cfg.poll_ms);
+            let wins = read_windows(cfg);
+            if wins
+                .iter()
+                .any(|w| w.kind == Kind::Desktop && !before.contains(&w.hwnd))
+            {
+                return (wins, true, waited);
+            }
+            if waited >= max_wait_ms {
+                return (wins, false, waited);
+            }
+        }
+    }
+
+    fn desk_score(w: &W) -> (u8, i64) {
+        let shown = if w.visible && !w.minimized { 1u8 } else { 0 };
+        (shown, (w.w as i64) * (w.h as i64))
+    }
+
+    /// One window per running Freebuff Desktop process, best window first.
+    /// A single process can own more than one top-level window; never stack
+    /// two windows of the same process.
+    fn desk_windows(wins: &[W]) -> Vec<W> {
+        let mut best: Vec<W> = Vec::new();
+        for w in wins.iter().filter(|w| w.kind == Kind::Desktop) {
+            if let Some(i) = best.iter().position(|b| b.pid == w.pid) {
+                if desk_score(w) > desk_score(&best[i]) {
+                    best[i] = w.clone();
+                }
+            } else {
+                best.push(w.clone());
+            }
+        }
+        best.sort_by_key(|w| std::cmp::Reverse(desk_score(w)));
+        best
+    }
+
+    fn arrange_beside(cfg: &PaneConfig, wins: &[W]) -> PaneStatus {
+        let Some(deck) = wins.iter().find(|w| w.kind == Kind::Deck) else {
+            let mut out = build(cfg, wins);
+            out.message = "BuffDeck window not found; start BuffDeck first.".into();
+            return out;
+        };
+        let Some(desk) = pick_desktop(wins, Some(deck)) else {
+            return build(cfg, wins);
+        };
+        let work = unsafe { work_area(to_hwnd(deck.hwnd)) };
+        let (_, srect) = split_panes(work, cfg.ratio);
+        // Place the desktop first: Electron enforces a minimum window width, so
+        // the right column may be wider than planned. Give BuffDeck the rest.
+        unsafe {
+            place(to_hwnd(desk.hwnd), srect);
+        }
+        let mid = read_windows(cfg);
+        let col_w = mid
+            .iter()
+            .find(|w| w.hwnd == desk.hwnd)
+            .map(|w| w.w)
+            .unwrap_or(srect.2)
+            .max(srect.2);
+        let col_x = work.0 + work.2 - col_w;
+        let drect = (work.0, work.1, work.2 - col_w, work.3);
+        let srect = (col_x, work.1, col_w, work.3);
+        unsafe {
+            place(to_hwnd(deck.hwnd), drect);
+            place(to_hwnd(desk.hwnd), srect);
+        }
+        let now = read_windows(cfg);
+        let mut out = build(cfg, &now);
+        if !matches!(out.state, PaneState::Beside) {
+            out.message = format!(
+                "Could not tile Freebuff Desktop beside BuffDeck. {}",
+                out.message
+            );
+        }
+        out
+    }
+
+    fn show_now() -> PaneStatus {
+        let cfg = PaneConfig::from_env();
+        let wins = read_windows(&cfg);
+        let st = build(&cfg, &wins);
+        match st.state {
+            PaneState::NoDeck => {
+                let mut out = st;
+                out.message = "BuffDeck window not found; start BuffDeck first.".into();
+                return out;
+            }
+            PaneState::Closed => {
+                if !cfg.app.is_file() {
+                    let mut out = st;
+                    out.message = format!(
+                        "Freebuff Desktop app not found at {}. Set BUFFDECK_FREEBUFF_APP to its path.",
+                        cfg.app.display()
+                    );
+                    return out;
+                }
+                if let Err(e) = launch(&cfg.app) {
+                    let mut out = st;
+                    out.message = e;
+                    return out;
+                }
+                let (w, found, waited) = wait_for_desktop(&cfg);
+                if !found {
+                    let mut out = build(&cfg, &w);
+                    out.message = format!(
+                        "Freebuff Desktop is starting (waited {waited} ms); press toggle or show again in a few seconds"
+                    );
+                    return out;
+                }
+                return arrange_beside(&cfg, &w);
+            }
+            _ => {}
+        }
+        arrange_beside(&cfg, &wins)
+    }
+
+    fn stash_now() -> PaneStatus {
+        let cfg = PaneConfig::from_env();
+        let wins = read_windows(&cfg);
+        let st = build(&cfg, &wins);
+        match st.state {
+            PaneState::NoDeck => {
+                let mut out = st;
+                out.message = "BuffDeck window not found; nothing to tuck beside.".into();
+                out
+            }
+            PaneState::Closed => {
+                let mut out = st;
+                out.message = "Freebuff Desktop is not running; nothing to stash.".into();
+                out
+            }
+            PaneState::Stashed => {
+                let mut out = st;
+                out.message = "Freebuff Desktop is stashed (hidden).".into();
+                out
+            }
+            _ => {
+                // The app can own more than one top-level window; hide them all
+                // so the pane is fully stashed.
+                for desk in wins.iter().filter(|w| w.kind == Kind::Desktop) {
+                    unsafe {
+                        ShowWindow(to_hwnd(desk.hwnd), SW_HIDE);
+                    }
+                }
+                let now = read_windows(&cfg);
+                let mut out = build(&cfg, &now);
+                if out.state == PaneState::Stashed {
+                    out.message = "Freebuff Desktop is stashed (hidden).".into();
+                }
+                out
+            }
+        }
+    }
+
+    fn toggle_now() -> PaneStatus {
+        let cfg = PaneConfig::from_env();
+        let wins = read_windows(&cfg);
+        let st = build(&cfg, &wins);
+        match st.state {
+            PaneState::Beside | PaneState::Separate => stash_now(),
+            PaneState::Stashed | PaneState::Closed => show_now(),
+            PaneState::NoDeck => {
+                let mut out = st;
+                out.message = "BuffDeck window not found; start BuffDeck first.".into();
+                out
+            }
+            PaneState::Unavailable => st,
+        }
+    }
+
+    fn open_desk(cwd: Option<&Path>, second: bool) -> PaneStatus {
+        let _ = cwd; // no desk terminal on Windows
+        let cfg = PaneConfig::from_env();
+        let wins = read_windows(&cfg);
+        let Some(deck) = wins.iter().find(|w| w.kind == Kind::Deck).cloned() else {
+            let mut out = build(&cfg, &wins);
+            out.message = "BuffDeck window not found; start BuffDeck first.".into();
+            return out;
+        };
+        let mut wins = wins;
+        if !wins.iter().any(|w| w.kind == Kind::Desktop) {
+            if !cfg.app.is_file() {
+                let mut out = build(&cfg, &wins);
+                out.message = format!(
+                    "Freebuff Desktop app not found at {}. Set BUFFDECK_FREEBUFF_APP to its path.",
+                    cfg.app.display()
+                );
+                return out;
+            }
+            if let Err(e) = launch(&cfg.app) {
+                let mut out = build(&cfg, &wins);
+                out.message = e;
+                return out;
+            }
+            let (w, found, waited) = wait_for_desktop(&cfg);
+            wins = w;
+            if !found {
+                let mut out = build(&cfg, &wins);
+                out.message = format!(
+                    "Freebuff Desktop is starting (waited {waited} ms); press desk again in a few seconds"
+                );
+                return out;
+            }
+        }
+        let mut extra_note = String::new();
+        if second && desk_windows(&wins).len() < MAX_DESK_DESKTOPS {
+            if !cfg.app.is_file() {
+                let mut out = build(&cfg, &wins);
+                out.message = format!(
+                    "Freebuff Desktop app not found at {}. Set BUFFDECK_FREEBUFF_APP to its path.",
+                    cfg.app.display()
+                );
+                return out;
+            }
+            let before: Vec<isize> = wins
+                .iter()
+                .filter(|w| w.kind == Kind::Desktop)
+                .map(|w| w.hwnd)
+                .collect();
+            if let Err(e) = launch_second(&cfg.app) {
+                let mut out = build(&cfg, &wins);
+                out.message = e;
+                return out;
+            }
+            // A fresh profile can be slow on its first start; give it 45 s.
+            let (w, found, waited) =
+                wait_for_new_desktop(&cfg, &before, cfg.launch_wait_ms.max(45_000));
+            wins = w;
+            if !found {
+                let mut out = build(&cfg, &wins);
+                out.message = format!(
+                    "A second Freebuff Desktop window did not open (waited {waited} ms). The opt-in second window uses its own profile folder {}; sign in there if it asks, then run desk2 again.",
+                    second_desktop_dir().display()
+                );
+                return out;
+            }
+            extra_note = format!(
+                " Second Freebuff Desktop is opt-in and uses its own profile ({}).",
+                second_desktop_dir().display()
+            );
+        }
+        let all_desks = desk_windows(&wins);
+        let more = all_desks.len() > MAX_DESK_DESKTOPS;
+        let desks: Vec<W> = all_desks.into_iter().take(MAX_DESK_DESKTOPS).collect();
+        let work = unsafe { work_area(to_hwnd(deck.hwnd)) };
+        let (_, srects) = desk_panes(work, desks.len());
+        // Place the desktops first: Electron enforces a minimum window width, so
+        // the right column may be wider than 36%. Shrink the deck to make room.
+        unsafe {
+            for (d, r) in desks.iter().zip(srects.iter()) {
+                place(to_hwnd(d.hwnd), *r);
+            }
+        }
+        let mid = read_windows(&cfg);
+        let col_w = desks
+            .iter()
+            .filter_map(|d| mid.iter().find(|w| w.hwnd == d.hwnd).map(|w| w.w))
+            .max()
+            .unwrap_or(srects[0].2)
+            .max(srects[0].2);
+        let col_x = work.0 + work.2 - col_w;
+        let drect = (work.0, work.1, work.2 - col_w, work.3);
+        let n = desks.len() as i32;
+        let srects: Vec<(i32, i32, i32, i32)> = (0..n)
+            .map(|i| {
+                let top = work.1 + work.3 * i / n;
+                let bottom = work.1 + work.3 * (i + 1) / n;
+                (col_x, top, col_w, bottom - top)
+            })
+            .collect();
+        unsafe {
+            place(to_hwnd(deck.hwnd), drect);
+            for (d, r) in desks.iter().zip(srects.iter()) {
+                place(to_hwnd(d.hwnd), *r);
+            }
+        }
+        let now = read_windows(&cfg);
+        let mut out = build(&cfg, &now);
+        let placed_ok = desks.iter().zip(srects.iter()).all(|(d, r)| {
+            now.iter().any(|w| {
+                w.hwnd == d.hwnd && w.visible && !w.minimized && near((w.x, w.y, w.w, w.h), *r)
+            })
+        });
+        let stack = if desks.len() > 1 {
+            "Freebuff Desktop 1 (top), Freebuff Desktop 2 (bottom)"
+        } else {
+            "Freebuff Desktop"
+        };
+        let mut msg = format!("Desk open: BuffDeck 64% left; right column 36%: {stack}.");
+        if !placed_ok {
+            msg.push_str(" Layout is partial.");
+        }
+        if more {
+            msg.push_str(" Only 2 of the running Freebuff Desktop processes were placed.");
+        }
+        msg.push_str(&extra_note);
+        msg.push_str(" The desk terminal is not available on Windows.");
+        out.message = msg;
+        out
+    }
+
+    pub(super) fn status() -> PaneStatus {
+        init_dpi();
+        let cfg = PaneConfig::from_env();
+        let wins = read_windows(&cfg);
+        build(&cfg, &wins)
+    }
+
+    pub(super) fn show() -> PaneStatus {
+        init_dpi();
+        show_now()
+    }
+
+    pub(super) fn stash() -> PaneStatus {
+        init_dpi();
+        stash_now()
+    }
+
+    pub(super) fn toggle() -> PaneStatus {
+        init_dpi();
+        toggle_now()
+    }
+
+    pub(super) fn open_desk_api(cwd: Option<&Path>) -> PaneStatus {
+        init_dpi();
+        open_desk(cwd, false)
+    }
+
+    pub(super) fn open_desk_second_api(cwd: Option<&Path>) -> PaneStatus {
+        init_dpi();
+        open_desk(cwd, true)
+    }
+
+    #[cfg(test)]
+    mod tests {
+        use super::*;
+
+        fn c() -> PaneConfig {
+            PaneConfig {
+                hyprctl: String::new(),
+                app: PathBuf::from(
+                    r"C:\Users\x\AppData\Local\Programs\@codebufffreebuff-desktop\Freebuff.exe",
+                ),
+                terminal: String::new(),
+                ratio: DEFAULT_RATIO,
+                launch_wait_ms: 0,
+                poll_ms: 1,
+            }
+        }
+
+        fn w(
+            kind: Kind,
+            hwnd: isize,
+            visible: bool,
+            minimized: bool,
+            r: (i32, i32, i32, i32),
+        ) -> W {
+            W {
+                hwnd,
+                pid: hwnd as u32,
+                kind,
+                title: String::from("Freebuff Desktop"),
+                visible,
+                minimized,
+                zoomed: false,
+                x: r.0,
+                y: r.1,
+                w: r.2,
+                h: r.3,
+            }
+        }
+
+        #[test]
+        fn win_kind_matches_desktop_and_deck() {
+            assert_eq!(
+                win_kind(r"C:\Apps\buffdeck.exe", Path::new("x")),
+                Some(Kind::Deck)
+            );
+            assert_eq!(
+                win_kind(
+                    r"c:\users\b1ndl\appdata\local\programs\@codebufffreebuff-desktop\Freebuff.exe",
+                    Path::new("x")
+                ),
+                Some(Kind::Desktop)
+            );
+            assert_eq!(
+                win_kind(
+                    r"C:\Users\x\custom\Freebuff.exe",
+                    Path::new(r"C:\Users\x\custom\Freebuff.exe")
+                ),
+                Some(Kind::Desktop)
+            );
+            assert_eq!(
+                win_kind(r"C:\Windows\System32\notepad.exe", Path::new("x")),
+                None
+            );
+            assert_eq!(
+                win_kind(r"C:\Users\x\.config\manicode\freebuff.exe", Path::new("x")),
+                None
+            );
+        }
+
+        #[test]
+        fn split_panes_uses_ratio() {
+            let (deck, desk) = split_panes((0, 0, 1920, 1040), DEFAULT_RATIO);
+            assert_eq!(deck, (0, 0, 1190, 1040));
+            assert_eq!(desk, (1190, 0, 730, 1040));
+            let (deck, desk) = split_panes((100, 50, 1000, 800), 1.0);
+            assert_eq!(deck, (100, 50, 500, 800));
+            assert_eq!(desk, (600, 50, 500, 800));
+        }
+
+        #[test]
+        fn desk_panes_stacks_desktops_in_right_column() {
+            let (deck, cols) = desk_panes((0, 0, 1920, 1080), 2);
+            assert_eq!(deck, (0, 0, 1229, 1080));
+            assert_eq!(cols, vec![(1229, 0, 691, 540), (1229, 540, 691, 540)]);
+            let (deck, cols) = desk_panes((0, 0, 1920, 1080), 1);
+            assert_eq!(deck, (0, 0, 1229, 1080));
+            assert_eq!(cols, vec![(1229, 0, 691, 1080)]);
+        }
+
+        #[test]
+        fn build_reports_states() {
+            let c = c();
+            let deck = w(Kind::Deck, 0x11, true, false, (0, 0, 1190, 1040));
+            let desk = w(Kind::Desktop, 0x22, true, false, (1190, 0, 730, 1040));
+            let st = build(&c, &[deck.clone(), desk.clone()]);
+            assert_eq!(st.state, PaneState::Beside);
+            assert!(st.desktop_on_deck_workspace);
+            assert_eq!(st.deck_addr.as_deref(), Some("0x11"));
+            assert_eq!(st.desktop_addr.as_deref(), Some("0x22"));
+            assert!(st.deck_share_pct.unwrap() > 61.0 && st.deck_share_pct.unwrap() < 63.0);
+            assert!(st.message.contains("62% / 38%"), "{}", st.message);
+
+            let moved = w(Kind::Desktop, 0x22, true, false, (100, 100, 900, 700));
+            let st = build(&c, &[deck.clone(), moved]);
+            assert_eq!(st.state, PaneState::Separate);
+
+            // A second Freebuff window that is not beside the deck must not
+            // hide the one that is (or short of that, must not be picked over it).
+            let other = w(Kind::Desktop, 0x33, true, false, (198, 75, 1456, 908));
+            let st = build(&c, &[other.clone(), deck.clone(), desk.clone()]);
+            assert_eq!(st.state, PaneState::Beside);
+            assert_eq!(st.desktop_addr.as_deref(), Some("0x22"));
+
+            let hidden = w(Kind::Desktop, 0x22, false, false, (1190, 0, 730, 1040));
+            let st = build(&c, &[deck.clone(), hidden]);
+            assert_eq!(st.state, PaneState::Stashed);
+
+            let min = w(Kind::Desktop, 0x22, true, true, (1190, 0, 730, 1040));
+            let st = build(&c, &[deck.clone(), min]);
+            assert_eq!(st.state, PaneState::Stashed);
+
+            let st = build(&c, &[deck]);
+            assert_eq!(st.state, PaneState::Closed);
+            assert!(!st.desktop_running);
+
+            let st = build(&c, &[desk]);
+            assert_eq!(st.state, PaneState::NoDeck);
+        }
+
+        #[test]
+        fn desk_windows_uses_one_window_per_process() {
+            let mut a = w(Kind::Desktop, 0x22, true, false, (0, 0, 736, 516));
+            a.pid = 10;
+            a.title = String::from("Freebuff: One free AI for everything");
+            let mut b = w(Kind::Desktop, 0x23, true, false, (0, 0, 1056, 516));
+            b.pid = 10;
+            let mut c = w(Kind::Desktop, 0x24, true, false, (0, 0, 736, 516));
+            c.pid = 20;
+            let mut hidden = w(Kind::Desktop, 0x25, false, false, (0, 0, 900, 700));
+            hidden.pid = 10;
+            let dw = desk_windows(&[a, hidden, b.clone(), c.clone()]);
+            assert_eq!(dw.len(), 2, "one window per Freebuff Desktop process");
+            assert!(
+                dw.iter().any(|w| w.hwnd == b.hwnd),
+                "larger visible window wins"
+            );
+            assert!(dw.iter().any(|w| w.hwnd == c.hwnd));
+            assert!(desk_windows(&[]).is_empty());
+        }
+    }
+}
+
 #[cfg(test)]
 mod tests {
     use super::*;
diff --git a/src/fleet.rs b/src/fleet.rs
index 1f95fb9..a24a2d9 100644
--- a/src/fleet.rs
+++ b/src/fleet.rs
@@ -362,6 +362,7 @@ fn handle_fleet_conn(
         | ("POST", "/msg-reply")
         | ("POST", "/mail")
         | ("POST", "/bus")
+        | ("POST", "/bus-pull")
         | ("POST", "/ctl-action")
         | ("POST", "/pair/complete")
         | ("POST", "/pair/auto") => {
@@ -481,6 +482,7 @@ pub struct ShareInfo {
     pub port: u16,
 }
 
+#[cfg(unix)]
 fn bind_discovery_socket() -> Option<UdpSocket> {
     use std::os::fd::FromRawFd;
     if !crate::config::discovery_enabled() {
@@ -515,6 +517,26 @@ fn bind_discovery_socket() -> Option<UdpSocket> {
     }
 }
 
+/// Windows: bind the discovery port with SO_REUSEADDR so several instances on
+/// the same PC can listen (the same trick as SO_REUSEPORT on Linux).
+#[cfg(not(unix))]
+fn bind_discovery_socket() -> Option<UdpSocket> {
+    if !crate::config::discovery_enabled() {
+        return None;
+    }
+    let port = crate::config::discovery_port();
+    let socket = socket2::Socket::new(
+        socket2::Domain::IPV4,
+        socket2::Type::DGRAM,
+        Some(socket2::Protocol::UDP),
+    )
+    .ok()?;
+    let _ = socket.set_reuse_address(true);
+    let addr = std::net::SocketAddr::from((Ipv4Addr::UNSPECIFIED, port));
+    socket.bind(&addr.into()).ok()?;
+    Some(socket.into())
+}
+
 fn subnet_broadcast(ip: Ipv4Addr) -> Ipv4Addr {
     let o = ip.octets();
     Ipv4Addr::new(o[0], o[1], o[2], 255)
diff --git a/src/history.rs b/src/history.rs
index 3bf5c63..bde49f5 100644
--- a/src/history.rs
+++ b/src/history.rs
@@ -1156,18 +1156,12 @@ pub fn stop_external_cli(pid: u32) -> bool {
     if pid <= 1 || pid == std::process::id() || !pid_is_freebuff_cli(pid) {
         return false;
     }
-    // SAFETY: plain libc signal call; pid was checked as a Freebuff CLI above.
-    unsafe {
-        libc::kill(pid as i32, libc::SIGTERM);
-    }
+    crate::platform::terminate_pid(pid);
     if wait_pid_gone(pid, 1_200) {
         return true;
     }
     if pid_is_freebuff_cli(pid) {
-        // SAFETY: plain libc signal call; pid is still a Freebuff CLI.
-        unsafe {
-            libc::kill(pid as i32, libc::SIGKILL);
-        }
+        crate::platform::kill_pid(pid);
     }
     wait_pid_gone(pid, 800)
 }
@@ -1880,6 +1874,7 @@ mod tests {
         let _ = fs::remove_dir_all(&base);
     }
 
+    #[cfg(unix)]
     #[test]
     fn stop_external_cli_stops_a_freebuff_process_only() {
         use std::process::{Command, Stdio};
diff --git a/src/instance.rs b/src/instance.rs
index 08d1c81..f2aada6 100644
--- a/src/instance.rs
+++ b/src/instance.rs
@@ -34,6 +34,7 @@ impl Drop for InstanceLock {
 }
 
 /// State (field 3) and start time (field 22) of `pid` from `/proc/<pid>/stat`.
+#[cfg(not(windows))]
 fn proc_stat(pid: u32) -> Option<(char, u64)> {
     let text = fs::read_to_string(format!("/proc/{}/stat", pid)).ok()?;
     // The command name can contain spaces and ')': split after the last ')'.
@@ -45,6 +46,35 @@ fn proc_stat(pid: u32) -> Option<(char, u64)> {
     Some((state, ticks))
 }
 
+/// Windows: true when `pid` exists and has not exited.
+#[cfg(windows)]
+fn win_pid_running(pid: u32) -> bool {
+    use windows_sys::Win32::Foundation::{CloseHandle, STILL_ACTIVE};
+    use windows_sys::Win32::System::Threading::{
+        GetExitCodeProcess, OpenProcess, PROCESS_QUERY_LIMITED_INFORMATION,
+    };
+    unsafe {
+        let h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
+        if h.is_null() {
+            return false;
+        }
+        let mut code: u32 = 0;
+        let ok = GetExitCodeProcess(h, &mut code);
+        CloseHandle(h);
+        ok != 0 && code == STILL_ACTIVE as u32
+    }
+}
+
+/// Windows stand-in for `proc_stat`: a live process looks like ('R', 0).
+#[cfg(windows)]
+fn proc_stat(pid: u32) -> Option<(char, u64)> {
+    if win_pid_running(pid) {
+        Some(('R', 0))
+    } else {
+        None
+    }
+}
+
 /// True when `pid` exists and is not a zombie or dead process.
 pub fn pid_running(pid: u32) -> bool {
     matches!(proc_stat(pid), Some((state, _)) if state != 'Z' && state != 'X')
diff --git a/src/login.rs b/src/login.rs
index d8e25d5..7bbbb00 100644
--- a/src/login.rs
+++ b/src/login.rs
@@ -369,31 +369,47 @@ pub fn open_url_candidates(url: &str, custom_bin: Option<&str>) -> Vec<(String,
         seen.push(bin.clone());
         out.push((bin, args));
     };
-    push("xdg-open".into(), vec![url.to_string()]);
-    push("gio".into(), vec!["open".into(), url.to_string()]);
-    if let Ok(browser) = std::env::var("BROWSER") {
-        for entry in browser.split(':') {
-            let mut parts = entry.split_whitespace();
-            if let Some(bin) = parts.next() {
-                let mut args: Vec<String> = parts.map(str::to_string).collect();
-                args.push(url.to_string());
-                push(bin.to_string(), args);
+    #[cfg(windows)]
+    {
+        // `start` returns at once and hands the URL to the default browser.
+        // The empty title argument is required so a quoted URL is not taken as a title.
+        push(
+            "cmd".into(),
+            vec!["/C".into(), "start".into(), "".into(), url.to_string()],
+        );
+        push(
+            "rundll32".into(),
+            vec!["url.dll,FileProtocolHandler".into(), url.to_string()],
+        );
+    }
+    #[cfg(not(windows))]
+    {
+        push("xdg-open".into(), vec![url.to_string()]);
+        push("gio".into(), vec!["open".into(), url.to_string()]);
+        if let Ok(browser) = std::env::var("BROWSER") {
+            for entry in browser.split(':') {
+                let mut parts = entry.split_whitespace();
+                if let Some(bin) = parts.next() {
+                    let mut args: Vec<String> = parts.map(str::to_string).collect();
+                    args.push(url.to_string());
+                    push(bin.to_string(), args);
+                }
             }
         }
-    }
-    for bin in [
-        "sensible-browser",
-        "x-www-browser",
-        "google-chrome",
-        "chromium",
-        "chromium-browser",
-        "firefox",
-        "brave-browser",
-        "microsoft-edge",
-        "vivaldi",
-        "opera",
-    ] {
-        push(bin.into(), vec![url.to_string()]);
+        for bin in [
+            "sensible-browser",
+            "x-www-browser",
+            "google-chrome",
+            "chromium",
+            "chromium-browser",
+            "firefox",
+            "brave-browser",
+            "microsoft-edge",
+            "vivaldi",
+            "opera",
+        ] {
+            push(bin.into(), vec![url.to_string()]);
+        }
     }
     out
 }
@@ -710,6 +726,7 @@ mod tests {
         }
     }
 
+    #[cfg(not(windows))]
     #[test]
     fn open_url_candidates_chain_and_custom_override() {
         let (bin, args) = open_url_spec("https://x.test/a", Some("/tmp/fake-open"));
@@ -734,4 +751,26 @@ mod tests {
         );
         assert!(!spawn_open_url("file:///etc/passwd"));
     }
+
+    #[cfg(windows)]
+    #[test]
+    fn open_url_candidates_windows_uses_cmd_start() {
+        let (bin, args) = open_url_spec("https://x.test/a", None);
+        assert_eq!(bin, "cmd");
+        assert_eq!(
+            args,
+            vec![
+                "/C".to_string(),
+                "start".to_string(),
+                "".to_string(),
+                "https://x.test/a".to_string()
+            ]
+        );
+        let custom = open_url_candidates("https://x.test/a", Some("C:/fake-open.exe"));
+        assert_eq!(custom.len(), 1);
+        assert_eq!(custom[0].0, "C:/fake-open.exe");
+        assert!(!spawn_open_url(
+            "file:///C:/Windows/System32/drivers/etc/hosts"
+        ));
+    }
 }
diff --git a/src/mail.rs b/src/mail.rs
index 9d9364c..30eafec 100644
--- a/src/mail.rs
+++ b/src/mail.rs
@@ -9,6 +9,11 @@
 use serde::{Deserialize, Serialize};
 use std::fs;
 use std::path::PathBuf;
+use std::sync::Mutex;
+
+/// One process-wide lock for every mail read-modify-write, so concurrent
+/// requests (fleet threads, local ctl threads) never overwrite each other.
+static MAIL_LOCK: Mutex<()> = Mutex::new(());
 
 /// Longest mail text (one line, same limit as agent messages).
 pub const MAX_MAIL_CHARS: usize = 2000;
@@ -114,6 +119,7 @@ pub fn deliver(from: &str, slot: usize, text: &str, now: i64) -> Result<MailMess
         return Err("empty mail".into());
     }
     let from: String = from.trim().chars().take(80).collect();
+    let _guard = MAIL_LOCK.lock().unwrap_or_else(|e| e.into_inner());
     let mut list = load();
     let recent = list
         .iter()
@@ -168,6 +174,7 @@ pub fn mark_read(ids: &[String], now: i64) -> usize {
     if ids.is_empty() {
         return 0;
     }
+    let _guard = MAIL_LOCK.lock().unwrap_or_else(|e| e.into_inner());
     let mut list = load();
     let mut n = 0;
     for m in &mut list {
@@ -188,7 +195,9 @@ pub fn unread_counts() -> Vec<usize> {
     (0..crate::config::MAX_PROFILES)
         .map(|s| {
             let tag = slot_tag(s);
-            list.iter().filter(|m| m.to == tag && m.read_at == 0).count()
+            list.iter()
+                .filter(|m| m.to == tag && m.read_at == 0)
+                .count()
         })
         .collect()
 }
@@ -232,9 +241,9 @@ mod tests {
             assert_eq!(unread(None).len(), 1);
             assert_eq!(unread_counts(), vec![0, 1, 0, 0]);
             // A second read marks it read; unread drops to zero.
-            assert_eq!(mark_read(&[m.id.clone()], now + 1), 1);
+            assert_eq!(mark_read(std::slice::from_ref(&m.id), now + 1), 1);
             assert!(unread(Some(1)).is_empty());
-            assert_eq!(mark_read(&[m.id.clone()], now + 2), 0);
+            assert_eq!(mark_read(std::slice::from_ref(&m.id), now + 2), 0);
             // Empty text and bad slots are refused.
             assert!(deliver("pc-a/a1", 1, "   ", now).is_err());
             assert!(deliver("pc-a/a1", 9, "x", now).is_err());
@@ -292,4 +301,54 @@ mod tests {
             assert_eq!(list[0].text, "m5");
         });
     }
+
+    #[test]
+    fn concurrent_deliver_loses_no_mail() {
+        let _guard = crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner());
+        let home = std::env::temp_dir().join(format!(
+            "bd_mail_test_concurrent_{}_{}",
+            std::process::id(),
+            std::time::SystemTime::now()
+                .duration_since(std::time::UNIX_EPOCH)
+                .map(|d| d.as_nanos())
+                .unwrap_or(0)
+        ));
+        let _ = fs::remove_dir_all(&home);
+        fs::create_dir_all(&home).unwrap();
+        let prev = std::env::var_os("BUFFDECK_HOME");
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let now = 1_700_000_000_000i64;
+        let mut handles = Vec::new();
+        for t in 0..8u64 {
+            handles.push(std::thread::spawn(move || {
+                for i in 0..5u64 {
+                    deliver(
+                        &format!("pc-a/t{}", t),
+                        0,
+                        &format!("msg-{}-{}", t, i),
+                        now + (t * 5 + i) as i64,
+                    )
+                    .unwrap();
+                }
+            }));
+        }
+        for h in handles {
+            h.join().unwrap();
+        }
+        let list = load();
+        assert_eq!(list.len(), 40);
+        for t in 0..8u64 {
+            for i in 0..5u64 {
+                let want = format!("msg-{}-{}", t, i);
+                assert!(list.iter().any(|m| m.text == want), "missing {}", want);
+            }
+        }
+        match prev {
+            Some(v) => unsafe { std::env::set_var("BUFFDECK_HOME", v) },
+            None => unsafe { std::env::remove_var("BUFFDECK_HOME") },
+        }
+        let _ = fs::remove_dir_all(&home);
+    }
 }
diff --git a/src/main.rs b/src/main.rs
index 981e377..182ffc7 100644
--- a/src/main.rs
+++ b/src/main.rs
@@ -2,12 +2,14 @@ mod account_limits;
 mod actions;
 mod app;
 mod attachments;
+mod autopilot;
 mod backup;
 mod brain;
 mod budgets;
 mod bus;
 mod charts;
 mod checks;
+mod claims;
 mod cli_release;
 mod compare;
 mod config;
@@ -23,12 +25,14 @@ mod log;
 mod login;
 mod mail;
 mod mailbox;
-mod night;
+mod memory;
 mod msg_cli;
+mod night;
 mod notify;
 mod onboarding;
 mod panel;
 mod peers;
+mod platform;
 mod project;
 mod prompts;
 mod pty_session;
@@ -58,6 +62,7 @@ mod views_prompts;
 mod views_settings;
 mod views_stats;
 mod widgets;
+mod xpc;
 
 use gpui_kit::*;
 
diff --git a/src/memory.rs b/src/memory.rs
new file mode 100644
index 0000000..3f9bfba
--- /dev/null
+++ b/src/memory.rs
@@ -0,0 +1,304 @@
+//! Shared memory: a small note log that keeps the things people and agents
+//! forget between chats: decisions, status, handoffs and project notes.
+//!
+//! Cost model: reading and writing memory is a file operation. Nothing here
+//! starts a chat, types a prompt, or calls an LLM. Agents record and read
+//! memory during their own turn with `buffdeck-msg memory ...`.
+
+use serde::{Deserialize, Serialize};
+use std::fs;
+use std::path::PathBuf;
+use std::sync::Mutex;
+
+/// One process-wide lock for every memory read-modify-write, so concurrent
+/// requests never overwrite each other.
+static MEMORY_LOCK: Mutex<()> = Mutex::new(());
+
+/// Longest memory note (one line, same limit as agent messages).
+pub const MAX_MEM_TEXT: usize = 2000;
+/// Oldest notes are dropped above this many saved notes.
+pub const MAX_MEM_NOTES: usize = 1000;
+
+#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
+pub struct MemoryNote {
+    pub id: String,
+    pub kind: String,
+    pub project: String,
+    pub from: String,
+    pub text: String,
+    pub at: i64,
+}
+
+#[derive(Clone, Debug, Default, Serialize, Deserialize)]
+struct MemoryFile {
+    #[serde(default)]
+    notes: Vec<MemoryNote>,
+}
+
+pub fn memory_path() -> PathBuf {
+    crate::config::buffdeck_home().join("memory.json")
+}
+
+fn load_file() -> MemoryFile {
+    let Ok(text) = fs::read_to_string(memory_path()) else {
+        return MemoryFile::default();
+    };
+    serde_json::from_str::<MemoryFile>(&text).unwrap_or_default()
+}
+
+fn save_file(f: &MemoryFile) -> Result<(), String> {
+    let path = memory_path();
+    if let Some(parent) = path.parent() {
+        fs::create_dir_all(parent).map_err(|e| e.to_string())?;
+    }
+    let body = serde_json::to_string_pretty(f).map_err(|e| e.to_string())?;
+    let tmp = path.with_extension(format!("json.tmp.{}", std::process::id()));
+    fs::write(&tmp, body.as_bytes()).map_err(|e| e.to_string())?;
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::PermissionsExt;
+        let _ = fs::set_permissions(&tmp, fs::Permissions::from_mode(0o600));
+    }
+    fs::rename(&tmp, &path).map_err(|e| {
+        let _ = fs::remove_file(&tmp);
+        e.to_string()
+    })
+}
+
+/// Clean a memory kind: lowercase letters, digits and '-' only, max 24 chars.
+/// An empty or invalid result becomes "note".
+pub fn clean_kind(raw: &str) -> String {
+    let k: String = raw
+        .trim()
+        .to_ascii_lowercase()
+        .chars()
+        .filter(|c| c.is_ascii_alphanumeric() || *c == '-')
+        .take(24)
+        .collect();
+    if k.is_empty() { "note".into() } else { k }
+}
+
+/// Append one note. Returns the stored note. Refuses empty text.
+pub fn add(
+    kind: &str,
+    project: &str,
+    from: &str,
+    text: &str,
+    at: i64,
+) -> Result<MemoryNote, String> {
+    let kind = clean_kind(kind);
+    let text = crate::control::truncate_chars(&crate::control::collapse_text(text), MAX_MEM_TEXT);
+    if text.is_empty() {
+        return Err("empty memory text".into());
+    }
+    let project: String = project.trim().chars().take(200).collect();
+    let from: String = from.trim().chars().take(80).collect();
+    let r = crate::peers::random_bytes(4);
+    let hex: String = r.iter().map(|b| format!("{:02x}", b)).collect();
+    let id = format!("n{:x}{}", at.max(0), hex);
+    let note = MemoryNote {
+        id,
+        kind,
+        project,
+        from,
+        text,
+        at,
+    };
+    let _guard = MEMORY_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let mut f = load_file();
+    f.notes.push(note.clone());
+    while f.notes.len() > MAX_MEM_NOTES {
+        f.notes.remove(0);
+    }
+    save_file(&f)?;
+    Ok(note)
+}
+
+fn matches_project(note: &MemoryNote, project: Option<&str>) -> bool {
+    match project.map(|p| p.trim()).filter(|p| !p.is_empty()) {
+        None => true,
+        Some(p) => note.project.eq_ignore_ascii_case(p),
+    }
+}
+
+fn matches_kind(note: &MemoryNote, kind: Option<&str>) -> bool {
+    match kind
+        .map(|k| k.trim().to_ascii_lowercase())
+        .filter(|k| !k.is_empty())
+    {
+        None => true,
+        Some(k) => note.kind.eq_ignore_ascii_case(&k),
+    }
+}
+
+/// Notes newest last, optionally filtered by project and kind. `limit > 0`
+/// keeps the newest `limit` matching notes.
+pub fn notes(project: Option<&str>, kind: Option<&str>, limit: usize) -> Vec<MemoryNote> {
+    let _guard = MEMORY_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let mut out: Vec<MemoryNote> = load_file()
+        .notes
+        .into_iter()
+        .filter(|n| matches_project(n, project) && matches_kind(n, kind))
+        .collect();
+    if limit > 0 && out.len() > limit {
+        out = out.split_off(out.len() - limit);
+    }
+    out
+}
+
+/// Search notes by a case-insensitive substring in text, project, kind or
+/// from. An empty query behaves like [`notes`] (project filter still applies).
+pub fn search(query: &str, project: Option<&str>, limit: usize) -> Vec<MemoryNote> {
+    let q = query.trim().to_ascii_lowercase();
+    if q.is_empty() {
+        return notes(project, None, limit);
+    }
+    let _guard = MEMORY_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let mut out: Vec<MemoryNote> = load_file()
+        .notes
+        .into_iter()
+        .filter(|n| matches_project(n, project))
+        .filter(|n| {
+            n.text.to_ascii_lowercase().contains(&q)
+                || n.project.to_ascii_lowercase().contains(&q)
+                || n.kind.to_ascii_lowercase().contains(&q)
+                || n.from.to_ascii_lowercase().contains(&q)
+        })
+        .collect();
+    if limit > 0 && out.len() > limit {
+        out = out.split_off(out.len() - limit);
+    }
+    out
+}
+
+#[cfg(test)]
+mod tests {
+    use super::*;
+
+    fn with_home<T>(tag: &str, f: impl FnOnce() -> T) -> T {
+        let _guard = crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner());
+        let home = std::env::temp_dir().join(format!(
+            "bd_memory_test_{}_{}_{}",
+            tag,
+            std::process::id(),
+            std::time::SystemTime::now()
+                .duration_since(std::time::UNIX_EPOCH)
+                .map(|d| d.as_nanos())
+                .unwrap_or(0)
+        ));
+        let _ = fs::remove_dir_all(&home);
+        fs::create_dir_all(&home).unwrap();
+        let prev = std::env::var_os("BUFFDECK_HOME");
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let out = f();
+        match prev {
+            Some(v) => unsafe { std::env::set_var("BUFFDECK_HOME", v) },
+            None => unsafe { std::env::remove_var("BUFFDECK_HOME") },
+        }
+        let _ = fs::remove_dir_all(&home);
+        out
+    }
+
+    #[test]
+    fn add_list_filter_and_limit() {
+        with_home("list", || {
+            let now = 1_700_000_000_000i64;
+            let a = add("Decision", "proj-a", "pc/a1", "use  mutex\nfor writes", now).unwrap();
+            let b = add("status", "proj-b", "pc/a2", "build is green", now + 1).unwrap();
+            let c = add("decision", "proj-a", "pc/a1", "ship on friday", now + 2).unwrap();
+            assert_eq!(a.kind, "decision");
+            assert_eq!(a.text, "use mutex for writes");
+            assert_eq!(b.kind, "status");
+            assert_eq!(notes(None, None, 0).len(), 3);
+            assert_eq!(notes(Some("proj-a"), None, 0).len(), 2);
+            assert_eq!(notes(Some("PROJ-A"), None, 0).len(), 2);
+            assert_eq!(notes(Some("proj-a"), Some("decision"), 0).len(), 2);
+            assert_eq!(notes(None, Some("status"), 0).len(), 1);
+            let limited = notes(None, None, 2);
+            assert_eq!(limited.len(), 2);
+            assert_eq!(limited[0].id, b.id);
+            assert_eq!(limited[1].id, c.id);
+            // Empty text is refused.
+            assert!(add("note", "", "pc/a1", "   ", now).is_err());
+            // Kind cleaning.
+            assert_eq!(clean_kind(" Decision!! 2 "), "decision2");
+            assert_eq!(clean_kind("!!!"), "note");
+            assert_eq!(clean_kind(&"a".repeat(80)).len(), 24);
+        });
+    }
+
+    #[test]
+    fn search_finds_text_and_misses_other() {
+        with_home("search", || {
+            let now = 1_700_000_000_000i64;
+            add(
+                "decision",
+                "proj-a",
+                "pc/a1",
+                "the login token lives in keyring",
+                now,
+            )
+            .unwrap();
+            add(
+                "handoff",
+                "proj-b",
+                "pc/a2",
+                "next step is the parser",
+                now + 1,
+            )
+            .unwrap();
+            let hit = search("KEYRING", None, 0);
+            assert_eq!(hit.len(), 1);
+            assert_eq!(hit[0].project, "proj-a");
+            assert!(search("banana", None, 0).is_empty());
+            assert_eq!(search("proj-b", None, 0).len(), 1);
+            assert_eq!(search("parser", Some("proj-a"), 0).len(), 0);
+            // Empty query behaves like notes.
+            assert_eq!(search("", None, 0).len(), 2);
+            assert_eq!(search("", None, 1).len(), 1);
+        });
+    }
+
+    #[test]
+    fn cap_keeps_newest_notes() {
+        with_home("cap", || {
+            let now = 1_700_000_000_000i64;
+            for i in 0..(MAX_MEM_NOTES + 5) {
+                add("note", "p", "pc/a1", &format!("n{}", i), now + i as i64).unwrap();
+            }
+            let list = notes(None, None, 0);
+            assert_eq!(list.len(), MAX_MEM_NOTES);
+            assert_eq!(list[0].text, "n5");
+            assert_eq!(list.last().unwrap().text, format!("n{}", MAX_MEM_NOTES + 4));
+        });
+    }
+
+    #[test]
+    fn concurrent_add_loses_no_notes() {
+        with_home("concurrent", || {
+            let now = 1_700_000_000_000i64;
+            let mut handles = Vec::new();
+            for t in 0..8 {
+                handles.push(std::thread::spawn(move || {
+                    for i in 0..5 {
+                        add(
+                            "note",
+                            "concurrent",
+                            &format!("pc/a{}", t + 1),
+                            &format!("thread {} note {}", t, i),
+                            now + t as i64 * 10 + i,
+                        )
+                        .unwrap();
+                    }
+                }));
+            }
+            for h in handles {
+                h.join().unwrap();
+            }
+            let list = notes(Some("concurrent"), None, 0);
+            assert_eq!(list.len(), 40);
+        });
+    }
+}
diff --git a/src/msg_cli.rs b/src/msg_cli.rs
index 9f53ca1..f19492b 100644
--- a/src/msg_cli.rs
+++ b/src/msg_cli.rs
@@ -123,6 +123,9 @@ fn print_help() {
         "  buffdeck-msg brain start                   start or show the brain chat in <buffdeck-home>/brain"
     );
     println!("  buffdeck-msg brain ask <text>              send an instruction to the brain chat");
+    println!(
+        "  buffdeck-msg brain auto-dispatch on|off   let away/night mode send tasks to idle accounts on its own"
+    );
     println!(
         "  buffdeck-msg brain away on | off           let the brain work by itself while you are away"
     );
@@ -142,7 +145,7 @@ fn print_help() {
     println!(
         "  buffdeck-msg queue edit|move|delete <id> ... | fix [id] | undo [id] | clear | pause | resume"
     );
-        println!(
+    println!(
         "  buffdeck-msg mail send <target[,target...]> <text>   passive mail: no chat start, no prompt, no tokens on the target"
     );
     println!(
@@ -159,12 +162,46 @@ fn print_help() {
         "  buffdeck-msg bus wait [--topic T] [--since N] [--timeout N] block until a new event arrives (exit 2 on timeout)"
     );
     println!("  buffdeck-msg bus status                    show bus topics and head sequence");
+    println!(
+        "  buffdeck-msg bus pull [<peer>]             catch up on bus events from paired PCs (no peer = all)"
+    );
+    println!(
+        "  buffdeck-msg coord claim|renew|status|release [--ttl N]   coordinator lease: one PC/brain in control"
+    );
+    println!(
+        "  buffdeck-msg claim <path> [--note text] [--ttl N] [--owner NAME]   claim a file so two agents do not edit it at once"
+    );
+    println!("  buffdeck-msg claim list | claims       show active file claims with time left");
+    println!(
+        "  buffdeck-msg claim release <path> [--owner NAME] | unclaim <path>   release a file claim"
+    );
+    println!(
+        "  buffdeck-msg memory add <kind> <text> [--project P]   save a decision, status, handoff or note"
+    );
+    println!(
+        "  buffdeck-msg memory read [--project P] [--kind K] [--limit N]   read shared memory (zero cost)"
+    );
+    println!("  buffdeck-msg memory search <words> [--project P]   search shared memory");
+    println!(
+        "  buffdeck-msg task add <title> [--detail <text>] [--project P] [--priority high|normal|low]   add an autopilot task"
+    );
+    println!("  buffdeck-msg task list [--status S] [--project P]   list autopilot tasks");
+    println!(
+        "  buffdeck-msg task next                      claim the next pending task for the best idle signed-in account"
+    );
+    println!(
+        "  buffdeck-msg task dispatch [--to aN]        claim the next task and send it to an idle account"
+    );
+    println!(
+        "  buffdeck-msg task claim <id> <aN> | done <id> [result] | fail <id> [result] | reopen <id> | rm <id>"
+    );
     println!(
         "  buffdeck-msg night on|off|status           night mode: the brain takes over, PC stays awake, task list keeps agents working"
     );
     println!(
-        "  buffdeck-msg ask <target[,target...]> <text> [--timeout N] [--hold N]"
+        "  buffdeck-msg night schedule <HH:MM> <HH:MM>|off   start and end night mode from the local clock"
     );
+    println!("  buffdeck-msg ask <target[,target...]> <text> [--timeout N] [--hold N]");
     println!(
         "                                             send and wait for the reply (default {}s, max {})",
         DEFAULT_TIMEOUT_SECS, MAX_TIMEOUT_SECS
@@ -805,6 +842,19 @@ pub fn cli(args: &[String]) -> i32 {
                 "start" | "open" => json!({"action": "start"}),
                 "idle" | "sleep" => json!({"action": "idle"}),
                 "wake" => json!({"action": "wake"}),
+                "auto-dispatch" | "autodispatch" => {
+                    let on = match rest.get(1).map(|s| s.trim().to_ascii_lowercase()) {
+                        Some(ref v) if matches!(v.as_str(), "on" | "1" | "yes" | "true") => true,
+                        Some(ref v) if matches!(v.as_str(), "off" | "0" | "no" | "false") => false,
+                        _ => {
+                            eprintln!(
+                                "buffdeck-msg: usage: buffdeck-msg brain auto-dispatch on|off"
+                            );
+                            return 1;
+                        }
+                    };
+                    json!({"action": "autodispatch", "on": on})
+                }
                 "away" => {
                     let on = match rest.get(1).map(|s| s.trim().to_ascii_lowercase()) {
                         Some(ref v) if matches!(v.as_str(), "on" | "1" | "yes" | "true") => true,
@@ -830,7 +880,7 @@ pub fn cli(args: &[String]) -> i32 {
                 }
                 other => {
                     eprintln!(
-                        "buffdeck-msg: unknown brain command '{}' (use status|on [auto|aN]|off|start|ask|away|idle|wake)",
+                        "buffdeck-msg: unknown brain command '{}' (use status|on [auto|aN]|off|start|ask|away|idle|wake|auto-dispatch on|off)",
                         other
                     );
                     return 1;
@@ -877,6 +927,23 @@ pub fn cli(args: &[String]) -> i32 {
                             v.get("pending").and_then(|x| x.as_u64()).unwrap_or(0),
                             v.get("ticks").and_then(|x| x.as_u64()).unwrap_or(0)
                         );
+                        println!("  auto-dispatch: {}", on_off(get_bool("auto_dispatch")));
+                        println!(
+                            "  work: tasks {} pending / {} claimed; mail {} unread; queue {}; idle accounts {}",
+                            v.get("tasks_pending").and_then(|x| x.as_u64()).unwrap_or(0),
+                            v.get("tasks_claimed").and_then(|x| x.as_u64()).unwrap_or(0),
+                            v.get("mail_unread").and_then(|x| x.as_u64()).unwrap_or(0),
+                            v.get("queue_waiting").and_then(|x| x.as_u64()).unwrap_or(0),
+                            v.get("idle_accounts")
+                                .and_then(|x| x.as_array())
+                                .map(|a| a
+                                    .iter()
+                                    .filter_map(|x| x.as_str())
+                                    .collect::<Vec<_>>()
+                                    .join(","))
+                                .filter(|s| !s.is_empty())
+                                .unwrap_or_else(|| "none".into())
+                        );
                         let note = get_str("note");
                         if !note.is_empty() {
                             println!("  note: {}", note);
@@ -1642,6 +1709,12 @@ pub fn cli(args: &[String]) -> i32 {
         }
         "night" => night_cli(&env, rest),
         "bus" => bus_cli(&env, rest, from_slot),
+        "coord" => coord_cli(&env, rest),
+        "claim" => claims_cli(&env, rest, "claim"),
+        "claims" => claims_cli(&env, rest, "claims"),
+        "unclaim" => claims_cli(&env, rest, "unclaim"),
+        "memory" => memory_cli(&env, rest, from_slot),
+        "task" => task_cli(&env, rest, from_slot),
         "mail" => mail_cli(&env, rest, from_slot),
         other => {
             eprintln!("buffdeck-msg: unknown command '{}'", other);
@@ -1667,39 +1740,64 @@ fn night_cli(env: &CtlEnv, rest: &[String]) -> i32 {
         "status" | "show" => json!({"action": "status"}),
         "on" | "enable" | "start" => json!({"action": "night", "on": true}),
         "off" | "disable" | "stop" => json!({"action": "night", "on": false}),
+        "schedule" => {
+            let args: Vec<&str> = rest[1..]
+                .iter()
+                .map(|s| s.trim())
+                .filter(|s| !s.is_empty())
+                .collect();
+            let (start, end) = if args.is_empty()
+                || args[0].eq_ignore_ascii_case("off")
+                || args[0].eq_ignore_ascii_case("none")
+            {
+                (String::new(), String::new())
+            } else if args.len() >= 2 {
+                (args[0].to_string(), args[1].to_string())
+            } else {
+                eprintln!("buffdeck-msg: usage: buffdeck-msg night schedule <HH:MM> <HH:MM> | off");
+                return 1;
+            };
+            let req = json!({"action": "night-schedule", "start": start, "end": end});
+            return match ctl_request(env, "POST", "/ctl/brain", Some(&req.to_string()), 5000) {
+                Ok(resp) => {
+                    let v: Value = serde_json::from_str(&resp).unwrap_or(Value::Null);
+                    if v.get("ok").and_then(|x| x.as_bool()) == Some(true) {
+                        if start.is_empty() {
+                            println!("night schedule: off");
+                        } else {
+                            println!("night schedule: {} → {}", start, end);
+                        }
+                        0
+                    } else {
+                        eprintln!(
+                            "buffdeck-msg: {}",
+                            v.get("error")
+                                .and_then(|x| x.as_str())
+                                .unwrap_or("schedule failed")
+                        );
+                        1
+                    }
+                }
+                Err(e) => {
+                    eprintln!("buffdeck-msg: {}", e);
+                    1
+                }
+            };
+        }
         other => {
             eprintln!(
-                "buffdeck-msg: unknown night command '{}' (use status|on|off)",
+                "buffdeck-msg: unknown night command '{}' (use status|on|off|schedule)",
                 other
             );
             return 1;
         }
     };
+    let requested_on = matches!(sub.as_str(), "on" | "enable" | "start");
     match ctl_request(env, "POST", "/ctl/brain", Some(&req.to_string()), 5000) {
         Ok(resp) => {
             let v: Value = serde_json::from_str(&resp).unwrap_or(Value::Null);
-            let on_off = |b: bool| if b { "on" } else { "off" };
-            let night = v
-                .get("night")
-                .and_then(|x| x.as_bool())
-                .unwrap_or(matches!(sub.as_str(), "on" | "enable" | "start"));
-            if is_status {
-                println!("night: {}", on_off(night));
-                println!(
-                    "  brain: {}",
-                    on_off(v.get("enabled").and_then(|x| x.as_bool()).unwrap_or(false))
-                );
-                println!(
-                    "  away: {}  sleeping: {}",
-                    on_off(v.get("away").and_then(|x| x.as_bool()).unwrap_or(false)),
-                    if v.get("sleeping").and_then(|x| x.as_bool()).unwrap_or(false) {
-                        "yes"
-                    } else {
-                        "no"
-                    }
-                );
-            } else {
-                println!("night: {}", on_off(night));
+            for line in night_status_lines(&v, is_status, requested_on) {
+                println!("{}", line);
             }
             0
         }
@@ -1710,6 +1808,48 @@ fn night_cli(env: &CtlEnv, rest: &[String]) -> i32 {
     }
 }
 
+/// Output lines for `buffdeck-msg night status|on|off`.
+fn night_status_lines(v: &Value, is_status: bool, requested_on: bool) -> Vec<String> {
+    let on_off = |b: bool| if b { "on" } else { "off" };
+    let night = v
+        .get("night")
+        .and_then(|x| x.as_bool())
+        .unwrap_or(requested_on);
+    let mut lines = vec![format!("night: {}", on_off(night))];
+    if is_status {
+        lines.push(format!(
+            "  brain: {}",
+            on_off(v.get("enabled").and_then(|x| x.as_bool()).unwrap_or(false))
+        ));
+        lines.push(format!(
+            "  away: {}  sleeping: {}",
+            on_off(v.get("away").and_then(|x| x.as_bool()).unwrap_or(false)),
+            if v.get("sleeping").and_then(|x| x.as_bool()).unwrap_or(false) {
+                "yes"
+            } else {
+                "no"
+            }
+        ));
+        let sched_start = v
+            .get("night_schedule_start")
+            .and_then(|x| x.as_str())
+            .unwrap_or("");
+        let sched_end = v
+            .get("night_schedule_end")
+            .and_then(|x| x.as_str())
+            .unwrap_or("");
+        lines.push(format!(
+            "  schedule: {}",
+            if sched_start.is_empty() || sched_end.is_empty() {
+                "off".to_string()
+            } else {
+                format!("{} → {}", sched_start, sched_end)
+            }
+        ));
+    }
+    lines
+}
+
 /// `buffdeck-msg bus ...`: shared agent bus (topics + blocking wait). No chat
 /// start, no prompt, no LLM call.
 fn bus_cli(env: &CtlEnv, rest: &[String], from_slot: Option<usize>) -> i32 {
@@ -1835,8 +1975,8 @@ fn bus_cli(env: &CtlEnv, rest: &[String], from_slot: Option<usize>) -> i32 {
                 .and_then(|s| s.parse().ok())
                 .unwrap_or(crate::bus::DEFAULT_WAIT_SECS)
                 .clamp(1, crate::bus::MAX_WAIT_SECS);
-            let body = json!({"topic": topic, "since": since, "timeout_ms": secs * 1000})
-                .to_string();
+            let body =
+                json!({"topic": topic, "since": since, "timeout_ms": secs * 1000}).to_string();
             match ctl_request(
                 env,
                 "POST",
@@ -1869,16 +2009,331 @@ fn bus_cli(env: &CtlEnv, rest: &[String], from_slot: Option<usize>) -> i32 {
                 }
             }
         }
+        "pull" | "sync" => {
+            let peer = rest
+                .get(1)
+                .map(|s| s.trim().to_string())
+                .filter(|s| !s.is_empty());
+            let body = json!({"peer": peer}).to_string();
+            match ctl_request(env, "POST", "/ctl/bus-pull", Some(&body), 10000) {
+                Ok(resp) => {
+                    let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                        eprintln!("buffdeck-msg: bad response from BuffDeck");
+                        return 1;
+                    };
+                    if v.get("ok").and_then(|b| b.as_bool()) != Some(true) {
+                        eprintln!(
+                            "buffdeck-msg: {}",
+                            v.get("error")
+                                .and_then(|e| e.as_str())
+                                .unwrap_or("bus pull failed")
+                        );
+                        return 1;
+                    }
+                    let mut errs = 0usize;
+                    if let Some(errors) = v.get("errors").and_then(|x| x.as_array()) {
+                        for e in errors {
+                            if let Some(s) = e.as_str() {
+                                eprintln!("buffdeck-msg: {}", s);
+                                errs += 1;
+                            }
+                        }
+                    }
+                    if let Some(results) = v.get("results").and_then(|x| x.as_array()) {
+                        if results.is_empty() {
+                            if errs == 0 {
+                                println!("No paired PCs to pull from.");
+                                return 0;
+                            }
+                            return 1;
+                        }
+                        for r in results {
+                            println!(
+                                "pulled {} events from {} (head {})",
+                                r.get("merged").and_then(|x| x.as_u64()).unwrap_or(0),
+                                r.get("peer").and_then(|x| x.as_str()).unwrap_or("?"),
+                                r.get("head").and_then(|x| x.as_u64()).unwrap_or(0)
+                            );
+                        }
+                        return 0;
+                    }
+                    println!(
+                        "pulled {} events from {} (head {})",
+                        v.get("merged").and_then(|x| x.as_u64()).unwrap_or(0),
+                        v.get("peer").and_then(|x| x.as_str()).unwrap_or("?"),
+                        v.get("head").and_then(|x| x.as_u64()).unwrap_or(0)
+                    );
+                    0
+                }
+                Err(e) => {
+                    eprintln!("buffdeck-msg: {}", e);
+                    1
+                }
+            }
+        }
         other => {
             eprintln!("buffdeck-msg: unknown bus command '{}'", other);
             eprintln!(
-                "usage: buffdeck-msg bus post <topic> <text> | read [--topic T] [--since N] [--limit N] | wait [--topic T] [--since N] [--timeout N] | status"
+                "usage: buffdeck-msg bus post <topic> <text> | read [--topic T] [--since N] [--limit N] | wait [--topic T] [--since N] [--timeout N] | status | pull [<peer>]"
             );
             1
         }
     }
 }
 
+/// `buffdeck-msg coord claim|renew|status|release [--ttl N]`:
+/// the cross-PC coordinator lease (one PC/brain in control at a time).
+fn coord_cli(env: &CtlEnv, rest: &[String]) -> i32 {
+    let sub = rest
+        .first()
+        .map(|s| s.trim().to_ascii_lowercase())
+        .unwrap_or_default();
+    let action = if sub.is_empty() {
+        "status".to_string()
+    } else {
+        sub
+    };
+    let is_claim = matches!(action.as_str(), "claim" | "renew");
+    if !matches!(action.as_str(), "claim" | "renew" | "status" | "release") {
+        eprintln!(
+            "buffdeck-msg: unknown coord command '{}' (use claim|renew|status|release)",
+            action
+        );
+        return 1;
+    }
+    let mut body = json!({"action": action});
+    if is_claim
+        && let Some(ttl) = rest
+            .iter()
+            .position(|w| w == "--ttl")
+            .and_then(|i| rest.get(i + 1))
+            .and_then(|s| s.parse::<u64>().ok())
+    {
+        body["ttl_ms"] = json!(ttl.saturating_mul(1000));
+    }
+    match ctl_request(env, "POST", "/ctl/coord", Some(&body.to_string()), 4000) {
+        Ok(resp) => {
+            let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                eprintln!("buffdeck-msg: bad response from BuffDeck");
+                return 1;
+            };
+            if v.get("ok").and_then(|b| b.as_bool()) != Some(true) {
+                eprintln!(
+                    "buffdeck-msg: {}",
+                    v.get("error")
+                        .and_then(|e| e.as_str())
+                        .unwrap_or("coordinator error")
+                );
+                return 1;
+            }
+            let now = now_ms();
+            match action.as_str() {
+                "claim" | "renew" => {
+                    let lease = &v["lease"];
+                    let owner = lease.get("owner").and_then(|x| x.as_str()).unwrap_or("?");
+                    let until = lease.get("until_ms").and_then(|x| x.as_i64()).unwrap_or(0);
+                    let secs = ((until - now).max(0) + 999) / 1000;
+                    println!("coordinator: {} until {}s", owner, secs);
+                    0
+                }
+                "status" => {
+                    if v.get("active").and_then(|x| x.as_bool()) == Some(true) {
+                        let lease = &v["lease"];
+                        let owner = lease.get("owner").and_then(|x| x.as_str()).unwrap_or("?");
+                        let until = lease.get("until_ms").and_then(|x| x.as_i64()).unwrap_or(0);
+                        let secs = ((until - now).max(0) + 999) / 1000;
+                        println!("coordinator: {} (active, {}s left)", owner, secs);
+                    } else {
+                        println!("coordinator: free");
+                    }
+                    0
+                }
+                _ => {
+                    if v.get("released").and_then(|x| x.as_bool()) == Some(true) {
+                        println!("coordinator released");
+                    } else {
+                        println!("coordinator was not held by you");
+                    }
+                    0
+                }
+            }
+        }
+        Err(e) => {
+            eprintln!("buffdeck-msg: {}", e);
+            1
+        }
+    }
+}
+
+/// `buffdeck-msg claim ...`: shared file claims with expiry so two agents do
+/// not edit the same file. `claim` / `claims` (list) / `unclaim` aliases.
+fn claims_cli(env: &CtlEnv, rest: &[String], cmd: &str) -> i32 {
+    let flag_val = |name: &str| -> Option<String> {
+        rest.iter()
+            .position(|w| w == name)
+            .and_then(|i| rest.get(i + 1))
+            .map(|s| s.trim().to_string())
+    };
+    let is_list = cmd == "claims"
+        || (cmd == "claim"
+            && rest
+                .first()
+                .map(|s| {
+                    matches!(
+                        s.trim().to_ascii_lowercase().as_str(),
+                        "list" | "ls" | "status"
+                    )
+                })
+                .unwrap_or(false));
+    if is_list {
+        return match ctl_request(env, "POST", "/ctl/claims", Some("{}"), 4000) {
+            Ok(resp) => {
+                let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                    eprintln!("buffdeck-msg: bad response from BuffDeck");
+                    return 1;
+                };
+                let list = v
+                    .get("claims")
+                    .and_then(|x| x.as_array())
+                    .cloned()
+                    .unwrap_or_default();
+                if list.is_empty() {
+                    println!("No active claims.");
+                    return 0;
+                }
+                let now = now_ms();
+                for c in &list {
+                    let path = c.get("path").and_then(|x| x.as_str()).unwrap_or("?");
+                    let owner = c.get("owner").and_then(|x| x.as_str()).unwrap_or("?");
+                    let note = c.get("note").and_then(|x| x.as_str()).unwrap_or("");
+                    let until = c.get("until_ms").and_then(|x| x.as_i64()).unwrap_or(0);
+                    let secs = ((until - now).max(0) + 999) / 1000;
+                    if note.is_empty() {
+                        println!("[{}s] {}  {}", secs, path, owner);
+                    } else {
+                        println!("[{}s] {}  {}  {}", secs, path, owner, note);
+                    }
+                }
+                0
+            }
+            Err(e) => {
+                eprintln!("buffdeck-msg: {}", e);
+                1
+            }
+        };
+    }
+    let is_release = cmd == "unclaim"
+        || (cmd == "claim"
+            && rest
+                .first()
+                .map(|s| {
+                    matches!(
+                        s.trim().to_ascii_lowercase().as_str(),
+                        "release" | "rm" | "unclaim" | "drop"
+                    )
+                })
+                .unwrap_or(false));
+    if is_release {
+        let path = if cmd == "unclaim" {
+            rest.first().map(|s| s.trim().to_string())
+        } else {
+            rest.get(1).map(|s| s.trim().to_string())
+        };
+        let Some(path) = path.filter(|s| !s.is_empty()) else {
+            eprintln!("buffdeck-msg: usage: buffdeck-msg claim release <path> [--owner NAME]");
+            return 1;
+        };
+        let mut body = json!({"path": path});
+        if let Some(o) = flag_val("--owner") {
+            body["owner"] = json!(o);
+        }
+        return match ctl_request(
+            env,
+            "POST",
+            "/ctl/claim-release",
+            Some(&body.to_string()),
+            4000,
+        ) {
+            Ok(resp) => {
+                let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                    eprintln!("buffdeck-msg: bad response from BuffDeck");
+                    return 1;
+                };
+                if v.get("released").and_then(|x| x.as_bool()) == Some(true) {
+                    println!("released {}", path);
+                } else {
+                    println!("claim on {} was not held by you", path);
+                }
+                0
+            }
+            Err(e) => {
+                eprintln!("buffdeck-msg: {}", e);
+                1
+            }
+        };
+    }
+    // New claim.
+    let Some(path) = rest
+        .first()
+        .map(|s| s.trim().to_string())
+        .filter(|s| !s.is_empty())
+    else {
+        eprintln!(
+            "buffdeck-msg: usage: buffdeck-msg claim <path> [--note text] [--ttl N] [--owner NAME]"
+        );
+        return 1;
+    };
+    // `--note` takes every following word until the next `--flag`.
+    let mut note = String::new();
+    if let Some(i) = rest.iter().position(|w| w == "--note") {
+        for w in &rest[i + 1..] {
+            if w.starts_with("--") {
+                break;
+            }
+            if !note.is_empty() {
+                note.push(' ');
+            }
+            note.push_str(w);
+        }
+    }
+    let mut body = json!({"path": path, "note": note});
+    if let Some(ttl) = flag_val("--ttl").and_then(|s| s.parse::<u64>().ok()) {
+        body["ttl_ms"] = json!(ttl.saturating_mul(1000));
+    }
+    if let Some(o) = flag_val("--owner") {
+        body["owner"] = json!(o);
+    }
+    match ctl_request(env, "POST", "/ctl/claim", Some(&body.to_string()), 4000) {
+        Ok(resp) => {
+            let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                eprintln!("buffdeck-msg: bad response from BuffDeck");
+                return 1;
+            };
+            if v.get("ok").and_then(|b| b.as_bool()) != Some(true) {
+                eprintln!(
+                    "buffdeck-msg: {}",
+                    v.get("error")
+                        .and_then(|e| e.as_str())
+                        .unwrap_or("claim error")
+                );
+                return 1;
+            }
+            let now = now_ms();
+            let claim = &v["claim"];
+            let path = claim.get("path").and_then(|x| x.as_str()).unwrap_or("?");
+            let owner = claim.get("owner").and_then(|x| x.as_str()).unwrap_or("?");
+            let until = claim.get("until_ms").and_then(|x| x.as_i64()).unwrap_or(0);
+            let secs = ((until - now).max(0) + 999) / 1000;
+            println!("claimed {} by {} until {}s", path, owner, secs);
+            0
+        }
+        Err(e) => {
+            eprintln!("buffdeck-msg: {}", e);
+            1
+        }
+    }
+}
+
 fn print_bus_event(e: &Value) {
     let seq = e.get("seq").and_then(|x| x.as_u64()).unwrap_or(0);
     let topic = e.get("topic").and_then(|x| x.as_str()).unwrap_or("?");
@@ -1887,6 +2342,392 @@ fn print_bus_event(e: &Value) {
     println!("[{}] #{} {}: {}", seq, topic, from, text);
 }
 
+/// Remove `name` and its value from `words`; returns the first value found.
+fn take_flag(words: &[String], name: &str) -> (Option<String>, Vec<String>) {
+    let mut val: Option<String> = None;
+    let mut out: Vec<String> = Vec::new();
+    let mut i = 0;
+    while i < words.len() {
+        if words[i] == name {
+            if val.is_none() {
+                val = words.get(i + 1).map(|s| s.trim().to_string());
+            }
+            i += 2;
+        } else {
+            out.push(words[i].clone());
+            i += 1;
+        }
+    }
+    (val, out)
+}
+
+fn print_memory_note(n: &Value) {
+    let id = n.get("id").and_then(|x| x.as_str()).unwrap_or("?");
+    let kind = n.get("kind").and_then(|x| x.as_str()).unwrap_or("note");
+    let project = n.get("project").and_then(|x| x.as_str()).unwrap_or("");
+    let from = n.get("from").and_then(|x| x.as_str()).unwrap_or("?");
+    let at = n.get("at").and_then(|x| x.as_i64()).unwrap_or(0);
+    let text = n.get("text").and_then(|x| x.as_str()).unwrap_or("");
+    let proj = if project.is_empty() { "-" } else { project };
+    println!("[{}] {} {}: {} @{}: {}", id, kind, proj, from, at, text);
+}
+
+/// `buffdeck-msg memory ...`: shared memory notes (zero cost, file-only).
+fn memory_cli(env: &CtlEnv, rest: &[String], from_slot: Option<usize>) -> i32 {
+    let sub = rest
+        .first()
+        .map(|s| s.trim().to_ascii_lowercase())
+        .unwrap_or_default();
+    match sub.as_str() {
+        "add" | "save" => {
+            let (project, words) = take_flag(&rest[1..], "--project");
+            let kind = words
+                .first()
+                .map(|s| s.trim().to_string())
+                .unwrap_or_default();
+            let text = words[1.min(words.len())..].join(" ");
+            if kind.is_empty() || text.trim().is_empty() {
+                eprintln!(
+                    "buffdeck-msg: usage: buffdeck-msg memory add <kind> <text> [--project P]"
+                );
+                return 1;
+            }
+            let body = json!({
+                "kind": kind,
+                "project": project.unwrap_or_default(),
+                "text": text,
+                "from_slot": from_slot
+            })
+            .to_string();
+            match ctl_request(env, "POST", "/ctl/memory-add", Some(&body), 4000) {
+                Ok(resp) => {
+                    let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                        eprintln!("buffdeck-msg: bad response from BuffDeck");
+                        return 1;
+                    };
+                    if v.get("ok").and_then(|b| b.as_bool()) != Some(true) {
+                        eprintln!(
+                            "buffdeck-msg: {}",
+                            v.get("error")
+                                .and_then(|x| x.as_str())
+                                .unwrap_or("memory add failed")
+                        );
+                        return 1;
+                    }
+                    let id = v["note"].get("id").and_then(|x| x.as_str()).unwrap_or("?");
+                    let saved_kind = v["note"]
+                        .get("kind")
+                        .and_then(|x| x.as_str())
+                        .unwrap_or("note");
+                    println!("memory saved {} ({})", id, saved_kind);
+                    0
+                }
+                Err(e) => {
+                    eprintln!("buffdeck-msg: {}", e);
+                    1
+                }
+            }
+        }
+        "" | "read" | "list" => {
+            let (project, words) = take_flag(&rest[1..], "--project");
+            let (kind, words) = take_flag(&words, "--kind");
+            let (limit, _) = take_flag(&words, "--limit");
+            let limit: u64 = limit.and_then(|s| s.parse().ok()).unwrap_or(0);
+            let body = json!({"project": project, "kind": kind, "limit": limit}).to_string();
+            match ctl_request(env, "POST", "/ctl/memory-read", Some(&body), 4000) {
+                Ok(resp) => {
+                    let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                        eprintln!("buffdeck-msg: bad response from BuffDeck");
+                        return 1;
+                    };
+                    let notes = v
+                        .get("notes")
+                        .and_then(|x| x.as_array())
+                        .cloned()
+                        .unwrap_or_default();
+                    if notes.is_empty() {
+                        println!("No memory notes.");
+                    }
+                    for n in &notes {
+                        print_memory_note(n);
+                    }
+                    0
+                }
+                Err(e) => {
+                    eprintln!("buffdeck-msg: {}", e);
+                    1
+                }
+            }
+        }
+        "search" | "find" => {
+            let (project, words) = take_flag(&rest[1..], "--project");
+            let (limit, words) = take_flag(&words, "--limit");
+            let limit: u64 = limit.and_then(|s| s.parse().ok()).unwrap_or(0);
+            let query = words.join(" ");
+            let body = json!({"query": query, "project": project, "limit": limit}).to_string();
+            match ctl_request(env, "POST", "/ctl/memory-search", Some(&body), 4000) {
+                Ok(resp) => {
+                    let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                        eprintln!("buffdeck-msg: bad response from BuffDeck");
+                        return 1;
+                    };
+                    let notes = v
+                        .get("notes")
+                        .and_then(|x| x.as_array())
+                        .cloned()
+                        .unwrap_or_default();
+                    if notes.is_empty() {
+                        println!("No matching memory notes.");
+                    }
+                    for n in &notes {
+                        print_memory_note(n);
+                    }
+                    0
+                }
+                Err(e) => {
+                    eprintln!("buffdeck-msg: {}", e);
+                    1
+                }
+            }
+        }
+        other => {
+            eprintln!("buffdeck-msg: unknown memory command '{}'", other);
+            eprintln!(
+                "usage: buffdeck-msg memory add <kind> <text> [--project P] | read [--project P] [--kind K] [--limit N] | search <words> [--project P]"
+            );
+            1
+        }
+    }
+}
+
+fn print_task_row(t: &Value) {
+    let id = t.get("id").and_then(|x| x.as_str()).unwrap_or("?");
+    let status = t.get("status").and_then(|x| x.as_str()).unwrap_or("?");
+    let account = t.get("account").and_then(|x| x.as_str()).unwrap_or("");
+    let project = t.get("project").and_then(|x| x.as_str()).unwrap_or("");
+    let title = t.get("title").and_then(|x| x.as_str()).unwrap_or("");
+    let priority = t
+        .get("priority")
+        .and_then(|x| x.as_str())
+        .unwrap_or("normal");
+    let acct = if account.is_empty() { "-" } else { account };
+    let proj = if project.is_empty() { "-" } else { project };
+    let pri = if priority == "normal" {
+        String::new()
+    } else {
+        format!(" [{}]", priority)
+    };
+    println!("[{}] {}{} {} {}: {}", id, status, pri, acct, proj, title);
+}
+
+/// `buffdeck-msg task ...`: autopilot task list. Zero cost: file-only.
+fn task_cli(env: &CtlEnv, rest: &[String], from_slot: Option<usize>) -> i32 {
+    let sub = rest
+        .first()
+        .map(|s| s.trim().to_ascii_lowercase())
+        .unwrap_or_default();
+    let call = |path: &str, body: &Value| -> Result<Value, i32> {
+        match ctl_request(env, "POST", path, Some(&body.to_string()), 4000) {
+            Ok(resp) => match serde_json::from_str::<Value>(&resp) {
+                Ok(v) => Ok(v),
+                Err(_) => {
+                    eprintln!("buffdeck-msg: bad response from BuffDeck");
+                    Err(1)
+                }
+            },
+            Err(e) => {
+                eprintln!("buffdeck-msg: {}", e);
+                Err(1)
+            }
+        }
+    };
+    let fail = |v: &Value, fallback: &str| -> i32 {
+        eprintln!(
+            "buffdeck-msg: {}",
+            v.get("error").and_then(|x| x.as_str()).unwrap_or(fallback)
+        );
+        1
+    };
+    match sub.as_str() {
+        "add" => {
+            let (detail, words) = take_flag(&rest[1..], "--detail");
+            let (project, words) = take_flag(&words, "--project");
+            let (priority, words) = take_flag(&words, "--priority");
+            let title = words.join(" ");
+            if title.trim().is_empty() {
+                eprintln!(
+                    "buffdeck-msg: usage: buffdeck-msg task add <title> [--detail <text>] [--project P] [--priority high|normal|low]"
+                );
+                return 1;
+            }
+            let body = json!({
+                "title": title,
+                "detail": detail.unwrap_or_default(),
+                "project": project.unwrap_or_default(),
+                "priority": priority.unwrap_or_else(|| "normal".into()),
+                "from_slot": from_slot
+            });
+            match call("/ctl/task-add", &body) {
+                Ok(v) if v.get("ok").and_then(|b| b.as_bool()) == Some(true) => {
+                    let id = v["task"].get("id").and_then(|x| x.as_str()).unwrap_or("?");
+                    let title = v["task"]
+                        .get("title")
+                        .and_then(|x| x.as_str())
+                        .unwrap_or("");
+                    println!("task added {}: {}", id, title);
+                    0
+                }
+                Ok(v) => fail(&v, "task add failed"),
+                Err(c) => c,
+            }
+        }
+        "" | "list" | "ls" => {
+            let (status, words) = take_flag(&rest[1..], "--status");
+            let (project, _) = take_flag(&words, "--project");
+            let body = json!({"status": status, "project": project});
+            match call("/ctl/task-list", &body) {
+                Ok(v) => {
+                    let tasks = v
+                        .get("tasks")
+                        .and_then(|x| x.as_array())
+                        .cloned()
+                        .unwrap_or_default();
+                    if tasks.is_empty() {
+                        println!("No tasks.");
+                    }
+                    for t in &tasks {
+                        print_task_row(t);
+                    }
+                    0
+                }
+                Err(c) => c,
+            }
+        }
+        "next" => {
+            let raw = rest.iter().any(|w| w == "--json");
+            match call("/ctl/task-next", &json!({})) {
+                Ok(v) if raw => {
+                    println!("{}", v);
+                    0
+                }
+                Ok(v) if v.get("ok").and_then(|b| b.as_bool()) == Some(true) => {
+                    let task = &v["task"];
+                    if task.is_null() {
+                        println!("No pending tasks.");
+                        return 0;
+                    }
+                    let id = task.get("id").and_then(|x| x.as_str()).unwrap_or("?");
+                    let acct = v.get("account").and_then(|x| x.as_str()).unwrap_or("?");
+                    let title = task.get("title").and_then(|x| x.as_str()).unwrap_or("");
+                    println!("claimed {} for {}: {}", id, acct, title);
+                    0
+                }
+                Ok(v) => fail(&v, "task next failed"),
+                Err(c) => c,
+            }
+        }
+        "dispatch" => {
+            let (to, _) = take_flag(&rest[1..], "--to");
+            let body = json!({"to": to});
+            match call("/ctl/task-dispatch", &body) {
+                Ok(v) if v.get("ok").and_then(|b| b.as_bool()) == Some(true) => {
+                    let task = &v["task"];
+                    if task.is_null() {
+                        println!("No pending tasks.");
+                        return 0;
+                    }
+                    let id = task.get("id").and_then(|x| x.as_str()).unwrap_or("?");
+                    let acct = v.get("account").and_then(|x| x.as_str()).unwrap_or("?");
+                    let title = task.get("title").and_then(|x| x.as_str()).unwrap_or("");
+                    println!("dispatched {} to {}: {}", id, acct, title);
+                    0
+                }
+                Ok(v) => fail(&v, "task dispatch failed"),
+                Err(c) => c,
+            }
+        }
+        "claim" => {
+            let Some(id) = rest.get(1).map(|s| s.trim()).filter(|s| !s.is_empty()) else {
+                eprintln!("buffdeck-msg: usage: buffdeck-msg task claim <id> <aN>");
+                return 1;
+            };
+            let account = rest.get(2).map(|s| s.trim()).unwrap_or("");
+            let body = json!({"id": id, "account": account});
+            match call("/ctl/task-claim", &body) {
+                Ok(v) if v.get("ok").and_then(|b| b.as_bool()) == Some(true) => {
+                    let acct = v["task"]
+                        .get("account")
+                        .and_then(|x| x.as_str())
+                        .unwrap_or("");
+                    println!("claimed {} for {}", id, acct);
+                    0
+                }
+                Ok(v) => fail(&v, "task claim failed"),
+                Err(c) => c,
+            }
+        }
+        "done" | "fail" => {
+            let Some(id) = rest.get(1).map(|s| s.trim()).filter(|s| !s.is_empty()) else {
+                eprintln!(
+                    "buffdeck-msg: usage: buffdeck-msg task {} <id> [result]",
+                    sub
+                );
+                return 1;
+            };
+            let result = rest[2.min(rest.len())..].join(" ");
+            let path = if sub == "done" {
+                "/ctl/task-done"
+            } else {
+                "/ctl/task-fail"
+            };
+            let body = json!({"id": id, "result": result});
+            match call(path, &body) {
+                Ok(v) if v.get("ok").and_then(|b| b.as_bool()) == Some(true) => {
+                    println!("task {} {}", id, sub);
+                    0
+                }
+                Ok(v) => fail(&v, "task update failed"),
+                Err(c) => c,
+            }
+        }
+        "reopen" => {
+            let Some(id) = rest.get(1).map(|s| s.trim()).filter(|s| !s.is_empty()) else {
+                eprintln!("buffdeck-msg: usage: buffdeck-msg task reopen <id>");
+                return 1;
+            };
+            match call("/ctl/task-reopen", &json!({"id": id})) {
+                Ok(v) if v.get("ok").and_then(|b| b.as_bool()) == Some(true) => {
+                    println!("task reopened {}", id);
+                    0
+                }
+                Ok(v) => fail(&v, "task reopen failed"),
+                Err(c) => c,
+            }
+        }
+        "rm" | "remove" | "delete" => {
+            let Some(id) = rest.get(1).map(|s| s.trim()).filter(|s| !s.is_empty()) else {
+                eprintln!("buffdeck-msg: usage: buffdeck-msg task rm <id>");
+                return 1;
+            };
+            match call("/ctl/task-rm", &json!({"id": id})) {
+                Ok(v) if v.get("ok").and_then(|b| b.as_bool()) == Some(true) => {
+                    println!("task removed {}", id);
+                    0
+                }
+                Ok(v) => fail(&v, "task rm failed"),
+                Err(c) => c,
+            }
+        }
+        other => {
+            eprintln!("buffdeck-msg: unknown task command '{}'", other);
+            eprintln!(
+                "usage: buffdeck-msg task add <title> [--detail <text>] [--project P] [--priority high|normal|low] | list [--status S] [--project P] | next | dispatch [--to aN] | claim <id> <aN> | done <id> [result] | fail <id> [result] | reopen <id> | rm <id>"
+            );
+            1
+        }
+    }
+}
+
 /// `buffdeck-msg mail ...`: passive cross-account mail. It never starts a chat
 /// or types a prompt; the target reads it during its own turn.
 fn mail_cli(env: &CtlEnv, rest: &[String], from_slot: Option<usize>) -> i32 {
@@ -2073,6 +2914,23 @@ mod queue_arg_tests {
         assert!(queue_request("assist", &args(&["   "])).is_err());
     }
 
+    #[test]
+    fn night_status_prints_on_and_off() {
+        let on = night_status_lines(
+            &json!({"night": true, "enabled": true, "away": true, "sleeping": false}),
+            true,
+            false,
+        );
+        assert_eq!(on[0], "night: on");
+        assert!(on.iter().any(|l| l == "  brain: on"));
+        assert_eq!(on[2], "  away: on  sleeping: no");
+        let off = night_status_lines(&json!({"night": false, "enabled": false}), false, false);
+        assert_eq!(off, vec!["night: off".to_string()]);
+        // Missing field: the requested state on on/off, off for status.
+        assert_eq!(night_status_lines(&json!({}), false, true)[0], "night: on");
+        assert_eq!(night_status_lines(&json!({}), true, false)[0], "night: off");
+    }
+
     #[test]
     fn queue_bad_tab_is_refused() {
         assert!(parse_queue_args(&args(&["add", "--tab", "0", "x"])).is_err());
diff --git a/src/night.rs b/src/night.rs
index f749acf..f140b14 100644
--- a/src/night.rs
+++ b/src/night.rs
@@ -18,6 +18,83 @@ pub const NIGHT_MAX_MS: i64 = 10 * 60 * 60 * 1000;
 /// When the brain runs `buffdeck-msg brain idle` during night mode, BuffDeck
 /// wakes it again after this gap to look for new work.
 pub const NIGHT_RECHECK_MS: i64 = 10 * 60 * 1000;
+/// How many times night mode restarts a brain chat that ends on its own
+/// before it gives up and turns away mode off.
+pub const NIGHT_MAX_RESTARTS: u32 = 3;
+
+/// Parse a local `HH:MM` time (24-hour clock) into minutes since midnight.
+pub fn parse_hhmm(raw: &str) -> Option<u32> {
+    let raw = raw.trim();
+    let (h, m) = raw.split_once(':')?;
+    if h.is_empty() || h.len() > 2 || m.len() != 2 {
+        return None;
+    }
+    let h: u32 = h.parse().ok()?;
+    let m: u32 = m.parse().ok()?;
+    if h >= 24 || m >= 60 {
+        return None;
+    }
+    Some(h * 60 + m)
+}
+
+/// Format minutes since midnight as `HH:MM`.
+pub fn fmt_hhmm(min: u32) -> String {
+    format!("{:02}:{:02}", (min / 60) % 24, min % 60)
+}
+
+/// Local minutes since midnight for a timestamp.
+pub fn local_minutes(now_ms: i64) -> u32 {
+    match crate::util::local_dt(now_ms) {
+        Some(dt) => {
+            use chrono::Timelike;
+            dt.hour() * 60 + dt.minute()
+        }
+        None => ((now_ms.max(0) / 60_000) % 1440) as u32,
+    }
+}
+
+/// A valid night schedule: local start and end minutes. Both must be set and
+/// must differ.
+pub fn parse_schedule(start: &str, end: &str) -> Option<(u32, u32)> {
+    let s = parse_hhmm(start)?;
+    let e = parse_hhmm(end)?;
+    if s == e {
+        return None;
+    }
+    Some((s, e))
+}
+
+/// What the night schedule wants on this tick.
+#[derive(Clone, Copy, Debug, PartialEq, Eq)]
+pub enum ScheduledNight {
+    None,
+    Start,
+    Stop,
+}
+
+/// Decide from the local clock and the schedule. A window that crosses
+/// midnight (start > end) is active from `start` through midnight to `end`.
+pub fn scheduled_night_action(
+    now_min: u32,
+    night_on: bool,
+    schedule: Option<(u32, u32)>,
+) -> ScheduledNight {
+    let Some((start, end)) = schedule else {
+        return ScheduledNight::None;
+    };
+    let in_window = if start < end {
+        now_min >= start && now_min < end
+    } else {
+        now_min >= start || now_min < end
+    };
+    if in_window && !night_on {
+        ScheduledNight::Start
+    } else if !in_window && night_on {
+        ScheduledNight::Stop
+    } else {
+        ScheduledNight::None
+    }
+}
 
 /// What `night_tick` should do on this tick. Pure decision, no side effects.
 #[derive(Clone, Copy, Debug, PartialEq, Eq)]
@@ -58,12 +135,154 @@ pub fn next_night_action(
     NightAction::KeepGoing
 }
 
+/// Night task list, embedded at build time so an installed binary does not
+/// depend on the build machine's source folder.
+pub const NIGHT_TASKS_TEXT: &str = include_str!("../docs/NIGHT-TASKS.md");
+
+/// Write the embedded night task list into the brain office folder and return
+/// its path. Rewrites the file only when the content changed.
+pub fn write_night_tasks() -> std::path::PathBuf {
+    let dir = crate::brain::ensure_office();
+    let path = dir.join("NIGHT-TASKS.md");
+    let same = std::fs::read_to_string(&path)
+        .map(|cur| cur == NIGHT_TASKS_TEXT)
+        .unwrap_or(false);
+    if !same {
+        let _ = std::fs::write(&path, NIGHT_TASKS_TEXT);
+    }
+    path
+}
+
+/// Where the night brain writes its morning report. The file is plain text in
+/// the brain folder; the user can read it (or ask the brain) after waking up.
+pub fn morning_report_path() -> std::path::PathBuf {
+    crate::brain::office_dir().join("MORNING.md")
+}
+
+/// Write a simple MORNING.md from the task list and recent memory when the
+/// brain did not write a fresh one for this night (missing, empty, or older
+/// than `started_ms`). Returns true when a report was written.
+pub fn write_morning_fallback(started_ms: i64, ended_ms: i64) -> bool {
+    let path = morning_report_path();
+    let fresh = std::fs::metadata(&path)
+        .and_then(|m| m.modified())
+        .ok()
+        .and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok())
+        .map(|d| d.as_millis() as i64 >= started_ms)
+        .unwrap_or(false);
+    if fresh
+        && std::fs::read_to_string(&path)
+            .map(|t| !t.trim().is_empty())
+            .unwrap_or(false)
+    {
+        return false;
+    }
+    let tasks = crate::autopilot::list(None, None);
+    let mut s = String::new();
+    s.push_str("# Morning report\n\n");
+    s.push_str(&format!(
+        "_BuffDeck wrote this summary at {} because the brain did not write MORNING.md._\n\n",
+        crate::util::fmt_datetime(ended_ms)
+    ));
+    let section = |title: &str, status: &str, s: &mut String| {
+        let rows: Vec<_> = tasks.iter().filter(|t| t.status == status).collect();
+        s.push_str(&format!("## {} ({})\n", title, rows.len()));
+        if rows.is_empty() {
+            s.push_str("- none\n");
+        }
+        for t in rows {
+            let acct = if t.account.is_empty() {
+                "-"
+            } else {
+                t.account.as_str()
+            };
+            s.push_str(&format!("- [{}] {} ({})", t.id, t.title, acct));
+            if !t.result.trim().is_empty() {
+                s.push_str(&format!(": {}", t.result.trim()));
+            }
+            s.push('\n');
+        }
+        s.push('\n');
+    };
+    section("Done", "done", &mut s);
+    section("In progress", "claimed", &mut s);
+    section("Pending", "pending", &mut s);
+    section("Failed", "failed", &mut s);
+    let notes = crate::memory::notes(None, None, 5);
+    s.push_str(&format!("## Recent memory ({})\n", notes.len()));
+    if notes.is_empty() {
+        s.push_str("- none\n");
+    }
+    for n in &notes {
+        s.push_str(&format!("- {}: {}\n", n.kind, n.text));
+    }
+    if let Some(dir) = path.parent() {
+        let _ = std::fs::create_dir_all(dir);
+    }
+    std::fs::write(&path, s).is_ok()
+}
+
+/// A short preview of MORNING.md when it was written in the last 24 hours.
+/// Returns None when there is no fresh report.
+pub fn morning_report_preview() -> Option<String> {
+    let path = morning_report_path();
+    let meta = std::fs::metadata(&path).ok()?;
+    let age = meta
+        .modified()
+        .ok()
+        .and_then(|t| t.elapsed().ok())
+        .unwrap_or_default();
+    if age.as_secs() > 24 * 60 * 60 {
+        return None;
+    }
+    let text = std::fs::read_to_string(&path).ok()?;
+    let mut parts: Vec<String> = Vec::new();
+    for line in text.lines() {
+        let line = line.trim();
+        if line.is_empty() || line.starts_with('#') {
+            continue;
+        }
+        parts.push(line.to_string());
+        if parts.len() >= 2 {
+            break;
+        }
+    }
+    let joined = if parts.is_empty() {
+        "Open the report for details.".to_string()
+    } else {
+        parts.join(" · ")
+    };
+    Some(crate::control::truncate_chars(&joined, 180))
+}
+
+/// Open MORNING.md in the system viewer (best effort).
+pub fn open_morning_report() -> bool {
+    let path = morning_report_path();
+    if !path.is_file() {
+        return false;
+    }
+    #[cfg(windows)]
+    let ok = std::process::Command::new("cmd")
+        .args(["/C", "start", "", &path.to_string_lossy()])
+        .spawn()
+        .is_ok();
+    #[cfg(not(windows))]
+    let ok = std::process::Command::new("xdg-open")
+        .arg(&path)
+        .spawn()
+        .is_ok();
+    ok
+}
+
 /// First instruction sent to the brain when night mode starts. One line: the
 /// brain chat submits it as one turn.
 pub fn night_instruction() -> String {
+    let path = write_night_tasks();
+    let report = morning_report_path();
     format!(
-        "[BuffDeck night mode] I am going to sleep. Take over the command center until morning. Work through the task list in {}/docs/NIGHT-TASKS.md one small task at a time: read it first, do the next unchecked task, run its check, and keep a short note. Check state with buffdeck-msg list, buffdeck-msg mail read and buffdeck-msg queue list. Safety: no secrets; do not change account, fleet, pairing or remote-control settings; do not approve remote control; do not push git. If nothing useful can be done now, run buffdeck-msg brain idle; BuffDeck checks again in 10 minutes. Reply with one short line.",
-        env!("CARGO_MANIFEST_DIR")
+        "[BuffDeck night mode] I am going to sleep. You are the lead agent now: take over the command center until morning. Work the task list in {} one small task at a time (read it first, run each check, tick the box). Then keep work moving: read buffdeck-msg list, task next, memory read, mail read, bus read --topic agents and queue list; assign work with ask/send aN and check results; close tasks with task done and memory add. Update {} after each step: done, running, what I should check first. Safety: no secrets; do not change account, fleet, pairing or remote-control settings; do not approve remote control; do not push git. If nothing is useful now, run buffdeck-msg brain idle; BuffDeck checks again in 10 minutes. Reply with one short line.",
+        path.display(),
+        report.display()
     )
 }
 
@@ -109,12 +328,37 @@ impl AppView {
             return true;
         }
         if on {
+            // Night mode is powered by a signed-in agent. If the current brain
+            // slot cannot run, pick the signed-in slot with the most free usage.
+            let cur = self.brain_account_index();
+            let cur_ok = self.profiles.get(cur).is_some_and(|p| p.logged_in);
+            if !self.settings.brain_enabled || !cur_ok {
+                if self.brain_auto_candidate().is_none() {
+                    self.toast(
+                        "NIGHT MODE needs a signed-in account. Sign in to any slot first.",
+                        pal().amber,
+                    );
+                    cx.notify();
+                    return false;
+                }
+                if !self.brain_enable_auto(cx) {
+                    cx.notify();
+                    return false;
+                }
+            }
             if !self.brain_set_away(true, cx) {
+                self.toast(
+                    "NIGHT MODE could not start the brain. Open BRAIN and pick a signed-in account.",
+                    pal().amber,
+                );
+                cx.notify();
                 return false;
             }
             self.night_on = true;
             self.night_started_ms = now_ms();
             self.night_wake_at = 0;
+            self.night_restarts = 0;
+            self.morning_dismissed = false;
             if self.night_inhibit.is_none() {
                 self.night_inhibit = spawn_inhibit();
             }
@@ -131,26 +375,46 @@ impl AppView {
                 },
                 if asked { "queued" } else { "not queued" }
             );
+            let brain_name = self
+                .profiles
+                .get(self.brain_account_index())
+                .map(|p| p.name.clone())
+                .unwrap_or_else(|| "the brain".into());
             self.toast(
                 if asked {
-                    "NIGHT MODE ON. The brain is in control and this PC stays awake. Click NIGHT MODE to end."
+                    format!(
+                        "NIGHT MODE ON · {} leads. This PC stays awake; click NIGHT MODE to end.",
+                        brain_name
+                    )
                 } else {
-                    "NIGHT MODE ON. The brain is working away; click NIGHT MODE to end."
+                    format!(
+                        "NIGHT MODE ON · {} leads. Click NIGHT MODE to end.",
+                        brain_name
+                    )
                 },
                 pal().lime,
             );
         } else {
-            self.night_on = false;
-            self.night_started_ms = 0;
-            self.night_wake_at = 0;
-            self.night_stop_inhibit();
-            if self.brain_away {
-                self.brain_set_away(false, cx);
+            if self.night_started_ms > 0 {
+                write_morning_fallback(self.night_started_ms, now_ms());
             }
-            self.publish_brain_status();
-            bd_log!(info, "night", "night mode off");
+            let report = morning_report_path();
+            let report_ready = std::fs::read_to_string(&report)
+                .map(|t| !t.trim().is_empty())
+                .unwrap_or(false);
+            self.night_clear(cx);
+            bd_log!(
+                info,
+                "night",
+                "night mode off (morning report {})",
+                if report_ready { "ready" } else { "missing" }
+            );
             self.toast(
-                "Night mode off. Away mode is off; the brain keeps its chat.",
+                if report_ready {
+                    format!("Night mode off. Morning report: {}", report.display())
+                } else {
+                    "Night mode off. Away mode is off; the brain keeps its chat.".to_string()
+                },
                 pal().muted,
             );
         }
@@ -158,6 +422,20 @@ impl AppView {
         true
     }
 
+    /// Turn night mode off without a toast. Shared by the off switch and the
+    /// automatic stops so each stop shows exactly one toast.
+    fn night_clear(&mut self, cx: &mut Context<Self>) {
+        self.night_on = false;
+        self.night_started_ms = 0;
+        self.night_wake_at = 0;
+        self.night_restarts = 0;
+        self.night_stop_inhibit();
+        if self.brain_away {
+            self.brain_set_away(false, cx);
+        }
+        self.publish_brain_status();
+    }
+
     /// Header chip / palette action: toggle night mode.
     pub fn night_toggle(&mut self, cx: &mut Context<Self>) {
         let on = !self.night_on;
@@ -167,6 +445,30 @@ impl AppView {
     /// Cheap tick work for night mode: the 10-hour safety stop, turning off
     /// when the brain is disabled, and the periodic recheck after `brain idle`.
     pub fn night_tick(&mut self, now: i64, cx: &mut Context<Self>) -> bool {
+        // Scheduled night mode: start and stop from the local clock. Try at
+        // most once a minute so a failed start does not toast every tick.
+        let schedule = parse_schedule(
+            &self.settings.night_schedule_start,
+            &self.settings.night_schedule_end,
+        );
+        if schedule.is_some() && now - self.night_sched_try_ms >= 60_000 {
+            match scheduled_night_action(local_minutes(now), self.night_on, schedule) {
+                ScheduledNight::Start => {
+                    self.night_sched_try_ms = now;
+                    if self.brain_auto_candidate().is_some() && self.night_set(true, cx) {
+                        bd_log!(info, "night", "scheduled night mode started");
+                        return true;
+                    }
+                }
+                ScheduledNight::Stop => {
+                    self.night_sched_try_ms = now;
+                    self.night_set(false, cx);
+                    bd_log!(info, "night", "scheduled night mode ended");
+                    return true;
+                }
+                ScheduledNight::None => {}
+            }
+        }
         match next_night_action(
             now,
             self.night_on,
@@ -177,13 +479,32 @@ impl AppView {
         ) {
             NightAction::KeepGoing => false,
             NightAction::StopExpired => {
+                if self.night_started_ms > 0 {
+                    write_morning_fallback(self.night_started_ms, now);
+                }
+                let report = morning_report_path();
+                let report_ready = std::fs::read_to_string(&report)
+                    .map(|t| !t.trim().is_empty())
+                    .unwrap_or(false);
                 bd_log!(info, "night", "night mode ended after 10 hours");
-                self.night_set(false, cx);
-                self.toast("Night mode ended after 10 hours.", pal().amber);
+                self.night_clear(cx);
+                self.toast(
+                    if report_ready {
+                        format!(
+                            "Night mode ended after 10 hours. Morning report: {}",
+                            report.display()
+                        )
+                    } else {
+                        "Night mode ended after 10 hours.".to_string()
+                    },
+                    pal().amber,
+                );
+                cx.notify();
                 true
             }
             NightAction::StopBrainOff => {
-                self.night_set(false, cx);
+                self.night_clear(cx);
+                cx.notify();
                 true
             }
             NightAction::WakeBrain => {
@@ -208,11 +529,139 @@ mod tests {
     fn night_instruction_is_one_compact_line_with_safety_rules() {
         let p = night_instruction();
         assert!(p.starts_with("[BuffDeck night mode]"));
-        assert!(p.contains("docs/NIGHT-TASKS.md"));
+        assert!(p.contains("NIGHT-TASKS.md"));
+        assert!(p.contains("brain/NIGHT-TASKS.md"));
+        assert!(p.contains("MORNING.md"));
+        assert!(p.contains("lead agent"));
         assert!(p.contains("no secrets"));
         assert!(p.contains("buffdeck-msg brain idle"));
         assert!(!p.contains('\n'));
-        assert!(p.len() < 900, "night instruction must fit one brain prompt: {}", p.len());
+        assert!(
+            p.len() < 900,
+            "night instruction must fit one brain prompt: {}",
+            p.len()
+        );
+    }
+
+    #[test]
+    fn night_tasks_file_is_written_to_the_brain_office() {
+        let _guard = crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner());
+        let home = std::env::temp_dir().join(format!(
+            "bd_night_tasks_{}_{}",
+            std::process::id(),
+            std::time::SystemTime::now()
+                .duration_since(std::time::UNIX_EPOCH)
+                .map(|d| d.as_nanos())
+                .unwrap_or(0)
+        ));
+        let _ = std::fs::remove_dir_all(&home);
+        let prev = std::env::var_os("BUFFDECK_HOME");
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let path = write_night_tasks();
+        let text = std::fs::read_to_string(&path).unwrap_or_default();
+        let inside_home = path.starts_with(&home);
+        let p = night_instruction();
+        match prev {
+            Some(v) => unsafe { std::env::set_var("BUFFDECK_HOME", v) },
+            None => unsafe { std::env::remove_var("BUFFDECK_HOME") },
+        }
+        assert!(
+            inside_home,
+            "task file must live under the BuffDeck home: {}",
+            path.display()
+        );
+        assert_eq!(text, NIGHT_TASKS_TEXT);
+        assert!(text.contains("BuffDeck night tasks"));
+        assert!(p.contains(&path.display().to_string()));
+        let _ = std::fs::remove_dir_all(&home);
+    }
+
+    #[test]
+    fn night_schedule_parses_and_crosses_midnight() {
+        assert_eq!(parse_hhmm("23:00"), Some(23 * 60));
+        assert_eq!(parse_hhmm("7:05"), Some(7 * 60 + 5));
+        assert_eq!(parse_hhmm("24:00"), None);
+        assert_eq!(parse_hhmm("12:60"), None);
+        assert_eq!(parse_hhmm("noon"), None);
+        assert_eq!(fmt_hhmm(23 * 60), "23:00");
+        assert_eq!(parse_schedule("23:00", "07:00"), Some((1380, 420)));
+        assert_eq!(parse_schedule("23:00", "23:00"), None);
+        assert_eq!(parse_schedule("", "07:00"), None);
+        let sched = Some((1380, 420));
+        // 23:30 inside the overnight window, night off: start.
+        assert_eq!(
+            scheduled_night_action(1410, false, sched),
+            ScheduledNight::Start
+        );
+        // 02:00 still inside: keep going.
+        assert_eq!(
+            scheduled_night_action(120, true, sched),
+            ScheduledNight::None
+        );
+        // 07:00 at the end: stop.
+        assert_eq!(
+            scheduled_night_action(420, true, sched),
+            ScheduledNight::Stop
+        );
+        // 12:00 outside, night off: nothing.
+        assert_eq!(
+            scheduled_night_action(720, false, sched),
+            ScheduledNight::None
+        );
+        // Daytime schedule 09:00-17:00.
+        let day = Some((540, 1020));
+        assert_eq!(
+            scheduled_night_action(600, false, day),
+            ScheduledNight::Start
+        );
+        assert_eq!(
+            scheduled_night_action(1020, true, day),
+            ScheduledNight::Stop
+        );
+        // No schedule: never acts.
+        assert_eq!(
+            scheduled_night_action(600, false, None),
+            ScheduledNight::None
+        );
+    }
+
+    #[test]
+    fn morning_fallback_writes_report_only_when_missing_or_stale() {
+        let _guard = crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner());
+        let home = std::env::temp_dir().join(format!(
+            "bd_night_fallback_{}_{}",
+            std::process::id(),
+            std::time::SystemTime::now()
+                .duration_since(std::time::UNIX_EPOCH)
+                .map(|d| d.as_nanos())
+                .unwrap_or(0)
+        ));
+        let _ = std::fs::remove_dir_all(&home);
+        let prev = std::env::var_os("BUFFDECK_HOME");
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let started = crate::util::now_ms() - 60_000;
+        let ended = crate::util::now_ms();
+        let wrote = write_morning_fallback(started, ended);
+        let path = morning_report_path();
+        let text = std::fs::read_to_string(&path).unwrap_or_default();
+        // A fresh report from the brain is kept.
+        let kept = write_morning_fallback(started, ended);
+        // A report older than this night is replaced.
+        let replaced = write_morning_fallback(ended + 60_000, ended + 120_000);
+        match prev {
+            Some(v) => unsafe { std::env::set_var("BUFFDECK_HOME", v) },
+            None => unsafe { std::env::remove_var("BUFFDECK_HOME") },
+        }
+        let _ = std::fs::remove_dir_all(&home);
+        assert!(wrote, "fallback must write a missing report");
+        assert!(text.contains("# Morning report"));
+        assert!(text.contains("## Pending"));
+        assert!(!kept, "a fresh brain report must be kept");
+        assert!(replaced, "a stale report must be replaced");
     }
 
     #[test]
diff --git a/src/notify.rs b/src/notify.rs
index d4dae12..f9f6621 100644
--- a/src/notify.rs
+++ b/src/notify.rs
@@ -237,9 +237,10 @@ fn now_ms() -> i64 {
 #[cfg(test)]
 mod tests {
     use super::*;
+    #[cfg(unix)]
     use std::fs;
-    use std::os::unix::fs::PermissionsExt;
     use std::sync::Mutex;
+    #[cfg(unix)]
     use std::time::{Duration, Instant};
 
     static ENV_LOCK: Mutex<()> = Mutex::new(());
@@ -312,6 +313,7 @@ mod tests {
         assert!(!should_notify(true, false));
     }
 
+    #[cfg(unix)]
     #[test]
     fn notify_runs_fake_command_once() {
         let _guard = ENV_LOCK.lock().unwrap_or_else(|e| e.into_inner());
@@ -329,7 +331,7 @@ mod tests {
             "#!/bin/sh\nprintf '%s|%s\\n' \"$1\" \"$2\" >> \"$BD_NOTIFY_RECORD\"\n",
         )
         .unwrap();
-        fs::set_permissions(&script, fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(&script);
 
         let old_cmd = std::env::var_os("BUFFDECK_NOTIFY_CMD");
         let old_rec = std::env::var_os("BD_NOTIFY_RECORD");
diff --git a/src/peers.rs b/src/peers.rs
index 593b813..e971a61 100644
--- a/src/peers.rs
+++ b/src/peers.rs
@@ -9,7 +9,6 @@ use serde::{Deserialize, Serialize};
 use std::collections::HashMap;
 use std::fs;
 use std::io::{Read, Write};
-use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};
 use std::path::{Path, PathBuf};
 
 // ------------------------------------------------------------------ SHA-256
@@ -441,15 +440,10 @@ pub fn save_peers_to(path: &Path, peers: &[Peer]) -> Result<(), String> {
     .map_err(|e| e.to_string())?;
     let tmp = path.with_extension(format!("json.tmp.{}", std::process::id()));
     let write = || -> std::io::Result<()> {
-        let mut f = fs::OpenOptions::new()
-            .write(true)
-            .create(true)
-            .truncate(true)
-            .mode(0o600)
-            .open(&tmp)?;
+        let mut f = crate::platform::create_private(&tmp)?;
         f.write_all(body.as_bytes())?;
         f.sync_all()?;
-        fs::set_permissions(&tmp, fs::Permissions::from_mode(0o600))?;
+        crate::platform::set_private(&tmp);
         fs::rename(&tmp, path)?;
         Ok(())
     };
@@ -857,8 +851,12 @@ mod tests {
             },
         ];
         save_peers_to(&path, &peers).unwrap();
-        let mode = fs::metadata(&path).unwrap().permissions().mode() & 0o777;
-        assert_eq!(mode, 0o600, "peers.json must be private");
+        #[cfg(unix)]
+        {
+            use std::os::unix::fs::PermissionsExt;
+            let mode = fs::metadata(&path).unwrap().permissions().mode() & 0o777;
+            assert_eq!(mode, 0o600, "peers.json must be private");
+        }
         let loaded = load_peers_from(&path);
         assert_eq!(loaded, peers);
         // No temp files left behind.
diff --git a/src/platform.rs b/src/platform.rs
new file mode 100644
index 0000000..2557ce7
--- /dev/null
+++ b/src/platform.rs
@@ -0,0 +1,90 @@
+//! Small OS helpers so BuffDeck builds and runs on Linux and Windows.
+
+use std::fs;
+use std::path::Path;
+
+/// Mark a file as executable (0755 on Unix). No-op on Windows.
+pub fn make_executable(path: &Path) {
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::PermissionsExt;
+        let _ = fs::set_permissions(path, fs::Permissions::from_mode(0o755));
+    }
+    #[cfg(not(unix))]
+    {
+        let _ = path;
+    }
+}
+
+/// Restrict a file to its owner (0600 on Unix). No-op on Windows.
+pub fn set_private(path: &Path) {
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::PermissionsExt;
+        let _ = fs::set_permissions(path, fs::Permissions::from_mode(0o600));
+    }
+    #[cfg(not(unix))]
+    {
+        let _ = path;
+    }
+}
+
+/// Create a private file (0600 on Unix) for writing, truncated.
+pub fn create_private(path: &Path) -> std::io::Result<fs::File> {
+    let mut opts = fs::OpenOptions::new();
+    opts.write(true).create(true).truncate(true);
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::OpenOptionsExt;
+        opts.mode(0o600);
+    }
+    opts.open(path)
+}
+
+/// Ask a process to stop (SIGTERM on Unix). No-op on Windows.
+pub fn terminate_pid(pid: u32) {
+    #[cfg(unix)]
+    unsafe {
+        libc::kill(pid as i32, libc::SIGTERM);
+    }
+    #[cfg(not(unix))]
+    {
+        let _ = pid;
+    }
+}
+
+/// Strip the Windows extended-length prefix (`\\?\`) that `fs::canonicalize` adds.
+/// Node CLIs and `cmd.exe` do not accept `\\?\C:\...` as a working directory.
+pub fn strip_win_prefix_str(text: &str) -> String {
+    #[cfg(windows)]
+    {
+        if let Some(rest) = text.strip_prefix(r"\\?\UNC\") {
+            return format!(r"\\{}", rest);
+        }
+        if let Some(rest) = text.strip_prefix(r"\\?\") {
+            return rest.to_string();
+        }
+    }
+    text.to_string()
+}
+
+/// [`strip_win_prefix_str`] for a path.
+pub fn strip_win_prefix(path: std::path::PathBuf) -> std::path::PathBuf {
+    std::path::PathBuf::from(strip_win_prefix_str(&path.to_string_lossy()))
+}
+
+/// Force-kill a process (SIGKILL on Unix, `taskkill /F /T` on Windows).
+pub fn kill_pid(pid: u32) {
+    #[cfg(unix)]
+    unsafe {
+        libc::kill(pid as i32, libc::SIGKILL);
+    }
+    #[cfg(windows)]
+    {
+        let _ = std::process::Command::new("taskkill")
+            .args(["/F", "/PID", &pid.to_string(), "/T"])
+            .stdout(std::process::Stdio::null())
+            .stderr(std::process::Stdio::null())
+            .status();
+    }
+}
diff --git a/src/project.rs b/src/project.rs
index 5638c24..fe94020 100644
--- a/src/project.rs
+++ b/src/project.rs
@@ -947,6 +947,7 @@ fn lan_peer_status_with(bin: &Path) -> Result<LanPeer, String> {
 }
 
 /// One `file://` URI per line for `wl-copy --type text/uri-list`.
+#[cfg(not(windows))]
 pub fn uri_list_for(path: &Path) -> Result<String, String> {
     let abs = if path.is_absolute() {
         path.to_path_buf()
@@ -971,21 +972,48 @@ pub fn uri_list_for(path: &Path) -> Result<String, String> {
     Ok(format!("file://{}\n", enc))
 }
 
+/// Windows: `file:///C:/Users/...` with forward slashes and `:` kept for the drive.
+#[cfg(windows)]
+pub fn uri_list_for(path: &Path) -> Result<String, String> {
+    let abs = if path.is_absolute() {
+        path.to_path_buf()
+    } else {
+        std::env::current_dir()
+            .map_err(|e| format!("Cannot read current directory: {e}"))?
+            .join(path)
+    };
+    let abs = fs::canonicalize(&abs).unwrap_or(abs);
+    if !abs.is_absolute() {
+        return Err("Path must be absolute.".to_string());
+    }
+    let mut text = abs.to_string_lossy().into_owned();
+    if let Some(rest) = text.strip_prefix(r"\\?\UNC\") {
+        text = format!(r"\\{}", rest);
+    } else if let Some(rest) = text.strip_prefix(r"\\?\") {
+        text = rest.to_string();
+    }
+    let text = text.replace('\\', "/");
+    let mut enc = String::from("file:///");
+    for b in text.trim_start_matches('/').as_bytes() {
+        if b.is_ascii_alphanumeric() || matches!(*b, b'-' | b'.' | b'_' | b'~' | b'/' | b':') {
+            enc.push(*b as char);
+        } else {
+            enc.push_str(&format!("%{:02X}", b));
+        }
+    }
+    Ok(format!("{}\n", enc))
+}
+
 fn expand_tilde(raw: &str) -> Result<PathBuf, String> {
     let raw = raw.trim();
     if raw.is_empty() {
         return Err("path is required".to_string());
     }
     if raw == "~" {
-        return std::env::var_os("HOME")
-            .map(PathBuf::from)
-            .ok_or_else(|| "HOME is not set.".to_string());
+        return Ok(crate::config::home_dir());
     }
     if let Some(rest) = raw.strip_prefix("~/") {
-        let home = std::env::var_os("HOME")
-            .map(PathBuf::from)
-            .ok_or_else(|| "HOME is not set.".to_string())?;
-        return Ok(home.join(rest));
+        return Ok(crate::config::home_dir().join(rest));
     }
     Ok(PathBuf::from(raw))
 }
@@ -1335,10 +1363,10 @@ mod tests {
         let _ = fs::remove_dir_all(&root);
     }
 
+    #[cfg(unix)]
     fn write_script(path: &Path, body: &str) {
-        use std::os::unix::fs::PermissionsExt;
         fs::write(path, body).unwrap();
-        fs::set_permissions(path, fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(path);
     }
 
     #[test]
@@ -1452,6 +1480,7 @@ mod tests {
         let _ = fs::remove_dir_all(&root);
     }
 
+    #[cfg(unix)]
     #[test]
     fn projmap_bin_and_running_helpers() {
         let root = temp_root("projmap");
@@ -1524,6 +1553,7 @@ mod tests {
         assert!(parse_lan_status("not json").is_err());
     }
 
+    #[cfg(unix)]
     #[test]
     fn send_to_pc_puts_uri_list_on_shared_clipboard() {
         let root = temp_root("send");
diff --git a/src/pty_session.rs b/src/pty_session.rs
index 26375fc..0f21734 100644
--- a/src/pty_session.rs
+++ b/src/pty_session.rs
@@ -332,7 +332,7 @@ impl PtySession {
             cmd.arg("--continue");
             cmd.arg(chat);
         }
-        cmd.cwd(cwd);
+        cmd.cwd(crate::platform::strip_win_prefix_str(cwd));
         cmd.env("TERM", "xterm-256color");
         cmd.env("COLORTERM", "truecolor");
         cmd.env("TERM_PROGRAM", "BuffDeck");
@@ -345,10 +345,11 @@ impl PtySession {
         cmd.env("BUFFDECK_HOME", bd_home.to_string_lossy().to_string());
         let helper_dir = bd_home.join("bin");
         let old_path = std::env::var("PATH").unwrap_or_default();
+        let sep = if cfg!(windows) { ';' } else { ':' };
         let new_path = if old_path.is_empty() {
             helper_dir.to_string_lossy().to_string()
         } else {
-            format!("{}:{}", helper_dir.to_string_lossy(), old_path)
+            format!("{}{}{}", helper_dir.to_string_lossy(), sep, old_path)
         };
         cmd.env("PATH", new_path);
         if let Some(parent) = config_dir.parent() {
@@ -411,10 +412,29 @@ impl PtySession {
         thread::spawn(move || {
             let mut reader = reader;
             let mut buf = [0u8; 16384];
+            // Windows ConPTY (portable-pty 0.9 sets PSEUDOCONSOLE_INHERIT_CURSOR) asks the
+            // terminal for the cursor position with ESC[6n at startup and sends no output
+            // until it gets a reply. Answer like a real terminal. Keep the last 3 bytes
+            // so a query split across reads is still seen.
+            #[cfg(windows)]
+            let mut tail: Vec<u8> = Vec::new();
             loop {
                 match reader.read(&mut buf) {
                     Ok(0) => break,
                     Ok(n) => {
+                        #[cfg(windows)]
+                        {
+                            let mut scan = Vec::with_capacity(tail.len() + n);
+                            scan.extend_from_slice(&tail);
+                            scan.extend_from_slice(&buf[..n]);
+                            if scan.windows(4).any(|w| w == b"\x1b[6n") {
+                                if let Ok(mut w) = s_reader.writer.lock() {
+                                    let _ = w.write_all(b"\x1b[1;1R");
+                                    let _ = w.flush();
+                                }
+                            }
+                            tail = scan[scan.len().saturating_sub(3)..].to_vec();
+                        }
                         if let Ok(mut parser) = s_reader.parser.lock() {
                             parser.process(&buf[..n]);
                         }
@@ -527,15 +547,13 @@ impl PtySession {
             let _ = k.kill();
         }
         if let Some(pid) = self.pid {
-            unsafe {
-                libc::kill(pid as i32, libc::SIGTERM);
-            }
+            crate::platform::terminate_pid(pid);
         }
         self.alive.store(false, Ordering::Relaxed);
     }
 
-    /// Force-kill the child process (SIGKILL) when a normal `terminate` did not
-    /// stop it. Used by the shutdown path to leave no CLI process behind.
+    /// Force-kill the child process when a normal `terminate` did not stop it.
+    /// Used by the shutdown path to leave no CLI process behind.
     pub fn force_kill(&self) {
         if let Ok(mut killer) = self.killer.lock()
             && let Some(k) = killer.as_mut()
@@ -543,9 +561,7 @@ impl PtySession {
             let _ = k.kill();
         }
         if let Some(pid) = self.pid {
-            unsafe {
-                libc::kill(pid as i32, libc::SIGKILL);
-            }
+            crate::platform::kill_pid(pid);
         }
         self.alive.store(false, Ordering::Relaxed);
     }
@@ -793,7 +809,169 @@ pub fn encode_key(
     }
 }
 
-#[cfg(test)]
+// The tests spawn `/bin/sh` and drive it with POSIX shell commands.
+/// Live probe for the Windows login screen: `cargo test probe_login_screen_on_windows -- --ignored --nocapture`.
+/// Spawns the real CLI in a fresh profile, prints the screen and what the login matcher sees.
+#[cfg(all(test, windows))]
+mod win_probe {
+    use super::*;
+
+    #[test]
+    #[ignore]
+    fn probe_login_screen_on_windows() {
+        let cli = crate::config::cli_bin();
+        let wasm = crate::config::home_dir().join(r".config\manicode\tree-sitter.wasm");
+        let dir = std::env::temp_dir().join("bd-login-probe");
+        let _ = std::fs::remove_dir_all(&dir);
+        let s = PtySession::spawn(
+            &cli,
+            &dir,
+            &crate::config::default_cwd(),
+            None,
+            40,
+            120,
+            Some(&wasm),
+            4,
+            4,
+        )
+        .expect("spawn freebuff");
+        for step in 0..3 {
+            std::thread::sleep(std::time::Duration::from_secs(5));
+            let snap = s.snapshot(false);
+            let text = snap.text.clone();
+            let info = crate::login::login_info(&text);
+            eprintln!(
+                "=== step {step} bytes={} alive={} exit={:?} ===",
+                s.bytes_since(),
+                s.alive(),
+                s.exit_code()
+            );
+            eprintln!("{text}");
+            eprintln!(
+                "=== info on_login={} needs_enter={} waiting={} error={} url={:?} prompt={} ===",
+                info.on_login,
+                info.needs_enter,
+                info.waiting,
+                info.error,
+                info.url.as_deref().map(|u| &u[..u.len().min(70)]),
+                crate::login::login_prompt(&text)
+            );
+            if step == 1 {
+                eprintln!("--- sending Enter after step 1 ---");
+                s.write_bytes(b"\r");
+            }
+        }
+        s.terminate();
+    }
+
+    fn raw_probe(label: &str, program: &str, args: &[&str], envs: &[(&str, &str)], secs: u64) {
+        let pty = native_pty_system();
+        let pair = pty
+            .openpty(PtySize {
+                rows: 40,
+                cols: 120,
+                pixel_width: 0,
+                pixel_height: 0,
+            })
+            .unwrap();
+        let mut cmd = CommandBuilder::new(program);
+        for a in args {
+            cmd.arg(a);
+        }
+        for (k, v) in envs {
+            cmd.env(k, v);
+        }
+        let mut child = match pair.slave.spawn_command(cmd) {
+            Ok(c) => c,
+            Err(e) => {
+                eprintln!("[{label}] spawn failed: {e}");
+                return;
+            }
+        };
+        drop(pair.slave);
+        let mut reader = pair.master.try_clone_reader().unwrap();
+        let mut writer = pair.master.take_writer().unwrap();
+        let (tx, rx) = std::sync::mpsc::channel::<Vec<u8>>();
+        let label_owned = label.to_string();
+        std::thread::spawn(move || {
+            let mut buf = [0u8; 4096];
+            loop {
+                match reader.read(&mut buf) {
+                    Ok(0) => {
+                        eprintln!("[{label_owned}] reader EOF");
+                        break;
+                    }
+                    Ok(n) => {
+                        if buf[..n].windows(4).any(|w| w == b"\x1b[6n") {
+                            let _ = writer.write_all(b"\x1b[1;1R");
+                            let _ = writer.flush();
+                        }
+                        let _ = tx.send(buf[..n].to_vec());
+                    }
+                    Err(e) => {
+                        eprintln!("[{label_owned}] reader error: {e:?}");
+                        break;
+                    }
+                }
+            }
+        });
+        let deadline = std::time::Instant::now() + Duration::from_secs(secs);
+        let mut all: Vec<u8> = Vec::new();
+        let mut exited = false;
+        while std::time::Instant::now() < deadline {
+            if let Ok(v) = rx.recv_timeout(Duration::from_millis(150)) {
+                all.extend_from_slice(&v);
+            }
+            if !exited && let Ok(Some(st)) = child.try_wait() {
+                eprintln!("[{label}] exited: {st:?}");
+                exited = true;
+            }
+        }
+        eprintln!(
+            "[{label}] raw bytes={} head={:?}",
+            all.len(),
+            String::from_utf8_lossy(&all[..all.len().min(400)])
+        );
+        let _ = child.kill();
+    }
+
+    #[test]
+    #[ignore]
+    fn probe_raw_reads_on_windows() {
+        raw_probe(
+            "cmd-echo",
+            r"C:\Windows\System32\cmd.exe",
+            &["/C", "echo hello-from-conpty & ping -n 2 127.0.0.1 >nul"],
+            &[],
+            4,
+        );
+        let cli = crate::config::cli_bin();
+        let dir = std::env::temp_dir().join("bd-raw-probe");
+        let _ = std::fs::remove_dir_all(&dir);
+        let _ = std::fs::create_dir_all(&dir);
+        let dir_s = dir.to_string_lossy().to_string();
+        raw_probe(
+            "freebuff-plain",
+            &cli.to_string_lossy(),
+            &[],
+            &[
+                ("TERM", "xterm-256color"),
+                ("COLORTERM", "truecolor"),
+                ("FREEBUFF_CONFIG_DIR", &dir_s),
+            ],
+            10,
+        );
+        raw_probe(
+            "freebuff-login",
+            &cli.to_string_lossy(),
+            &["login"],
+            &[("TERM", "xterm-256color"), ("FREEBUFF_CONFIG_DIR", &dir_s)],
+            8,
+        );
+    }
+}
+
+#[cfg(all(test, unix))]
 mod tests {
     use super::*;
     use std::time::Instant;
diff --git a/src/queue.rs b/src/queue.rs
index 707ee16..dd06dd8 100644
--- a/src/queue.rs
+++ b/src/queue.rs
@@ -723,4 +723,62 @@ mod tests {
         q.paused = true;
         assert!(q.blocks_brain());
     }
+
+    #[test]
+    fn assist_prompts_removed_together_restore_as_one_batch() {
+        // The brain's AI ASSIST adds its shaped prompts one by one through
+        // `add`; there is no special batch marker on the queue items. When
+        // the user clears or closes the tab, the removed prompts still share
+        // one recovery batch and keep their queue order.
+        let mut q = PromptQueue::default();
+        let draft = "plan the release";
+        q.add("Plan the release steps").unwrap();
+        q.add("List release risks").unwrap();
+        q.add("Write the release checklist").unwrap();
+        // Assist items have no undo snapshot of their own.
+        assert!(q.items.iter().all(|i| i.undo.is_none()));
+        let removed = q.clear();
+        assert!(q.items.is_empty());
+        let entries = recovery_entries(&removed, "a1", "cleared", 1_700_000_000_000, 42);
+        assert_eq!(entries.len(), 3);
+        assert!(entries.iter().all(|e| e.batch == 42));
+        assert!(entries.iter().all(|e| e.reason == "cleared"));
+        assert!(entries.iter().all(|e| e.tab == "a1"));
+        assert!(entries.iter().all(|e| e.undo.is_none()));
+        assert_eq!(entries[0].text, "Plan the release steps");
+        assert_eq!(entries[2].text, "Write the release checklist");
+        // A blank draft is refused before assist is requested.
+        assert!(q.add(draft.trim()).is_ok());
+        assert!(q.add("   ").is_err());
+    }
+
+    #[test]
+    fn assist_items_have_no_free_undo_until_a_spelling_fix() {
+        // UNDO is only a spelling-fix snapshot. Undo does nothing for plain
+        // assist prompts until a local fix stores the earlier text; after
+        // UNDO the fix snapshot is gone and a second UNDO does nothing.
+        let mut q = PromptQueue::default();
+        let a = q.add("fix teh queue").unwrap();
+        let b = q.add("plain assist prompt").unwrap();
+        assert!(!q.undo_item(a));
+        assert_eq!(q.undo_all(), 0);
+        assert!(q.fix_item(a).is_some());
+        assert_eq!(q.get(a).unwrap().text, "fix the queue");
+        assert_eq!(q.get(a).unwrap().undo.as_deref(), Some("fix teh queue"));
+        assert!(q.get(b).unwrap().undo.is_none());
+        // undo_all is a group undo for every item that has a fix snapshot.
+        assert_eq!(q.undo_all(), 1);
+        assert_eq!(q.get(a).unwrap().text, "fix teh queue");
+        assert_eq!(q.undo_all(), 0);
+        // A removed fix keeps its undo snapshot in the recovery row.
+        assert!(q.fix_item(a).is_some());
+        let removed = q.clear();
+        let entries = recovery_entries(&removed, "a1", "cleared", 1, 7);
+        assert_eq!(entries[0].undo.as_deref(), Some("fix teh queue"));
+        assert!(entries[1].undo.is_none());
+    }
+
+    // Note: queue.rs has no signed-in account state. The "can AI ASSIST run"
+    // check lives in the UI (views_deck.rs `can_assist`: no edit open and a
+    // non-empty draft) and in brain.rs (brain must be enabled and signed in).
 }
diff --git a/src/theme.rs b/src/theme.rs
index 5a6c226..4f72639 100644
--- a/src/theme.rs
+++ b/src/theme.rs
@@ -25,47 +25,47 @@ pub struct Palette {
 }
 
 pub const NEON: Palette = Palette {
-    bg: 0x05070F,
-    bg_deep: 0x03050B,
-    panel: 0x0A0F1E,
-    panel_hi: 0x0F162B,
-    card: 0x0C1224,
-    border: 0x1A2440,
-    border_hi: 0x2A3A63,
-    text: 0xE8EEF9,
-    text_soft: 0xB8C4DA,
-    muted: 0x8D98B2,
-    faint: 0x7684A7,
-    cyan: 0x22D3EE,
-    violet: 0xA78BFA,
-    lime: 0xA3E635,
-    pink: 0xF472B6,
-    amber: 0xFBBF24,
-    rose: 0xFB7185,
-    blue: 0x60A5FA,
-    term_bg: 0x070A14,
+    bg: 0x04060F,
+    bg_deep: 0x02030A,
+    panel: 0x0A1024,
+    panel_hi: 0x121A38,
+    card: 0x0B1229,
+    border: 0x22305A,
+    border_hi: 0x3A4F8A,
+    text: 0xEEF3FF,
+    text_soft: 0xC4D0E8,
+    muted: 0x9AA6C4,
+    faint: 0x808EB3,
+    cyan: 0x38DDF7,
+    violet: 0xB49CFF,
+    lime: 0xB4F23F,
+    pink: 0xFB82C2,
+    amber: 0xFFCB47,
+    rose: 0xFF8597,
+    blue: 0x76B5FF,
+    term_bg: 0x060912,
 };
 
 pub const MIDNIGHT: Palette = Palette {
-    bg: 0x0B1016,
-    bg_deep: 0x070B10,
-    panel: 0x111821,
-    panel_hi: 0x17212D,
-    card: 0x131B26,
-    border: 0x243140,
-    border_hi: 0x33475C,
-    text: 0xE6EDF3,
-    text_soft: 0xB6C2D0,
-    muted: 0x94A2B0,
-    faint: 0x7C8EA2,
-    cyan: 0x5CC8D7,
-    violet: 0x9CA8F5,
-    lime: 0xA8D46A,
-    pink: 0xE58BB8,
-    amber: 0xE8BF6A,
-    rose: 0xE87A8A,
-    blue: 0x6FA8E8,
-    term_bg: 0x0A0F15,
+    bg: 0x0A1017,
+    bg_deep: 0x060A10,
+    panel: 0x101824,
+    panel_hi: 0x182331,
+    card: 0x131C29,
+    border: 0x2A394C,
+    border_hi: 0x3E5570,
+    text: 0xEAF1F7,
+    text_soft: 0xBECAD8,
+    muted: 0x9DABB9,
+    faint: 0x8697AA,
+    cyan: 0x69D2E0,
+    violet: 0xAAB4FA,
+    lime: 0xB3DE76,
+    pink: 0xEB96C2,
+    amber: 0xEFC878,
+    rose: 0xEE8695,
+    blue: 0x7BB2EE,
+    term_bg: 0x090E15,
 };
 
 pub const DAYLIGHT: Palette = Palette {
@@ -123,6 +123,17 @@ pub fn hsa(c: u32, a: f32) -> Hsla {
     rgb(c).alpha(a).into()
 }
 
+/// Blend two opaque colors: `t` = 0 gives `a`, `t` = 1 gives `b`.
+pub fn mix(a: u32, b: u32, t: f32) -> u32 {
+    let t = t.clamp(0.0, 1.0);
+    let ch = |shift: u32| {
+        let ca = ((a >> shift) & 0xff) as f32;
+        let cb = ((b >> shift) & 0xff) as f32;
+        ((ca * (1.0 - t) + cb * t).round() as u32) << shift
+    };
+    ch(16) | ch(8) | ch(0)
+}
+
 /// Accent color by account slot (the Freebuff desktop app has its own blue).
 pub fn accent_for_slot(slot: usize) -> u32 {
     let p = pal();
diff --git a/src/views_chat.rs b/src/views_chat.rs
index e496799..3495bec 100644
--- a/src/views_chat.rs
+++ b/src/views_chat.rs
@@ -10,7 +10,7 @@ use crate::app::{AppView, Nav};
 use crate::config::{MAX_CHAT_TABS, tab_account};
 use crate::history::{TranscriptEntry, TranscriptRole};
 use crate::stats::shorten_path;
-use crate::theme::{accent_for_slot, hx, hxa, pal};
+use crate::theme::{accent_for_slot, hsa, hx, hxa, pal};
 use crate::util::*;
 use crate::views_overview::VisualMode;
 use crate::widgets::*;
@@ -116,6 +116,7 @@ impl AppView {
     }
 
     /// Send the composer text without moving keyboard focus (debug tick hook).
+    #[cfg(debug_assertions)]
     pub fn chat_send_deferred(&mut self, bypass: bool, cx: &mut Context<Self>) {
         self.chat_send_input(bypass, None, cx);
     }
@@ -335,12 +336,17 @@ impl AppView {
                 .cursor_pointer()
                 .border_1()
                 .when(t_sel, |el| {
-                    el.bg(hxa(t_accent, 0.14)).border_color(hxa(t_accent, 0.6))
+                    el.bg(linear_gradient(
+                        120.,
+                        linear_color_stop(hsa(t_accent, 0.22), 0.),
+                        linear_color_stop(hsa(p.violet, 0.12), 1.),
+                    ))
+                    .border_color(hxa(t_accent, 0.65))
                 })
                 .when(!t_sel, |el| {
                     el.bg(hx(p.panel))
                         .border_color(hx(p.border))
-                        .hover(|s| s.bg(hx(p.panel_hi)))
+                        .hover(|s| s.bg(hx(p.panel_hi)).border_color(hxa(t_accent, 0.4)))
                 })
                 .on_click(cx.listener(move |this, _, window, cx| {
                     this.active_tab = Some(t);
@@ -369,7 +375,7 @@ impl AppView {
                         } else {
                             FontWeight::NORMAL
                         })
-                        .text_size(px(9.5))
+                        .text_size(px(10.))
                         .text_color(hx(if t_sel { p.text } else { p.text_soft }))
                         .child(format!("{} · {}", t_name, one_line(&t_title, 18))),
                 );
@@ -386,10 +392,14 @@ impl AppView {
             .gap_2()
             .w_full()
             .p(px(12.))
-            .rounded(px(12.))
-            .bg(hx(p.panel))
+            .rounded(px(14.))
+            .bg(linear_gradient(
+                135.,
+                linear_color_stop(hsa(p.panel, 1.0), 0.),
+                linear_color_stop(hsa(accent, if working { 0.14 } else { 0.06 }), 1.),
+            ))
             .border_1()
-            .border_color(hxa(accent, if working { 0.5 } else { 0.25 }))
+            .border_color(hxa(accent, if working { 0.55 } else { 0.3 }))
             .child(
                 div()
                     .flex()
@@ -481,7 +491,7 @@ impl AppView {
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.))
+                            .text_size(px(10.))
                             .text_color(hx(p.muted))
                             .truncate()
                             .child(shorten_path(&cwd)),
@@ -518,10 +528,14 @@ impl AppView {
                 .flex_col()
                 .gap_3()
                 .p(px(14.))
-                .rounded(px(14.))
-                .bg(hx(p.term_bg))
+                .rounded(px(16.))
+                .bg(linear_gradient(
+                    180.,
+                    linear_color_stop(hsa(p.panel, 0.85), 0.),
+                    linear_color_stop(hsa(p.term_bg, 1.0), 1.),
+                ))
                 .border_1()
-                .border_color(hx(p.border));
+                .border_color(hxa(accent, 0.2));
 
             if transcript.is_empty() {
                 scroll = scroll.child(
@@ -574,11 +588,15 @@ impl AppView {
                                     .flex()
                                     .flex_col()
                                     .gap_1()
-                                    .p(px(11.))
-                                    .rounded(px(12.))
-                                    .bg(hxa(accent, 0.13))
+                                    .p(px(12.))
+                                    .rounded(px(16.))
+                                    .bg(linear_gradient(
+                                        135.,
+                                        linear_color_stop(hsa(accent, 0.22), 0.),
+                                        linear_color_stop(hsa(p.violet, 0.12), 1.),
+                                    ))
                                     .border_1()
-                                    .border_color(hxa(accent, 0.4))
+                                    .border_color(hxa(accent, 0.55))
                                     .child(
                                         div()
                                             .flex()
@@ -588,7 +606,7 @@ impl AppView {
                                                 div()
                                                     .font_family(FONT_MONO)
                                                     .font_weight(FontWeight::SEMIBOLD)
-                                                    .text_size(px(9.))
+                                                    .text_size(px(10.))
                                                     .text_color(hx(accent))
                                                     .child("YOU"),
                                             )
@@ -596,7 +614,7 @@ impl AppView {
                                                 el.child(
                                                     div()
                                                         .font_family(FONT_MONO)
-                                                        .text_size(px(8.5))
+                                                        .text_size(px(10.))
                                                         .text_color(hx(p.muted))
                                                         .child(when),
                                                 )
@@ -621,14 +639,18 @@ impl AppView {
                             .flex()
                             .flex_col()
                             .gap_2()
-                            .p(px(12.))
-                            .rounded(px(12.))
-                            .bg(hx(p.panel))
+                            .p(px(14.))
+                            .rounded(px(16.))
+                            .bg(linear_gradient(
+                                150.,
+                                linear_color_stop(hsa(p.panel, 1.0), 0.),
+                                linear_color_stop(hsa(accent, 0.07), 1.),
+                            ))
                             .border_1()
                             .border_color(if entry.complete {
-                                hx(p.border)
+                                hxa(accent, 0.28)
                             } else {
-                                hxa(p.lime, 0.4)
+                                hxa(p.lime, 0.55)
                             })
                             .child(
                                 div()
@@ -642,7 +664,7 @@ impl AppView {
                                         div()
                                             .font_family(FONT_MONO)
                                             .font_weight(FontWeight::SEMIBOLD)
-                                            .text_size(px(9.))
+                                            .text_size(px(10.))
                                             .text_color(hx(accent))
                                             .child("AGENT"),
                                     )
@@ -650,7 +672,7 @@ impl AppView {
                                         el.child(
                                             div()
                                                 .font_family(FONT_MONO)
-                                                .text_size(px(8.5))
+                                                .text_size(px(10.))
                                                 .text_color(hx(p.muted))
                                                 .child(when),
                                         )
@@ -676,7 +698,7 @@ impl AppView {
                                     .child(
                                         div()
                                             .font_family(FONT_MONO)
-                                            .text_size(px(8.5))
+                                            .text_size(px(10.))
                                             .text_color(hx(p.faint))
                                             .child(format!("#{}", idx + 1)),
                                     ),
@@ -701,16 +723,20 @@ impl AppView {
                                     .flex_col()
                                     .gap_1()
                                     .w_full()
-                                    .p(px(9.))
-                                    .rounded(px(8.))
-                                    .bg(hxa(p.violet, 0.05))
+                                    .p(px(10.))
+                                    .rounded(px(10.))
+                                    .bg(linear_gradient(
+                                        120.,
+                                        linear_color_stop(hsa(p.violet, 0.12), 0.),
+                                        linear_color_stop(hsa(p.blue, 0.05), 1.),
+                                    ))
                                     .border_1()
-                                    .border_color(hxa(p.violet, 0.2))
+                                    .border_color(hxa(p.violet, 0.28))
                                     .child(section_label("THINKING", p.violet))
                                     .child(
                                         div()
                                             .font_family(FONT_MONO)
-                                            .text_size(px(9.5))
+                                            .text_size(px(10.))
                                             .line_height(px(14.))
                                             .text_color(hx(p.muted))
                                             .whitespace_normal()
@@ -751,10 +777,14 @@ impl AppView {
                     .gap_2()
                     .w_full()
                     .p(px(10.))
-                    .rounded(px(10.))
-                    .bg(hxa(p.lime, 0.06))
+                    .rounded(px(12.))
+                    .bg(linear_gradient(
+                        120.,
+                        linear_color_stop(hsa(p.lime, 0.12), 0.),
+                        linear_color_stop(hsa(p.cyan, 0.04), 1.),
+                    ))
                     .border_1()
-                    .border_color(hxa(p.lime, 0.25))
+                    .border_color(hxa(p.lime, 0.35))
                     .child(dot(p.lime, true))
                     .child(
                         div()
@@ -771,7 +801,7 @@ impl AppView {
                     line = line.child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.5))
+                            .text_size(px(10.))
                             .text_color(hx(p.text_soft))
                             .child(format!("last tool: {}", t)),
                     );
@@ -799,11 +829,15 @@ impl AppView {
                 .flex_col()
                 .gap_1()
                 .w_full()
-                .p(px(10.))
-                .rounded(px(10.))
-                .bg(hxa(p.amber, 0.06))
+                .p(px(11.))
+                .rounded(px(12.))
+                .bg(linear_gradient(
+                    120.,
+                    linear_color_stop(hsa(p.amber, 0.12), 0.),
+                    linear_color_stop(hsa(p.card, 0.4), 1.),
+                ))
                 .border_1()
-                .border_color(hxa(p.amber, 0.28))
+                .border_color(hxa(p.amber, 0.35))
                 .child(
                     div()
                         .flex()
@@ -814,7 +848,7 @@ impl AppView {
                             div()
                                 .font_family(FONT_MONO)
                                 .font_weight(FontWeight::SEMIBOLD)
-                                .text_size(px(9.5))
+                                .text_size(px(10.))
                                 .text_color(hx(p.amber))
                                 .child(format!(
                                     "QUEUED HERE · {}{}",
@@ -836,7 +870,7 @@ impl AppView {
                 qcol = qcol.child(
                     div()
                         .font_family(FONT_MONO)
-                        .text_size(px(9.5))
+                        .text_size(px(10.))
                         .text_color(hx(p.text_soft))
                         .truncate()
                         .child(format!("{}. {}", i + 1, one_line(text, 110))),
@@ -861,10 +895,14 @@ impl AppView {
             .gap_2()
             .w_full()
             .p(px(12.))
-            .rounded(px(12.))
-            .bg(hx(p.panel))
+            .rounded(px(14.))
+            .bg(linear_gradient(
+                135.,
+                linear_color_stop(hsa(p.panel, 1.0), 0.),
+                linear_color_stop(hsa(accent, 0.08), 1.),
+            ))
             .border_1()
-            .border_color(hxa(accent, 0.35));
+            .border_color(hxa(accent, 0.4));
         if alive {
             composer = composer
                 .child(
@@ -898,7 +936,7 @@ impl AppView {
                 .child(
                     div()
                         .font_family(FONT_MONO)
-                        .text_size(px(9.))
+                        .text_size(px(10.))
                         .text_color(hx(p.muted))
                         .whitespace_normal()
                         .child(if queue_on {
@@ -967,10 +1005,14 @@ impl AppView {
             .flex_1()
             .min_h_0()
             .w_full()
-            .rounded(px(14.))
-            .bg(hx(p.term_bg))
+            .rounded(px(16.))
+            .bg(linear_gradient(
+                160.,
+                linear_color_stop(hsa(p.panel, 0.9), 0.),
+                linear_color_stop(hsa(p.term_bg, 1.0), 1.),
+            ))
             .border_1()
-            .border_color(hx(p.border))
+            .border_color(hxa(p.cyan, 0.25))
             .child(icon(IconName::MessageSquare, p.cyan, 26.))
             .child(
                 div()
diff --git a/src/views_common.rs b/src/views_common.rs
index 6a410d6..9251003 100644
--- a/src/views_common.rs
+++ b/src/views_common.rs
@@ -2,24 +2,45 @@ use gpui_kit::prelude::FluentBuilder as _;
 use gpui_kit::*;
 
 use crate::app::AppView;
-use crate::theme::{hx, hxa, pal};
+use crate::theme::{hsa, hx, hxa, pal};
 use crate::widgets::*;
 
+/// Shared layout scale for every screen. Keep these values in one place so
+/// page padding, section gaps, cards, tiles and control heights match.
+pub const PAGE_PAD_X: f32 = 18.0;
+pub const PAGE_PAD_Y: f32 = 14.0;
+pub const SECTION_GAP: f32 = 12.0;
+pub const CARD_PAD: f32 = 16.0;
+pub const CARD_RADIUS: f32 = 16.0;
+pub const TILE_RADIUS: f32 = 12.0;
+
 pub fn page_header(title: &str, subtitle: &str, accent: u32, right: Option<AnyElement>) -> Div {
     let p = pal();
     let sc = crate::scale::current();
     let mut row = div()
         .flex()
+        .flex_none()
         .items_center()
         .gap_3()
         .w_full()
-        .pb(px(14.))
+        .min_h(px(64.))
+        .px(px(16.))
+        .py(px(12.))
+        .rounded(px(CARD_RADIUS))
+        .bg(linear_gradient(
+            125.,
+            linear_color_stop(hsa(accent, 0.18), 0.),
+            linear_color_stop(hsa(p.panel, 0.96), 1.0),
+        ))
+        .border_1()
+        .border_color(hxa(accent, 0.30))
         .child(
             div()
                 .w(px(4.))
-                .h(px(crate::scale::scale(36., sc)))
+                .h(px(crate::scale::scale(38., sc)))
+                .flex_none()
                 .rounded(px(999.))
-                .bg(hx(accent)),
+                .bg(accent_gradient(accent)),
         )
         .child(
             div()
@@ -32,20 +53,24 @@ pub fn page_header(title: &str, subtitle: &str, accent: u32, right: Option<AnyEl
                     div()
                         .font_family(FONT_MONO)
                         .font_weight(FontWeight::BOLD)
-                        .text_size(px(crate::scale::font(21., sc)))
+                        .text_size(px(crate::scale::font(22., sc)))
                         .text_color(hx(p.text))
+                        .whitespace_nowrap()
+                        .truncate()
                         .child(title.to_string()),
                 )
                 .child(
                     div()
                         .font_family(FONT_MONO)
                         .text_size(px(crate::scale::font(10., sc)))
-                        .text_color(hx(p.muted))
+                        .text_color(hx(p.text_soft))
+                        .whitespace_nowrap()
+                        .truncate()
                         .child(subtitle.to_string()),
                 ),
         );
     if let Some(r) = right {
-        row = row.child(r);
+        row = row.child(div().flex().items_center().gap_2().flex_none().child(r));
     }
     row
 }
@@ -54,32 +79,58 @@ pub fn card(title: &str, subtitle: &str, accent: u32, body: AnyElement) -> Div {
     let p = pal();
     div()
         .flex()
+        .flex_none()
         .flex_col()
-        .gap_3()
-        .p(px(16.))
-        .rounded(px(14.))
-        .bg(hx(p.panel))
+        .w_full()
+        .rounded(px(CARD_RADIUS))
+        .bg(linear_gradient(
+            165.,
+            linear_color_stop(hsa(p.card, 1.0), 0.),
+            linear_color_stop(hsa(p.panel, 1.0), 1.0),
+        ))
         .border_1()
-        .border_color(hx(p.border))
-        .min_w_0()
+        .border_color(hxa(accent, 0.24))
+        .overflow_hidden()
+        .child(div().w_full().h(px(2.)).flex_none().bg(linear_gradient(
+            90.,
+            linear_color_stop(hsa(accent, 0.95), 0.),
+            linear_color_stop(hsa(accent, 0.0), 0.7),
+        )))
         .child(
             div()
                 .flex()
-                .items_center()
-                .gap_2()
-                .child(div().w(px(3.)).h(px(13.)).rounded(px(999.)).bg(hx(accent)))
-                .child(section_label(title.to_uppercase(), p.text_soft))
-                .when(!subtitle.is_empty(), |el| {
-                    el.child(
-                        div()
-                            .font_family(FONT_MONO)
-                            .text_size(px(9.5))
-                            .text_color(hx(p.muted))
-                            .child(subtitle.to_string()),
-                    )
-                }),
+                .flex_col()
+                .gap_3()
+                .p(px(CARD_PAD))
+                .min_w_0()
+                .child(
+                    div()
+                        .flex()
+                        .items_center()
+                        .gap_2()
+                        .h(px(16.))
+                        .child(
+                            div()
+                                .w(px(3.))
+                                .h(px(13.))
+                                .flex_none()
+                                .rounded(px(999.))
+                                .bg(accent_gradient(accent)),
+                        )
+                        .child(section_label(title.to_uppercase(), p.text_soft))
+                        .when(!subtitle.is_empty(), |el| {
+                            el.child(
+                                div()
+                                    .font_family(FONT_MONO)
+                                    .text_size(px(10.))
+                                    .text_color(hx(p.muted))
+                                    .truncate()
+                                    .child(subtitle.to_string()),
+                            )
+                        }),
+                )
+                .child(body),
         )
-        .child(body)
 }
 
 impl AppView {
@@ -104,7 +155,7 @@ impl AppView {
             .track_focus(&focus)
             .h(px(crate::scale::hit_height(crate::scale::scale(30., sc))))
             .px(px(crate::scale::scale(10., sc)))
-            .rounded(px(8.))
+            .rounded(px(9.))
             .flex()
             .items_center()
             .bg(if focused {
@@ -149,7 +200,7 @@ impl AppView {
                                 .h(px(14.))
                                 .ml(px(1.))
                                 .flex_none()
-                                .bg(hx(p.cyan)),
+                                .bg(accent_gradient(p.cyan)),
                         )
                     }),
             )
diff --git a/src/views_deck.rs b/src/views_deck.rs
index 53270f7..1b3448b 100644
--- a/src/views_deck.rs
+++ b/src/views_deck.rs
@@ -153,10 +153,13 @@ impl AppView {
             .flex()
             .flex_col()
             .child(self.render_tabbar(window, cx))
-            .child(self.render_chatbar(cx));
+            .child(self.render_chatbar(window, cx));
         if let Some(banner) = self.render_restore_banner(cx) {
             col = col.child(banner);
         }
+        if let Some(banner) = self.render_morning_banner(cx) {
+            col = col.child(banner);
+        }
         let mut main = div()
             .px(px(OUTER_PAD))
             .pb(px(OUTER_PAD))
@@ -205,6 +208,7 @@ impl AppView {
         Some(
             div()
                 .flex()
+                .flex_wrap()
                 .items_center()
                 .gap_3()
                 .mx(px(OUTER_PAD))
@@ -222,7 +226,7 @@ impl AppView {
                         .flex_col()
                         .gap_0p5()
                         .flex_1()
-                        .min_w_0()
+                        .min_w(px(150.))
                         .child(section_label("RESTORE SESSION", p.cyan))
                         .child(
                             div()
@@ -248,16 +252,88 @@ impl AppView {
         )
     }
 
+    /// Banner with the MORNING.md report after a night session.
+    fn render_morning_banner(&mut self, cx: &mut Context<Self>) -> Option<AnyElement> {
+        if self.night_on || self.morning_dismissed {
+            return None;
+        }
+        let preview = crate::night::morning_report_preview()?;
+        let p = pal();
+        Some(
+            div()
+                .flex()
+                .flex_wrap()
+                .items_center()
+                .gap_3()
+                .mx(px(OUTER_PAD))
+                .mt(px(10.))
+                .px(px(14.))
+                .py(px(9.))
+                .rounded(px(12.))
+                .bg(hxa(p.violet, 0.08))
+                .border_1()
+                .border_color(hxa(p.violet, 0.35))
+                .child(icon(IconName::FileText, p.violet, 15.))
+                .child(
+                    div()
+                        .flex()
+                        .flex_col()
+                        .gap_0p5()
+                        .flex_1()
+                        .min_w(px(150.))
+                        .child(section_label("MORNING REPORT", p.violet))
+                        .child(
+                            div()
+                                .font_family(FONT_MONO)
+                                .text_size(px(10.5))
+                                .text_color(hx(p.text_soft))
+                                .whitespace_normal()
+                                .child(preview),
+                        ),
+                )
+                .child(
+                    button_base("morning-open", "OPEN REPORT", p.violet, true).on_click(
+                        cx.listener(|this, _, _, cx| {
+                            if !crate::night::open_morning_report() {
+                                this.toast(
+                                    format!(
+                                        "Could not open {}",
+                                        crate::night::morning_report_path().display()
+                                    ),
+                                    pal().amber,
+                                );
+                            }
+                            cx.notify();
+                        }),
+                    ),
+                )
+                .child(
+                    button_base("morning-dismiss", "DISMISS", p.muted, false).on_click(
+                        cx.listener(|this, _, _, cx| {
+                            this.morning_dismissed = true;
+                            cx.notify();
+                        }),
+                    ),
+                )
+                .into_any_element(),
+        )
+    }
+
     // ------------------------------------------------------------------ tab bar
 
-    fn render_tabbar(&mut self, _window: &mut Window, cx: &mut Context<Self>) -> AnyElement {
+    fn render_tabbar(&mut self, window: &mut Window, cx: &mut Context<Self>) -> AnyElement {
         let p = pal();
         let now = now_ms();
+        // On a narrow window the account tabs are the priority: drop the
+        // secondary buttons and the status sub-line so all slots stay visible.
+        let compact = f32::from(window.viewport_size().width) < 780.0;
         let cli_blocked = self.cli_login_block_reason().is_some();
         let mut tabs: Vec<AnyElement> = Vec::new();
         for account in 0..MAX_PROFILES {
             let view_tab = self.account_focus_tab(account);
             let profile = self.profiles[account].clone();
+            let on = self.settings.account_on(account);
+            let locked = self.settings.account_locked(account);
             let has_session = account_tabs(account).any(|t| self.sessions[t].is_some());
             let extra_live = account_tabs(account)
                 .skip(1)
@@ -280,7 +356,11 @@ impl AppView {
             let live_alive = live.map(|l| l.session.alive()).unwrap_or(false);
             let active = tab_account(self.active_tab_idx()) == account;
             let accent = accent_for_slot(account);
-            let status_color = if !has_session {
+            let status_color = if !on {
+                p.faint
+            } else if locked {
+                p.amber
+            } else if !has_session {
                 p.faint
             } else if !alive {
                 p.rose
@@ -289,30 +369,36 @@ impl AppView {
             } else {
                 accent
             };
-            let sub_text = match live {
-                Some(_) if !live_alive => "ended · restart".to_string(),
-                Some(l) if working => {
-                    format!("working · {}", fmt_elapsed((now - l.working_since).max(0)))
-                }
-                Some(l) => {
-                    let mut s = "idle".to_string();
-                    if let Some(m) = &l.model {
-                        s.push_str(" · ");
-                        s.push_str(&one_line(m, 22));
+            let sub_text = if !on {
+                "off · opt-in".to_string()
+            } else if locked {
+                "locked".to_string()
+            } else {
+                match live {
+                    Some(_) if !live_alive => "ended · restart".to_string(),
+                    Some(l) if working => {
+                        format!("working · {}", fmt_elapsed((now - l.working_since).max(0)))
                     }
-                    s
-                }
-                None => {
-                    if has_session {
-                        "ended · restart".to_string()
-                    } else if profile.logged_in {
-                        "not running".to_string()
-                    } else if profile.held {
-                        "signed out · held".to_string()
-                    } else if cli_blocked {
-                        "login blocked · limit".to_string()
-                    } else {
-                        "not logged in".to_string()
+                    Some(l) => {
+                        let mut s = "idle".to_string();
+                        if let Some(m) = &l.model {
+                            s.push_str(" · ");
+                            s.push_str(&one_line(m, 22));
+                        }
+                        s
+                    }
+                    None => {
+                        if has_session {
+                            "ended · restart".to_string()
+                        } else if profile.logged_in {
+                            "not running".to_string()
+                        } else if profile.held {
+                            "signed out · held".to_string()
+                        } else if cli_blocked {
+                            "login blocked · limit".to_string()
+                        } else {
+                            "not logged in".to_string()
+                        }
                     }
                 }
             };
@@ -321,25 +407,42 @@ impl AppView {
                 .id(format!("tab-{}", account))
                 .h(px(38.))
                 .flex_1()
-                .min_w(px(96.))
+                .min_w(if compact { px(0.) } else { px(96.) })
                 .max_w(px(226.))
-                .px(px(10.))
+                .px(if compact { px(6.) } else { px(10.) })
                 .rounded(px(10.))
                 .flex()
                 .items_center()
-                .gap_2()
+                .gap(if compact { px(4.) } else { px(8.) })
                 .cursor_pointer()
-                .when(active, |el| {
+                .when(active && on, |el| {
                     el.bg(hx(p.panel)).border_1().border_color(hxa(accent, 0.6))
                 })
-                .when(!active, |el| {
+                .when(!active && on, |el| {
                     el.bg(hxa(p.panel, 0.45))
                         .border_1()
                         .border_color(hx(p.border))
                         .hover(|s| s.bg(hx(p.panel)))
                 })
+                .when(!on, |el| {
+                    el.bg(hxa(p.bg_deep, 0.6))
+                        .border_1()
+                        .border_color(hx(p.border))
+                })
+                .when(locked, |el| el.border_color(hxa(p.amber, 0.5)))
                 .on_click(cx.listener(move |this, _, window, cx| {
-                    this.select_account(account, window, cx);
+                    if !this.settings.account_on(account) {
+                        this.toast(
+                            format!(
+                                "Account {} is off (opt-in). Turn it on in CONFIG → CLI ACCOUNTS.",
+                                account + 1
+                            ),
+                            pal().amber,
+                        );
+                        cx.notify();
+                    } else {
+                        this.select_account(account, window, cx);
+                    }
                 }))
                 .child(dot(status_color, working))
                 .child(
@@ -352,21 +455,41 @@ impl AppView {
                         .child(
                             div()
                                 .font_weight(FontWeight::SEMIBOLD)
-                                .text_size(px(12.))
-                                .text_color(hx(if active { p.text } else { p.text_soft }))
+                                .text_size(px(if compact { 10.5 } else { 12. }))
+                                .text_color(hx(if !on {
+                                    p.faint
+                                } else if active {
+                                    p.text
+                                } else {
+                                    p.text_soft
+                                }))
                                 .truncate()
-                                .child(profile.name.clone()),
+                                .child(if compact {
+                                    format!("A{}", account + 1)
+                                } else {
+                                    profile.name.clone()
+                                }),
                         )
-                        .child(
-                            div()
-                                .font_family(FONT_MONO)
-                                .text_size(px(9.))
-                                .text_color(hx(if working { p.lime } else { p.muted }))
-                                .truncate()
-                                .child(sub_text),
-                        ),
+                        .when(!compact, |el| {
+                            el.child(
+                                div()
+                                    .font_family(FONT_MONO)
+                                    .text_size(px(9.))
+                                    .text_color(hx(if working && on {
+                                        p.lime
+                                    } else if locked {
+                                        p.amber
+                                    } else if !on {
+                                        p.faint
+                                    } else {
+                                        p.muted
+                                    }))
+                                    .truncate()
+                                    .child(sub_text),
+                            )
+                        }),
                 );
-            if extra_live > 0 {
+            if extra_live > 0 && !compact {
                 tab = tab.child(
                     div()
                         .flex_none()
@@ -380,17 +503,32 @@ impl AppView {
                         .child(format!("+{}", extra_live)),
                 );
             }
+            if locked {
+                tab = tab.child(
+                    div()
+                        .flex_none()
+                        .px(px(5.))
+                        .py(px(1.))
+                        .rounded(px(5.))
+                        .bg(hxa(p.amber, 0.14))
+                        .font_family(FONT_MONO)
+                        .text_size(px(8.5))
+                        .text_color(hx(p.amber))
+                        .child("LOCK"),
+                );
+            }
             tabs.push(tab.into_any_element());
         }
 
         // Start button: starts the active account's primary tab, or the next free account.
         let active_account = self.active_account();
-        let free_slot = if self.sessions[active_account].is_none() {
+        let can_start = |s: usize| self.settings.account_on(s) && !self.settings.account_locked(s);
+        let free_slot = if self.sessions[active_account].is_none() && can_start(active_account) {
             Some(active_account)
         } else {
-            (0..MAX_PROFILES).find(|s| self.sessions[*s].is_none())
+            (0..MAX_PROFILES).find(|s| can_start(*s) && self.sessions[*s].is_none())
         };
-        if let Some(account) = free_slot {
+        if let Some(account) = free_slot.filter(|_| !compact) {
             let name = self.profiles[account].name.clone();
             let accent = accent_for_slot(account);
             let b = button_base(
@@ -419,7 +557,7 @@ impl AppView {
         let toggle_panels = div()
             .id("toggle-panels")
             .h(px(28.))
-            .px(px(10.))
+            .px(if compact { px(7.) } else { px(10.) })
             .rounded(px(8.))
             .flex()
             .items_center()
@@ -450,13 +588,15 @@ impl AppView {
                 if panels_on { p.cyan } else { p.muted },
                 13.,
             ))
-            .child(
-                div()
-                    .font_family(FONT_MONO)
-                    .font_weight(FontWeight::SEMIBOLD)
-                    .text_size(px(10.))
-                    .child("PANELS"),
-            );
+            .when(!compact, |el| {
+                el.child(
+                    div()
+                        .font_family(FONT_MONO)
+                        .font_weight(FontWeight::SEMIBOLD)
+                        .text_size(px(10.))
+                        .child("PANELS"),
+                )
+            });
 
         let new_btn = div()
             .id("deck-newproj")
@@ -562,6 +702,33 @@ impl AppView {
                     .child("DESK"),
             );
 
+        // Opt-in: a second Freebuff Desktop window with its own profile folder.
+        let desk2_btn = div()
+            .id("deck-desk2")
+            .h(px(28.))
+            .px(px(10.))
+            .rounded(px(8.))
+            .flex()
+            .items_center()
+            .gap_1()
+            .cursor_pointer()
+            .border_1()
+            .bg(hx(p.bg_deep))
+            .border_color(hx(p.border))
+            .text_color(hx(p.muted))
+            .hover(|s| s.border_color(hxa(p.amber, 0.45)))
+            .on_click(cx.listener(|this, _, window, cx| {
+                this.run_action("desk-two-open", window, cx);
+            }))
+            .child(icon(IconName::Monitor, p.amber, 13.))
+            .child(
+                div()
+                    .font_family(FONT_MONO)
+                    .font_weight(FontWeight::SEMIBOLD)
+                    .text_size(px(10.))
+                    .child("DESK 2"),
+            );
+
         div()
             .h(px(TABBAR_H))
             .flex_none()
@@ -580,10 +747,11 @@ impl AppView {
                     .overflow_hidden()
                     .children(tabs),
             )
-            .child(new_btn)
-            .child(projmap_btn)
-            .child(send_btn)
-            .child(desk_btn)
+            .when(!compact, |el| el.child(new_btn))
+            .when(!compact, |el| el.child(projmap_btn))
+            .when(!compact, |el| el.child(send_btn))
+            .when(!compact, |el| el.child(desk_btn))
+            .when(!compact, |el| el.child(desk2_btn))
             .child(toggle_panels)
             .into_any_element()
     }
@@ -591,8 +759,9 @@ impl AppView {
     /// Chat strip for the active account: the primary chat, its extra chat
     /// tabs, and `+ NEW CHAT`. Switching chats is instant: each chat keeps its
     /// own live terminal until it is closed.
-    fn render_chatbar(&mut self, cx: &mut Context<Self>) -> AnyElement {
+    fn render_chatbar(&mut self, window: &mut Window, cx: &mut Context<Self>) -> AnyElement {
         let p = pal();
+        let compact = f32::from(window.viewport_size().width) < 780.0;
         let account = self.active_account();
         let active_tab = self.active_tab_idx();
         let accent = accent_for_slot(account);
@@ -792,25 +961,29 @@ impl AppView {
             .px(px(OUTER_PAD))
             .pb(px(6.))
             .flex()
+            .flex_wrap()
             .items_center()
             .gap_1()
-            .child(
-                div()
-                    .flex_none()
-                    .mr(px(2.))
-                    .font_family(FONT_MONO)
-                    .text_size(px(8.5))
-                    .text_color(hx(p.faint))
-                    .child("CHATS"),
-            )
+            .when(!compact, |el| {
+                el.child(
+                    div()
+                        .flex_none()
+                        .mr(px(2.))
+                        .font_family(FONT_MONO)
+                        .text_size(px(8.5))
+                        .text_color(hx(p.faint))
+                        .child("CHATS"),
+                )
+            })
             .child(
                 div()
                     .flex()
+                    .flex_wrap()
                     .items_center()
                     .gap_1()
                     .flex_1()
                     .min_w_0()
-                    .overflow_hidden()
+                    .when(!compact, |el| el.overflow_hidden())
                     .children(chips),
             )
             .child(brain_btn)
@@ -934,52 +1107,56 @@ impl AppView {
                     .child("least used today"),
             )
             .into_any_element();
-        let accounts = (0..MAX_PROFILES).map(|a| {
-            let prof = self.profiles[a].clone();
-            let selected = a == account && !auto_on;
-            let a_accent = accent_for_slot(a);
-            let dot_c = if prof.logged_in { a_accent } else { p.amber };
-            div()
-                .id(format!("brain-acc-{}", a))
-                .h(px(28.))
-                .px(px(9.))
-                .rounded(px(8.))
-                .flex()
-                .items_center()
-                .gap_1()
-                .cursor_pointer()
-                .border_1()
-                .when(selected, |el| {
-                    el.bg(hxa(a_accent, 0.16)).border_color(hxa(a_accent, 0.65))
-                })
-                .when(!selected, |el| {
-                    el.bg(hx(p.bg_deep))
-                        .border_color(hx(p.border))
-                        .hover(|s| s.border_color(hxa(a_accent, 0.45)))
-                })
-                .on_click(cx.listener(move |this, _, _, cx| this.brain_select_account(a, cx)))
-                .child(dot(dot_c, false))
-                .child(
-                    div()
-                        .font_family(FONT_MONO)
-                        .font_weight(FontWeight::SEMIBOLD)
-                        .text_size(px(9.5))
-                        .text_color(hx(if selected { p.text } else { p.text_soft }))
-                        .child(format!("A{} {}", a + 1, one_line(&prof.name, 14))),
-                )
-                .child(
-                    div()
-                        .font_family(FONT_MONO)
-                        .text_size(px(8.5))
-                        .text_color(hx(if prof.logged_in { p.lime } else { p.amber }))
-                        .child(if prof.logged_in {
-                            "signed in"
-                        } else {
-                            "login needed"
-                        }),
-                )
-                .into_any_element()
-        });
+        let accounts = (0..MAX_PROFILES)
+            .filter(|a| self.settings.account_on(*a) && !self.settings.account_locked(*a))
+            .map(|a| {
+                let prof = self.profiles[a].clone();
+                let selected = a == account && !auto_on;
+                let a_accent = accent_for_slot(a);
+                let dot_c = if prof.logged_in { a_accent } else { p.amber };
+                div()
+                    .id(format!("brain-acc-{}", a))
+                    .h(px(28.))
+                    .px(px(9.))
+                    .rounded(px(8.))
+                    .flex()
+                    .items_center()
+                    .gap_1()
+                    .cursor_pointer()
+                    .border_1()
+                    .when(selected, |el| {
+                        el.bg(hxa(a_accent, 0.16)).border_color(hxa(a_accent, 0.65))
+                    })
+                    .when(!selected, |el| {
+                        el.bg(hx(p.bg_deep))
+                            .border_color(hx(p.border))
+                            .hover(|s| s.border_color(hxa(a_accent, 0.45)))
+                    })
+                    .on_click(cx.listener(move |this, _, _, cx| this.brain_select_account(a, cx)))
+                    .child(dot(dot_c, false))
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .font_weight(FontWeight::SEMIBOLD)
+                            .text_size(px(9.5))
+                            .text_color(hx(if selected { p.text } else { p.text_soft }))
+                            .child(format!("A{} {}", a + 1, one_line(&prof.name, 14))),
+                    )
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(8.5))
+                            .text_color(hx(if prof.logged_in { p.lime } else { p.amber }))
+                            .child(if prof.logged_in {
+                                "signed in"
+                            } else if prof.held {
+                                "held · USE in CONFIG"
+                            } else {
+                                "login needed"
+                            }),
+                    )
+                    .into_any_element()
+            });
         panel = panel.child(
             div()
                 .flex()
@@ -1012,6 +1189,12 @@ impl AppView {
                     .text_color(hx(p.text_soft))
                     .child("One connected CLI account becomes the brain. It runs in a reserved chat tab of that account, in its own folder, with the buffdeck-msg helper on PATH. It can list chats, send work to other accounts, open folders and create projects. It uses your existing CLI login; no new key or service."),
             )
+            .child(
+                div()
+                    .text_size(px(11.5))
+                    .text_color(hx(p.text_soft))
+                    .child("NIGHT MODE: any signed-in agent can lead. START NIGHT MODE hands it the task list, keeps this PC awake, and asks it to keep MORNING.md updated for you."),
+            )
             .child(
                 div()
                     .flex()
@@ -1051,6 +1234,120 @@ impl AppView {
         }
         panel = panel.child(facts);
 
+        // Work panel: what the brain sees right now, with WAKE and RUN NEXT TASK.
+        let tasks = crate::autopilot::list(None, None);
+        let tasks_pending = tasks.iter().filter(|t| t.status == "pending").count();
+        let tasks_claimed = tasks.iter().filter(|t| t.status == "claimed").count();
+        let next_task = crate::autopilot::next_pending().map(|t| t.title);
+        let mail_unread = crate::mail::unread_counts()
+            .get(account)
+            .copied()
+            .unwrap_or(0);
+        let queue_waiting: usize = self.prompt_queues.iter().map(|q| q.items.len()).sum();
+        let idle_accounts: Vec<String> = (0..MAX_PROFILES)
+            .filter(|a| {
+                self.settings.account_on(*a)
+                    && !self.settings.account_locked(*a)
+                    && self.profiles.get(*a).is_some_and(|p| p.logged_in)
+            })
+            .filter(|a| {
+                !account_tabs(*a).any(|t| {
+                    self.live
+                        .get(t)
+                        .and_then(|l| l.as_ref())
+                        .is_some_and(|l| l.session.alive() && l.working)
+                })
+            })
+            .map(|a| format!("a{}", a + 1))
+            .collect();
+        let work_line = format!(
+            "TASKS {} pending · {} claimed   MAIL {} unread   QUEUE {}   IDLE {}",
+            tasks_pending,
+            tasks_claimed,
+            mail_unread,
+            queue_waiting,
+            if idle_accounts.is_empty() {
+                "none".to_string()
+            } else {
+                idle_accounts.join(" ")
+            }
+        );
+        let mut work = div()
+            .flex()
+            .flex_col()
+            .gap_1()
+            .p(px(10.))
+            .rounded(px(10.))
+            .bg(hx(p.bg_deep))
+            .border_1()
+            .border_color(hx(p.border))
+            .child(section_label("WORK", p.text_soft))
+            .child(
+                div()
+                    .font_family(FONT_MONO)
+                    .text_size(px(9.5))
+                    .text_color(hx(p.text_soft))
+                    .child(work_line),
+            );
+        if let Some(t) = &next_task {
+            work = work.child(
+                div()
+                    .font_family(FONT_MONO)
+                    .text_size(px(9.5))
+                    .text_color(hx(p.muted))
+                    .child(format!("NEXT: {}", one_line(t, 60))),
+            );
+        }
+        let sched = crate::night::parse_schedule(
+            &self.settings.night_schedule_start,
+            &self.settings.night_schedule_end,
+        );
+        let sched_line = match sched {
+            Some((s, e)) => format!(
+                "NIGHT SCHEDULE {} → {} (local time)",
+                crate::night::fmt_hhmm(s),
+                crate::night::fmt_hhmm(e)
+            ),
+            None => "NIGHT SCHEDULE off".to_string(),
+        };
+        work = work.child(
+            div()
+                .font_family(FONT_MONO)
+                .text_size(px(9.5))
+                .text_color(hx(p.muted))
+                .child(sched_line),
+        );
+        let mut work_btns = div().flex().items_center().gap_2().flex_wrap();
+        work_btns = work_btns.child(
+            button_base(
+                "brain-autodispatch",
+                if self.settings.auto_dispatch {
+                    "AUTO-DISPATCH: ON"
+                } else {
+                    "AUTO-DISPATCH: OFF"
+                },
+                if self.settings.auto_dispatch {
+                    p.lime
+                } else {
+                    p.text_soft
+                },
+                false,
+            )
+            .on_click(cx.listener(|this, _, _, cx| this.brain_toggle_auto_dispatch(cx))),
+        );
+        if self.brain_away && self.brain_sleeping {
+            work_btns = work_btns.child(
+                button_base("brain-wake", "WAKE BRAIN", p.amber, false)
+                    .on_click(cx.listener(|this, _, _, cx| this.brain_wake_now(cx))),
+            );
+        }
+        work_btns = work_btns.child(
+            button_base("brain-dispatch", "RUN NEXT TASK", accent, false)
+                .on_click(cx.listener(|this, _, _, cx| this.brain_dispatch_next(cx))),
+        );
+        work = work.child(work_btns);
+        panel = panel.child(work);
+
         panel = panel.child(
             div()
                 .flex()
@@ -1109,12 +1406,27 @@ impl AppView {
             let on = !this.brain_away;
             this.brain_set_away(on, cx);
         }));
+        let night_btn = button_base(
+            "brain-night-toggle",
+            if self.night_on {
+                "END NIGHT MODE"
+            } else {
+                "START NIGHT MODE"
+            },
+            if self.night_on { p.amber } else { p.lime },
+            false,
+        )
+        .on_click(cx.listener(|this, _, _, cx| {
+            this.night_toggle(cx);
+        }));
         let mut row = div()
             .flex()
+            .flex_wrap()
             .items_center()
             .gap_2()
             .child(open_btn)
             .child(away_btn)
+            .child(night_btn)
             .child(div().flex_1());
         if enabled {
             row = row.child(
@@ -2033,6 +2345,8 @@ impl AppView {
         let accent = accent_for_slot(account);
         let profile = self.profiles[account].clone();
         let logged = profile.logged_in;
+        let off = !self.settings.account_on(account);
+        let locked = self.settings.account_locked(account);
         let cli_ok = crate::config::cli_installed();
         let limits = crate::account_limits::effective_limits(&self.settings);
         let block_reason = if logged {
@@ -2064,6 +2378,7 @@ impl AppView {
         // Default names ("Account 1", ...) repeat the slot number; show the name only when it adds information.
         let slot_label = format!("ACCOUNT {}", account + 1);
         let display_name = profile.name.trim();
+        let narrow = f32::from(window.viewport_size().width) < 780.0;
         let heading = if display_name.is_empty()
             || display_name.eq_ignore_ascii_case(&format!("account {}", account + 1))
         {
@@ -2072,14 +2387,19 @@ impl AppView {
             format!("{} · {}", slot_label, display_name.to_uppercase())
         };
         let mut col = div()
+            .id(format!("launcher-scroll-{}", slot))
             .flex()
             .flex_col()
             .gap_3()
             .w_full()
+            .h_full()
+            .overflow_y_scroll()
+            .pb(px(12.))
             .max_w(px(760.))
             .child(
                 div()
                     .flex()
+                    .flex_wrap()
                     .items_center()
                     .gap_2()
                     .child(dot(if logged { accent } else { p.amber }, false))
@@ -2087,7 +2407,7 @@ impl AppView {
                         div()
                             .font_family(FONT_MONO)
                             .font_weight(FontWeight::BOLD)
-                            .text_size(px(18.))
+                            .text_size(px(if narrow { 15. } else { 18. }))
                             .text_color(hx(p.text))
                             .child(heading),
                     )
@@ -2099,6 +2419,30 @@ impl AppView {
                         pill(format!("LOGIN LIMIT {}/{}", limits.cli, limits.cli), p.amber, 0.1, p.amber)
                     } else {
                         pill("LOGIN NEEDED", p.amber, 0.1, p.amber)
+                    })
+                    .when(off, |el| {
+                        el.child(pill("OFF · OPT-IN", p.muted, 0.08, p.border_hi))
+                    })
+                    .when(locked, |el| {
+                        el.child(pill("LOCKED", p.amber, 0.1, p.amber))
+                    })
+                    .when(!logged && !off && !locked, |el| {
+                        el.child(div().flex_1()).child(
+                            button_base(
+                                ("launch-use-top", slot),
+                                if profile.held {
+                                    "USE THIS SLOT"
+                                } else {
+                                    "SIGN IN"
+                                },
+                                accent,
+                                true,
+                            )
+                            .on_click(cx.listener(move |this, _, window, cx| {
+                                this.use_cli_slot(account, window, cx);
+                            }))
+                            .child(icon(IconName::ArrowRight, p.bg_deep, 12.)),
+                        )
                     }),
             )
             .child(
@@ -2111,25 +2455,67 @@ impl AppView {
                             profile.name,
                             profile.email.clone().unwrap_or_else(|| "no email".into())
                         )
+                    } else if profile.held {
+                        format!(
+                            "This slot's login is held safe in ~/.config/buffdeck/held-accounts. USE THIS SLOT holds the lowest idle signed-in slot and puts this slot in its place. Limit: {} CLI + {} desktop signed in at once.",
+                            limits.cli, limits.desktop
+                        )
                     } else if let Some(reason) = block_reason.clone() {
                         format!(
                             "{} Profile: {}",
                             reason,
                             profile.config_dir.to_string_lossy()
                         )
-                    } else if profile.held {
-                        format!(
-                            "This account is signed out because the CLI login limit is full. Its login file is held safe in ~/.config/buffdeck/held-accounts. Free plan: {} CLI + {} desktop accounts signed in at once; more accounts need a paid plan.",
-                            limits.cli, limits.desktop
-                        )
                     } else {
                         format!(
                             "This account has its own Freebuff profile ({}). Start it and finish the login in your browser. BuffDeck presses Enter, opens the link, and shows OPEN LINK, COPY LINK, RETRY and CLI LOGIN fallback in the sign-in bar.",
                             profile.config_dir.to_string_lossy()
                         )
                     }),
-            )
-            .child(
+            );
+        if off {
+            col = col.child(
+                div()
+                    .p(px(12.))
+                    .rounded(px(10.))
+                    .bg(hxa(p.muted, 0.08))
+                    .border_1()
+                    .border_color(hxa(p.muted, 0.35))
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(11.))
+                            .text_color(hx(p.text_soft))
+                            .whitespace_normal()
+                            .child(format!(
+                                "Account {} is off (opt-in). Turn it on in CONFIG → CLI ACCOUNTS. Accounts 1 and 2 are on by default; at most {} accounts can be on at the same time.",
+                                account + 1,
+                                crate::config::MAX_ENABLED_ACCOUNTS
+                            )),
+                    ),
+            );
+        } else if locked {
+            col = col.child(
+                div()
+                    .p(px(12.))
+                    .rounded(px(10.))
+                    .bg(hxa(p.amber, 0.08))
+                    .border_1()
+                    .border_color(hxa(p.amber, 0.4))
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(11.))
+                            .text_color(hx(p.amber))
+                            .whitespace_normal()
+                            .child(format!(
+                                "{} is locked. Unlock it in CONFIG → CLI ACCOUNTS before it can start or get messages.",
+                                profile.name
+                            )),
+                    ),
+            );
+        }
+        col = col.child(
                 div()
                     .flex()
                     .flex_col()
@@ -2147,11 +2533,16 @@ impl AppView {
                             .gap_2()
                             .child(div().flex_1().min_w_0().child(self.input_box("cwd", "/path/to/project", window, cx)))
                             .child(
-                                button_base(("launch-start", slot), "START SESSION", accent, true)
-                                    .on_click(cx.listener(move |this, _, window, cx| {
-                                        this.start_session(slot, None, window, cx);
-                                    }))
-                                    .child(icon(IconName::Play, p.bg_deep, 12.)),
+                                if logged {
+                                    button_base(("launch-start", slot), "START SESSION", accent, true)
+                                        .on_click(cx.listener(move |this, _, window, cx| {
+                                            this.start_session(slot, None, window, cx);
+                                        }))
+                                        .child(icon(IconName::Play, p.bg_deep, 12.))
+                                        .into_any_element()
+                                } else {
+                                    div().into_any_element()
+                                },
                             ),
                     )
                     .child(
@@ -3286,7 +3677,34 @@ impl AppView {
         };
         let fix_draft = queue_btn("queue-fix-draft".to_string(), "FIX SPELLING", p.cyan, true)
             .on_click(cx.listener(|this, _, _, cx| this.queue_fix_composer(cx)));
-        let can_assist = editing.is_none() && !self.input_text("queue").trim().is_empty();
+        let draft_ready = editing.is_none() && !self.input_text("queue").trim().is_empty();
+        // AI ASSIST sends the draft to the brain account; it only works when
+        // that CLI account is signed in. Say why when the button is off.
+        let brain_acct = self.brain_account_index();
+        let brain_profile = self.profiles.get(brain_acct);
+        let brain_signed = brain_profile.is_some_and(|pr| pr.logged_in);
+        let any_signed = self.profiles.iter().any(|pr| pr.logged_in);
+        let can_assist = draft_ready && brain_signed;
+        let assist_hint: Option<String> = if !brain_signed {
+            if !any_signed {
+                Some("AI ASSIST is off: no CLI account is signed in.".to_string())
+            } else {
+                let name = brain_profile
+                    .map(|pr| pr.name.clone())
+                    .filter(|n| !n.trim().is_empty())
+                    .unwrap_or_else(|| format!("Account {}", brain_acct + 1));
+                Some(format!(
+                    "AI ASSIST is off: {} is not signed in. Sign in to it or pick another brain account.",
+                    name
+                ))
+            }
+        } else if editing.is_some() {
+            Some("Save or cancel the edit before using AI ASSIST.".to_string())
+        } else if !draft_ready {
+            Some("Type a rough prompt, then click AI ASSIST.".to_string())
+        } else {
+            None
+        };
         let mut assist_draft = queue_btn(
             "queue-assist".to_string(),
             "AI ASSIST",
@@ -3309,6 +3727,17 @@ impl AppView {
             .child(fix_draft)
             .child(assist_draft)
             .child(undo_draft);
+        if let Some(hint) = assist_hint {
+            let hint_color = if !brain_signed { p.amber } else { p.muted };
+            tool_row = tool_row.child(
+                div()
+                    .font_family(FONT_MONO)
+                    .text_size(px(8.5))
+                    .text_color(hx(hint_color))
+                    .whitespace_normal()
+                    .child(hint),
+            );
+        }
         if items.len() > 1 {
             let fix_all = queue_btn("queue-fix-all".to_string(), "FIX ALL", p.cyan, true)
                 .on_click(cx.listener(|this, _, _, cx| this.queue_fix_all(cx)));
@@ -5487,7 +5916,11 @@ impl AppView {
         match step {
             onboarding::Step::CliInstalled => self.install_cli(cx),
             onboarding::Step::SignedIn => {
-                let slot = self.profiles.iter().position(|p| !p.logged_in).unwrap_or(0);
+                let slot = self
+                    .profiles
+                    .iter()
+                    .position(|p| self.settings.account_on(p.slot) && !p.logged_in)
+                    .unwrap_or(0);
                 self.active_tab = Some(slot);
                 if self.live[slot].is_none() {
                     self.start_session(slot, None, window, cx);
@@ -5500,7 +5933,15 @@ impl AppView {
                 self.focus_input("cwd", window, cx);
             }
             onboarding::Step::FirstSession => {
-                let slot = self.profiles.iter().position(|p| p.logged_in).unwrap_or(0);
+                let slot = self
+                    .profiles
+                    .iter()
+                    .position(|p| {
+                        self.settings.account_on(p.slot)
+                            && !self.settings.account_locked(p.slot)
+                            && p.logged_in
+                    })
+                    .unwrap_or(0);
                 self.active_tab = Some(slot);
                 self.start_session(slot, None, window, cx);
             }
diff --git a/src/views_fleet.rs b/src/views_fleet.rs
index b44df00..3ec224a 100644
--- a/src/views_fleet.rs
+++ b/src/views_fleet.rs
@@ -2,14 +2,14 @@ use gpui_kit::assets::IconName;
 use gpui_kit::prelude::FluentBuilder as _;
 use gpui_kit::*;
 
-use crate::app::{AppView, Nav, OUTER_PAD};
+use crate::app::{AppView, Nav};
 use crate::config;
 use crate::fleet::MachineSnapshot;
 use crate::peers;
 use crate::stats;
-use crate::theme::{accent_for_slot, hx, hxa, pal};
+use crate::theme::{accent_for_slot, hsa, hx, hxa, pal};
 use crate::util::*;
-use crate::views_common::page_header;
+use crate::views_common::{PAGE_PAD_X, PAGE_PAD_Y, SECTION_GAP, page_header};
 use crate::widgets::*;
 
 fn age_short(ms: i64) -> String {
@@ -33,7 +33,7 @@ fn more_messages(n: usize, word: &str, cx: &mut Context<AppView>) -> Stateful<Di
         .rounded(px(5.))
         .cursor_pointer()
         .font_family(FONT_MONO)
-        .text_size(px(9.5))
+        .text_size(px(10.))
         .text_color(hx(p.cyan))
         .hover(|s| s.bg(hxa(p.cyan, 0.1)))
         .child(format!("+{} more {} · open MESSAGES →", n, word))
@@ -56,7 +56,7 @@ fn row_action(id: String, label: &'static str, color: u32) -> Stateful<Div> {
         .cursor_pointer()
         .font_family(FONT_MONO)
         .font_weight(FontWeight::SEMIBOLD)
-        .text_size(px(8.5))
+        .text_size(px(10.))
         .whitespace_nowrap()
         .border_1()
         .bg(hxa(color, 0.09))
@@ -255,8 +255,9 @@ impl AppView {
             .w_full()
             .flex()
             .flex_col()
-            .px(px(OUTER_PAD + 4.))
-            .pt(px(14.))
+            .px(px(PAGE_PAD_X))
+            .pt(px(PAGE_PAD_Y))
+            .pb(px(PAGE_PAD_Y))
             .child(page_header(
                 "FLEET",
                 "every PC, account and the Freebuff desktop app in one place: live status, last prompt, context",
@@ -264,7 +265,7 @@ impl AppView {
                 Some(header_right.into_any_element()),
             ))
             .child(kpis)
-            .child(div().h(px(12.)).flex_none())
+            .child(div().h(px(SECTION_GAP)).flex_none())
             .child(scroll)
             .into_any_element()
     }
@@ -282,18 +283,46 @@ impl AppView {
     fn fleet_prompt_card(&mut self, window: &mut Window, cx: &mut Context<Self>) -> AnyElement {
         let p = pal();
         let targets = self.message_targets();
-        let selected = self.selected_message_target(&targets).map(|t| t.target.clone());
+        let given_target = self.msg_target.clone();
+        let selected = self
+            .selected_message_target(&targets)
+            .map(|t| t.target.clone());
+        let selected_label = self
+            .selected_message_target(&targets)
+            .map(|t| t.label.clone());
+        // If the chosen chat went offline or logged out, fall back to the first
+        // available target and show that chip as selected. The selection state
+        // itself is synced by the app tick, not by render.
+        let fell_back = given_target
+            .as_deref()
+            .filter(|t| !targets.iter().any(|x| x.target == *t))
+            .is_some();
         let mut card = div()
             .flex()
             .flex_col()
             .gap_2()
             .w_full()
             .flex_none()
-            .p(px(12.))
-            .rounded(px(12.))
-            .bg(hx(p.panel))
+            .p(px(14.))
+            .rounded(px(16.))
+            .bg(linear_gradient(
+                160.,
+                linear_color_stop(hsa(p.panel, 0.98), 0.),
+                linear_color_stop(hsa(p.violet, 0.10), 1.),
+            ))
             .border_1()
-            .border_color(hx(p.border))
+            .border_color(hxa(p.violet, 0.34))
+            .child(
+                div()
+                    .w_full()
+                    .h(px(2.))
+                    .rounded(px(999.))
+                    .bg(linear_gradient(
+                        90.,
+                        linear_color_stop(hsa(p.violet, 0.95), 0.),
+                        linear_color_stop(hsa(p.cyan, 0.55), 1.),
+                    )),
+            )
             .child(
                 div()
                     .flex()
@@ -308,7 +337,7 @@ impl AppView {
             .child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.5))
+                    .text_size(px(10.))
                     .text_color(hx(p.muted))
                     .whitespace_normal()
                     .child("Pick a chat on this PC or on an online paired PC, type a prompt, and press Enter or SEND. The answer shows in MESSAGES and DECK → AGENT MESSAGE."),
@@ -319,10 +348,32 @@ impl AppView {
                     .font_family(FONT_MONO)
                     .text_size(px(10.))
                     .text_color(hx(p.amber))
-                    .child("No logged-in account or online PC can receive a prompt yet."),
+                    .whitespace_normal()
+                    .child("No logged-in account or online PC can receive a prompt yet. Sign in to a CLI account in CONFIG, or turn on SHARE ON LAN on the other PC."),
             );
             return card.into_any_element();
         }
+        if let Some(label) = &selected_label {
+            let mut line = div()
+                .flex()
+                .flex_wrap()
+                .items_center()
+                .gap_2()
+                .w_full()
+                .font_family(FONT_MONO)
+                .text_size(px(10.))
+                .text_color(hx(p.text_soft));
+            line = line.child(format!("SENDING TO: {}", label));
+            if fell_back {
+                line = line.child(pill(
+                    "PREVIOUS CHAT OFFLINE · USING THIS ONE",
+                    p.amber,
+                    0.1,
+                    p.amber,
+                ));
+            }
+            card = card.child(line);
+        }
         let mut chips = div().flex().flex_wrap().gap_1().w_full();
         for t in &targets {
             let is_sel = selected.as_deref() == Some(t.target.as_str());
@@ -344,7 +395,12 @@ impl AppView {
                     .cursor_pointer()
                     .border_1()
                     .when(is_sel, |el| {
-                        el.bg(hxa(accent, 0.16)).border_color(hxa(accent, 0.65))
+                        el.bg(linear_gradient(
+                            135.,
+                            linear_color_stop(hsa(accent, 0.28), 0.),
+                            linear_color_stop(hsa(accent, 0.10), 1.),
+                        ))
+                        .border_color(hxa(accent, 0.7))
                     })
                     .when(!is_sel, |el| {
                         el.bg(hx(p.bg_deep))
@@ -353,7 +409,7 @@ impl AppView {
                     })
                     .font_family(FONT_MONO)
                     .font_weight(FontWeight::SEMIBOLD)
-                    .text_size(px(9.5))
+                    .text_size(px(10.))
                     .text_color(hx(if is_sel { accent } else { p.muted }))
                     .child(dot(
                         if t.working {
@@ -373,12 +429,68 @@ impl AppView {
             );
         }
         card = card.child(chips);
-        let send = button_base("fleet-prompt-send", "SEND", p.violet, true).on_click(
-            cx.listener(|this, _, window, cx| this.fleet_prompt_send(window, cx)),
-        );
+        if let Some(w) = &self.msg_wait {
+            let elapsed = ((now_ms() - w.started_ms).max(0) + 500) / 1000;
+            let hide = button_base("fleet-wait-hide", "HIDE", p.muted, false)
+                .on_click(cx.listener(|this, _, _, cx| this.cancel_ui_message_wait(cx)));
+            let cancel = button_base("fleet-wait-cancel", "CANCEL", p.rose, false)
+                .on_click(cx.listener(|this, _, _, cx| this.fleet_prompt_cancel(cx)));
+            card = card.child(
+                div()
+                    .flex()
+                    .flex_col()
+                    .gap_1()
+                    .w_full()
+                    .p(px(9.))
+                    .rounded(px(9.))
+                    .bg(hxa(p.amber, 0.06))
+                    .border_1()
+                    .border_color(hxa(p.amber, 0.35))
+                    .child(
+                        div()
+                            .flex()
+                            .flex_wrap()
+                            .items_center()
+                            .gap_2()
+                            .w_full()
+                            .child(dot(p.amber, true))
+                            .child(
+                                div()
+                                    .flex_1()
+                                    .min_w(px(120.))
+                                    .font_family(FONT_MONO)
+                                    .font_weight(FontWeight::SEMIBOLD)
+                                    .text_size(px(10.))
+                                    .text_color(hx(p.amber))
+                                    .child(format!("WAITING FOR REPLY · {}s", elapsed)),
+                            )
+                            .child(cancel)
+                            .child(hide),
+                    )
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(10.))
+                            .text_color(hx(p.muted))
+                            .whitespace_normal()
+                            .child(format!("to {} · \"{}\"", w.label, w.preview)),
+                    )
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(10.))
+                            .text_color(hx(p.faint))
+                            .whitespace_normal()
+                            .child("CANCEL stops the pending message. HIDE closes this row only; a late reply still appears in MESSAGES."),
+                    ),
+            );
+        }
+        let send = button_base("fleet-prompt-send", "SEND", p.violet, true)
+            .on_click(cx.listener(|this, _, window, cx| this.fleet_prompt_send(window, cx)));
         card = card.child(
             div()
                 .flex()
+                .flex_wrap()
                 .items_center()
                 .gap_2()
                 .w_full()
@@ -424,17 +536,32 @@ impl AppView {
             .gap_2()
             .w_full()
             .flex_none()
-            .p(px(12.))
-            .rounded(px(12.))
-            .bg(hxa(accent, 0.06))
+            .p(px(14.))
+            .rounded(px(16.))
+            .bg(linear_gradient(
+                160.,
+                linear_color_stop(hsa(accent, 0.14), 0.),
+                linear_color_stop(hsa(p.panel, 0.96), 0.55),
+            ))
             .border_1()
-            .border_color(hxa(accent, 0.3))
+            .border_color(hxa(accent, 0.42))
+            .child(
+                div()
+                    .w_full()
+                    .h(px(2.))
+                    .rounded(px(999.))
+                    .bg(linear_gradient(
+                        90.,
+                        linear_color_stop(hsa(accent, 0.9), 0.),
+                        linear_color_stop(hsa(accent, 0.1), 1.),
+                    )),
+            )
             .child(section_label("PAIR A PC · PROMPTS BOTH WAYS", accent));
         if !unpaired.is_empty() {
             card = card.child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.5))
+                    .text_size(px(10.))
                     .text_color(hx(p.text_soft))
                     .whitespace_normal()
                     .child(format!(
@@ -471,7 +598,7 @@ impl AppView {
                             .flex_1()
                             .min_w(px(140.))
                             .font_family(FONT_MONO)
-                            .text_size(px(9.5))
+                            .text_size(px(10.))
                             .text_color(hx(p.muted))
                             .whitespace_normal()
                             .child(format!(
@@ -488,14 +615,44 @@ impl AppView {
         } else {
             card = card.child(
                 div().flex().w_full().child(
-                    button_base("fleet-pair-start", "SHOW PAIRING CODE (5 MIN)", p.lime, true)
-                        .on_click(cx.listener(|this, _, _, cx| this.start_pairing(cx))),
+                    button_base(
+                        "fleet-pair-start",
+                        "SHOW PAIRING CODE (5 MIN)",
+                        p.lime,
+                        true,
+                    )
+                    .on_click(cx.listener(|this, _, _, cx| this.start_pairing(cx))),
                 ),
             );
         }
-        let join = button_base("fleet-pair-join", "PAIR", p.cyan, true).on_click(
-            cx.listener(|this, _, window, cx| this.input_submit("paircode", window, cx)),
-        );
+        let pc_val = self.input_text("pairpc").trim().to_string();
+        let code_val = self.input_text("paircode").trim().to_string();
+        let valid = crate::app::pair_code_valid(&pc_val, &code_val);
+        let join: AnyElement = if valid {
+            button_base("fleet-pair-join", "PAIR", p.cyan, true)
+                .on_click(
+                    cx.listener(|this, _, window, cx| this.input_submit("paircode", window, cx)),
+                )
+                .into_any_element()
+        } else {
+            div()
+                .id("fleet-pair-join")
+                .flex()
+                .items_center()
+                .justify_center()
+                .h(px(28.))
+                .px(px(12.))
+                .rounded(px(7.))
+                .border_1()
+                .bg(hxa(p.muted, 0.06))
+                .border_color(hx(p.border))
+                .font_family(FONT_MONO)
+                .font_weight(FontWeight::SEMIBOLD)
+                .text_size(px(11.))
+                .text_color(hx(p.faint))
+                .child("PAIR")
+                .into_any_element()
+        };
         card = card.child(
             div()
                 .flex()
@@ -517,6 +674,23 @@ impl AppView {
                 )))
                 .child(join),
         );
+        if !valid {
+            let hint = if pc_val.is_empty() {
+                "Enter the other PC's name to enable PAIR."
+            } else if code_val.is_empty() {
+                "Enter the 6-digit code shown on the other PC to enable PAIR."
+            } else {
+                "The pairing code must be exactly 6 digits."
+            };
+            card = card.child(
+                div()
+                    .font_family(FONT_MONO)
+                    .text_size(px(10.))
+                    .text_color(hx(p.amber))
+                    .whitespace_normal()
+                    .child(hint),
+            );
+        }
         card.into_any_element()
     }
 
@@ -533,16 +707,24 @@ impl AppView {
         };
         let mut row = div()
             .flex()
+            .flex_wrap()
             .items_center()
             .gap_3()
             .w_full()
             .flex_none()
-            .px(px(12.))
-            .py(px(9.))
-            .rounded(px(10.))
-            .bg(hxa(accent, if sharing && !failed { 0.07 } else { 0.06 }))
+            .px(px(14.))
+            .py(px(11.))
+            .rounded(px(14.))
+            .bg(linear_gradient(
+                120.,
+                linear_color_stop(
+                    hsa(accent, if sharing && !failed { 0.14 } else { 0.10 }),
+                    0.,
+                ),
+                linear_color_stop(hsa(p.panel, 0.92), 1.),
+            ))
             .border_1()
-            .border_color(hxa(accent, if sharing && !failed { 0.3 } else { 0.28 }));
+            .border_color(hxa(accent, if sharing && !failed { 0.42 } else { 0.34 }));
         if failed {
             let err = self.fleet_error.clone().unwrap_or_default();
             row = row
@@ -632,8 +814,10 @@ impl AppView {
                 .child(
                     div()
                         .flex_1()
+                        .min_w_0()
                         .text_size(px(11.5))
                         .text_color(hx(p.text_soft))
+                        .whitespace_normal()
                         .child("Fleet sharing is off. Other PCs cannot see this PC until you share its fleet address on the LAN."),
                 )
                 .child(
@@ -644,7 +828,68 @@ impl AppView {
                     ),
                 );
         }
-        row.into_any_element()
+        let status_line: Option<AnyElement> = if sharing && !failed {
+            let paired = peers::load_peers();
+            let unpaired_online = self
+                .peer_states
+                .iter()
+                .filter(|s| s.ok)
+                .filter_map(|s| s.snapshot.as_ref())
+                .map(|m| {
+                    if m.machine_name.trim().is_empty() {
+                        m.hostname.clone()
+                    } else {
+                        m.machine_name.clone()
+                    }
+                })
+                .filter(|n| peers::find_peer(&paired, n).is_none())
+                .count();
+            let auto_txt = if !self.settings.auto_pair {
+                "AUTO-PAIR is off: pair with a 6-digit code in PAIR A PC below.".to_string()
+            } else if let Some(last) = self.auto_pair_line() {
+                last
+            } else if unpaired_online > 0 {
+                format!(
+                    "Auto-pair: waiting for {} online PC{} to finish pairing (if it stays here, allow the LAN ports in both firewalls).",
+                    unpaired_online,
+                    if unpaired_online == 1 { "" } else { "s" }
+                )
+            } else {
+                "Auto-pair: no online unpaired PC yet.".to_string()
+            };
+            let ports = format!(
+                "LAN ports to allow: TCP {} (fleet) and UDP 8790 (discovery).",
+                self.settings.fleet_port
+            );
+            Some(
+                div()
+                    .flex()
+                    .flex_wrap()
+                    .items_center()
+                    .gap_2()
+                    .w_full()
+                    .px(px(2.))
+                    .font_family(FONT_MONO)
+                    .text_size(px(10.))
+                    .text_color(hx(p.muted))
+                    .child(auto_txt)
+                    .child(ports)
+                    .into_any_element(),
+            )
+        } else {
+            None
+        };
+        let mut outer = div()
+            .flex()
+            .flex_col()
+            .gap_1()
+            .w_full()
+            .flex_none()
+            .child(row);
+        if let Some(line) = status_line {
+            outer = outer.child(line);
+        }
+        outer.into_any_element()
     }
 
     /// Approval strip for remote actions (item 27): each row waits for APPROVE
@@ -725,7 +970,7 @@ impl AppView {
             card = card.child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.5))
+                    .text_size(px(10.))
                     .text_color(hx(p.muted))
                     .whitespace_normal()
                     .child("Paired PCs with trust CONTROL can ask this PC to start, restart, or stop an account. With approval on, nothing runs before APPROVE."),
@@ -825,13 +1070,14 @@ impl AppView {
             let current = peer.trust;
             let mut row = div()
                 .flex()
+                .flex_wrap()
                 .items_center()
                 .gap_2()
                 .w_full()
                 .child(
                     div()
                         .flex_1()
-                        .min_w_0()
+                        .min_w(px(90.))
                         .font_family(FONT_MONO)
                         .font_weight(FontWeight::SEMIBOLD)
                         .text_size(px(10.5))
@@ -1032,7 +1278,7 @@ impl AppView {
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.))
+                            .text_size(px(10.))
                             .text_color(hx(p.faint))
                             .child(format!("#{}", r.id)),
                     )
@@ -1053,7 +1299,7 @@ impl AppView {
                         .w_full()
                         .min_w_0()
                         .font_family(FONT_MONO)
-                        .text_size(px(9.5))
+                        .text_size(px(10.))
                         .text_color(hx(p.muted))
                         .truncate()
                         .child(format!("was: \"{}\"", one_line(&r.preview, 88))),
@@ -1073,6 +1319,7 @@ impl AppView {
 
         let header = div()
             .flex()
+            .flex_wrap()
             .items_center()
             .gap_2()
             .w_full()
@@ -1084,7 +1331,7 @@ impl AppView {
                     .flex_1()
                     .min_w_0()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.5))
+                    .text_size(px(10.))
                     .text_color(hx(p.muted))
                     .truncate()
                     .child("waiting for a reply, dropped messages, and recent replies saved to messages.json"),
@@ -1116,7 +1363,7 @@ impl AppView {
                     .font_family(FONT_MONO)
                     .text_size(px(10.5))
                     .text_color(hx(p.muted))
-                    .child("No agent messages yet. Messages sent from the INSPECT box or buffdeck-msg show here."),
+                    .child("No agent messages yet. Send one from DECK → AGENT MESSAGE, or let Buffy talk to other accounts."),
             );
         }
 
@@ -1169,16 +1416,32 @@ impl AppView {
             .gap_2()
             .w_full()
             .flex_none()
-            .p(px(12.))
-            .rounded(px(12.))
-            .bg(hxa(p.panel, 0.7))
+            .p(px(14.))
+            .rounded(px(16.))
+            .bg(linear_gradient(
+                165.,
+                linear_color_stop(hsa(p.panel, 0.96), 0.),
+                linear_color_stop(
+                    hsa(
+                        if !dropped.is_empty() {
+                            p.rose
+                        } else if !pending.is_empty() {
+                            p.amber
+                        } else {
+                            p.cyan
+                        },
+                        0.08,
+                    ),
+                    1.,
+                ),
+            ))
             .border_1()
             .border_color(if !dropped.is_empty() {
-                hxa(p.rose, 0.35)
+                hxa(p.rose, 0.42)
             } else if !pending.is_empty() {
-                hxa(p.amber, 0.35)
+                hxa(p.amber, 0.42)
             } else {
-                hx(p.border)
+                hxa(p.cyan, 0.26)
             })
             .child(header)
             .child(body)
@@ -1251,7 +1514,7 @@ impl AppView {
             .child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.5))
+                    .text_size(px(10.))
                     .text_color(hx(p.faint))
                     .child("retrying every 2s"),
             )
@@ -1349,7 +1612,7 @@ impl AppView {
                                 el.child(
                                     div()
                                         .font_family(FONT_MONO)
-                                        .text_size(px(9.5))
+                                        .text_size(px(10.))
                                         .text_color(hx(p.muted))
                                         .truncate()
                                         .child(d.email.clone()),
@@ -1376,7 +1639,7 @@ impl AppView {
                                     el.child(
                                         div()
                                             .font_family(FONT_MONO)
-                                            .text_size(px(9.5))
+                                            .text_size(px(10.))
                                             .text_color(hx(p.muted))
                                             .truncate()
                                             .child(format!("· {}", meta.join(" · "))),
@@ -1387,7 +1650,7 @@ impl AppView {
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.))
+                            .text_size(px(10.))
                             .text_color(hx(p.faint))
                             .child(format!(
                                 "{} project{} · {} chat{} · {} today · updated {}",
@@ -1426,6 +1689,7 @@ impl AppView {
 
         let mut header = div()
             .flex()
+            .flex_wrap()
             .items_center()
             .gap_3()
             .w_full()
@@ -1486,7 +1750,7 @@ impl AppView {
                             .items_center()
                             .gap_2()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.5))
+                            .text_size(px(10.))
                             .text_color(hx(p.muted))
                             .child(if let Some(a) = addr {
                                 format!("{} · host {}", a, snap.hostname)
@@ -1528,7 +1792,7 @@ impl AppView {
                     .items_center()
                     .gap_1()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.))
+                    .text_size(px(10.))
                     .text_color(hx(p.faint))
                     .child(format!(
                         "polled {}s ago",
@@ -1593,15 +1857,22 @@ impl AppView {
                         .flex_col()
                         .gap_2()
                         .flex_1()
-                        .min_w(px(330.))
-                        .p(px(12.))
-                        .rounded(px(11.))
-                        .bg(hx(p.bg_deep))
+                        .min_w(px(260.))
+                        .p(px(13.))
+                        .rounded(px(14.))
+                        .bg(linear_gradient(
+                            160.,
+                            linear_color_stop(hsa(p.bg_deep, 0.98), 0.),
+                            linear_color_stop(
+                                hsa(if acc_working { p.lime } else { acc_accent }, 0.10),
+                                1.,
+                            ),
+                        ))
                         .border_1()
                         .border_color(if acc_working {
-                            hxa(p.lime, 0.45)
+                            hxa(p.lime, 0.55)
                         } else {
-                            hx(p.border)
+                            hxa(acc_accent, 0.28)
                         })
                         .when(!ok || stale, |el| el.opacity(0.82));
 
@@ -1637,7 +1908,7 @@ impl AppView {
                                             .child(
                                                 div()
                                                     .font_family(FONT_MONO)
-                                                    .text_size(px(8.5))
+                                                    .text_size(px(10.))
                                                     .text_color(hx(p.faint))
                                                     .child(format!("A{}", slot + 1)),
                                             ),
@@ -1645,7 +1916,7 @@ impl AppView {
                                     .child(
                                         div()
                                             .font_family(FONT_MONO)
-                                            .text_size(px(9.5))
+                                            .text_size(px(10.))
                                             .text_color(hx(p.muted))
                                             .truncate()
                                             .child(acc.email.clone().unwrap_or_else(|| {
@@ -1657,7 +1928,13 @@ impl AppView {
                                             })),
                                     ),
                             )
-                            .child(pill(status_text, acc_color, 0.1, acc_color)),
+                            .child(pill(status_text, acc_color, 0.1, acc_color))
+                            .when(is_local, |el| {
+                                let n = self.mail_unread.get(slot).copied().unwrap_or(0);
+                                el.when(n > 0, |el| {
+                                    el.child(pill(format!("{} MAIL", n), p.amber, 0.1, p.amber))
+                                })
+                            }),
                     );
 
                     // project + model
@@ -1737,7 +2014,7 @@ impl AppView {
                                     .child(
                                         div()
                                             .font_family(FONT_MONO)
-                                            .text_size(px(9.))
+                                            .text_size(px(10.))
                                             .text_color(hx(p.faint))
                                             .child(prompt_time.map(fmt_ago).unwrap_or_default()),
                                     ),
@@ -1792,7 +2069,7 @@ impl AppView {
                                             .flex_1()
                                             .min_w_0()
                                             .font_family(FONT_MONO)
-                                            .text_size(px(9.5))
+                                            .text_size(px(10.))
                                             .text_color(hx(p.text_soft))
                                             .truncate()
                                             .child(if a.is_sub {
@@ -1804,7 +2081,7 @@ impl AppView {
                                     .child(
                                         div()
                                             .font_family(FONT_MONO)
-                                            .text_size(px(9.))
+                                            .text_size(px(10.))
                                             .text_color(hx(ag_color))
                                             .child(format!(
                                                 "{} · {} steps",
@@ -1930,21 +2207,94 @@ impl AppView {
             .gap_3()
             .w_full()
             .flex_none()
-            .p(px(14.))
-            .rounded(px(14.))
-            .bg(hx(p.panel))
+            .p(px(16.))
+            .rounded(px(18.))
+            .bg(linear_gradient(
+                165.,
+                linear_color_stop(hsa(p.panel, 0.98), 0.),
+                linear_color_stop(
+                    hsa(
+                        if stale {
+                            p.rose
+                        } else if is_local {
+                            p.cyan
+                        } else {
+                            p.violet
+                        },
+                        0.09,
+                    ),
+                    1.,
+                ),
+            ))
             .border_1()
             .border_color(if busy {
-                hxa(p.lime, 0.42)
+                hxa(p.lime, 0.48)
             } else if stale {
-                hxa(p.rose, 0.35)
+                hxa(p.rose, 0.4)
             } else if is_local {
-                hxa(p.cyan, 0.3)
+                hxa(p.cyan, 0.36)
             } else {
-                hxa(p.violet, 0.3)
+                hxa(p.violet, 0.36)
             })
+            .child(
+                div()
+                    .w_full()
+                    .h(px(2.))
+                    .rounded(px(999.))
+                    .bg(linear_gradient(
+                        90.,
+                        linear_color_stop(
+                            hsa(if busy { p.lime } else { accent }, 0.85), 0.,
+                        ),
+                        linear_color_stop(hsa(accent, 0.05), 1.),
+                    )),
+            )
             .child(header)
             .child(accounts_row)
+            .when(is_local && live == 0, |el| {
+                el.child(
+                    div()
+                        .flex()
+                        .items_center()
+                        .gap_2()
+                        .w_full()
+                        .px(px(10.))
+                        .py(px(7.))
+                        .rounded(px(10.))
+                        .bg(hxa(p.cyan, 0.05))
+                        .child(icon(IconName::Sparkles, p.cyan, 12.))
+                        .child(
+                            div()
+                                .font_family(FONT_MONO)
+                                .text_size(px(10.))
+                                .text_color(hx(p.text_soft))
+                                .whitespace_normal()
+                                .child("Everything is resting. Start any account below and Buffy routes each task to the least busy one."),
+                        ),
+                )
+            })
+            .when(is_local, |el| {
+                let total: usize = self.mail_unread.iter().sum();
+                el.when(total > 0, |el| {
+                    el.child(
+                        div()
+                            .flex()
+                            .flex_wrap()
+                            .items_center()
+                            .gap_2()
+                            .w_full()
+                            .font_family(FONT_MONO)
+                            .text_size(px(10.))
+                            .text_color(hx(p.amber))
+                            .child(format!("{} unread mail for local accounts", total))
+                            .child(
+                                div()
+                                    .text_color(hx(p.muted))
+                                    .child("They wait for you — no tokens are spent."),
+                            ),
+                    )
+                })
+            })
             .when_some(snap.desktop.as_ref(), |el, d| {
                 el.child(Self::desktop_strip(d, ok && !stale))
             })
@@ -1955,7 +2305,7 @@ impl AppView {
                     .gap_3()
                     .w_full()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.))
+                    .text_size(px(10.))
                     .text_color(hx(p.faint))
                     .child(format!("TODAY {} tokens", fmt_k(snap.total_today_tokens)))
                     .child(format!("· {} tool calls", snap.total_today_tools))
diff --git a/src/views_history.rs b/src/views_history.rs
index f43b979..9fbbadf 100644
--- a/src/views_history.rs
+++ b/src/views_history.rs
@@ -2,15 +2,15 @@ use gpui_kit::assets::IconName;
 use gpui_kit::prelude::FluentBuilder as _;
 use gpui_kit::*;
 
-use crate::app::{AppView, OUTER_PAD};
+use crate::app::AppView;
 use crate::charts::{hbar_rows, sparkline};
 use crate::config::account_tabs;
 use crate::history::ChatSummary;
 use crate::history_meta;
 use crate::stats::shorten_path;
-use crate::theme::{accent_for_slot, hx, hxa, pal};
+use crate::theme::{accent_for_slot, hsa, hx, hxa, pal};
 use crate::util::*;
-use crate::views_common::page_header;
+use crate::views_common::{PAGE_PAD_X, PAGE_PAD_Y, page_header};
 use crate::widgets::*;
 
 impl AppView {
@@ -73,8 +73,16 @@ impl AppView {
         self.history_ui.account = None;
         self.history_ui.range = "all".into();
         self.history_ui.show_current = true;
+        let indexed = self.chats.iter().any(|c| c.key() == key);
         self.history_selected = Some(key);
-        self.toast("Found the open chat at the top of History.", pal().cyan);
+        if indexed {
+            self.toast("Found the open chat at the top of History.", pal().cyan);
+        } else {
+            self.toast(
+                "Open chat is not indexed yet. It shows here after the next scan or one prompt.",
+                pal().amber,
+            );
+        }
         cx.notify();
     }
 
@@ -106,6 +114,7 @@ impl AppView {
             cutoff,
             &meta,
         );
+        let mut current_hint: Option<&'static str> = None;
         if self.history_ui.show_current {
             let mut live_keys: Vec<String> = Vec::new();
             let active_tab = self.active_tab_idx();
@@ -126,6 +135,8 @@ impl AppView {
             }
             if !live_keys.is_empty() {
                 filtered = current_first(filtered, &live_keys);
+                current_hint =
+                    current_chat_hint(live_keys.first().map(|s| s.as_str()), &self.chats);
             }
         }
         let answer_hits: std::collections::HashMap<String, String> = if query.is_empty() {
@@ -154,13 +165,19 @@ impl AppView {
             }
         }
 
+        let compact = f32::from(window.viewport_size().width) < 780.0;
         let mut left = div()
-            .w(px(410.))
+            .w(relative(0.42))
+            .min_w(px(260.))
+            .max_w(px(410.))
             .flex_none()
             .h_full()
             .flex()
             .flex_col()
-            .gap_2();
+            .gap_2()
+            .when(compact, |el| {
+                el.w_full().max_w(px(9999.)).h(relative(0.42))
+            });
 
         // Search + filter row.
         left = left.child(
@@ -170,15 +187,21 @@ impl AppView {
                 .gap_2()
                 .w_full()
                 .flex_none()
-                .child(div().flex_1().min_w_0().child(self.input_box(
-                    "search",
-                    "Search prompts, answers, titles, folders, tools…",
-                    window,
-                    cx,
-                )))
+                .child(
+                    div().flex_1().min_w_0().w_full().overflow_hidden().child(
+                        self.input_box(
+                            "search",
+                            "Search prompts, answers, titles, folders, tools…",
+                            window,
+                            cx,
+                        )
+                        .w_full(),
+                    ),
+                )
                 .child(
                     div()
                         .id("history-tools-only")
+                        .flex_none()
                         .h(px(30.))
                         .px(px(9.))
                         .rounded(px(8.))
@@ -211,30 +234,53 @@ impl AppView {
                             div()
                                 .font_family(FONT_MONO)
                                 .font_weight(FontWeight::SEMIBOLD)
-                                .text_size(px(9.5))
+                                .text_size(px(10.))
                                 .child("TOOLS"),
                         ),
                 ),
         );
 
         // FIND CURRENT CHAT: select the open chat and move open chats to the top.
-        let mut find_row = div().flex().items_center().gap_2().w_full().flex_none().child(
-            button_base("history-find-current", "FIND CURRENT CHAT", p.cyan, true).on_click(
-                cx.listener(|this, _, _, cx| this.history_find_current(cx)),
-            ),
-        );
+        let mut find_row = div()
+            .flex()
+            .flex_wrap()
+            .items_center()
+            .gap_2()
+            .w_full()
+            .flex_none()
+            .child(
+                button_base("history-find-current", "FIND CURRENT CHAT", p.cyan, true)
+                    .on_click(cx.listener(|this, _, _, cx| this.history_find_current(cx))),
+            );
         if self.history_ui.show_current {
             find_row = find_row.child(
-                button_base("history-show-all", "SHOW ALL", p.muted, false).on_click(
-                    cx.listener(|this, _, _, cx| {
+                button_base("history-show-all", "SHOW ALL", p.muted, false).on_click(cx.listener(
+                    |this, _, _, cx| {
                         this.history_ui.show_current = false;
                         cx.notify();
-                    }),
-                ),
+                    },
+                )),
             );
             find_row = find_row.child(pill("OPEN CHATS FIRST", p.lime, 0.1, p.lime));
         }
         left = left.child(find_row);
+        if let Some(hint) = current_hint {
+            left = left.child(
+                div()
+                    .w_full()
+                    .flex_none()
+                    .rounded(px(8.))
+                    .bg(hxa(p.amber, 0.1))
+                    .border_1()
+                    .border_color(hxa(p.amber, 0.4))
+                    .px(px(10.))
+                    .py(px(6.))
+                    .font_family(FONT_MONO)
+                    .text_size(px(10.))
+                    .text_color(hx(p.amber))
+                    .child(hint),
+            );
+        }
 
         // Account / kind chips (CLI accounts and the desktop app) and date range.
         let chip_btn = |id: String, label: String, active: bool, color: u32| -> Stateful<Div> {
@@ -262,7 +308,7 @@ impl AppView {
                     div()
                         .font_family(FONT_MONO)
                         .font_weight(FontWeight::SEMIBOLD)
-                        .text_size(px(9.))
+                        .text_size(px(10.))
                         .whitespace_nowrap()
                         .child(label),
                 )
@@ -471,17 +517,23 @@ impl AppView {
                 .flex_none()
                 .flex()
                 .gap_2()
-                .p(px(10.))
-                .rounded(px(11.))
+                .p(px(11.))
+                .rounded(px(12.))
                 .cursor_pointer()
-                .bg(if is_sel {
-                    hxa(accent, 0.1)
-                } else {
-                    hx(p.panel)
-                })
+                .bg(linear_gradient(
+                    135.,
+                    linear_color_stop(
+                        hsa(
+                            if is_sel { accent } else { p.panel },
+                            if is_sel { 0.2 } else { 1.0 },
+                        ),
+                        0.,
+                    ),
+                    linear_color_stop(hsa(p.panel, 1.0), 1.),
+                ))
                 .border_1()
                 .border_color(if is_sel {
-                    hxa(accent, 0.55)
+                    hxa(accent, 0.7)
                 } else {
                     hx(p.border)
                 })
@@ -495,10 +547,17 @@ impl AppView {
                 }))
                 .child(
                     div()
-                        .w(px(3.))
+                        .w(px(if is_sel { 4. } else { 3. }))
                         .flex_none()
                         .rounded(px(999.))
-                        .bg(hx(if is_sel { accent } else { p.border })),
+                        .bg(linear_gradient(
+                            180.,
+                            linear_color_stop(hsa(if is_sel { accent } else { p.border }, 1.0), 0.),
+                            linear_color_stop(
+                                hsa(if is_sel { p.violet } else { p.border }, 1.0),
+                                1.,
+                            ),
+                        )),
                 )
                 .child(
                     div()
@@ -543,7 +602,7 @@ impl AppView {
                             el.child(
                                 div()
                                     .font_family(FONT_MONO)
-                                    .text_size(px(9.5))
+                                    .text_size(px(10.))
                                     .text_color(hx(p.cyan))
                                     .truncate()
                                     .child(format!("answer: {}", answer_hit)),
@@ -560,7 +619,7 @@ impl AppView {
                             el.child(
                                 div()
                                     .font_family(FONT_MONO)
-                                    .text_size(px(9.5))
+                                    .text_size(px(10.))
                                     .text_color(hx(p.amber))
                                     .truncate()
                                     .child(line),
@@ -573,7 +632,7 @@ impl AppView {
                                 .gap_2()
                                 .w_full()
                                 .font_family(FONT_MONO)
-                                .text_size(px(9.))
+                                .text_size(px(10.))
                                 .text_color(hx(p.muted))
                                 .child(dot(accent, false))
                                 .child(format!("{} · {}", profile_name, project))
@@ -614,14 +673,67 @@ impl AppView {
                     .flex_1()
                     .min_w_0()
                     .h_full()
-                    .rounded(px(14.))
-                    .bg(hx(p.panel))
+                    .rounded(px(16.))
+                    .bg(linear_gradient(
+                        160.,
+                        linear_color_stop(hsa(p.panel, 1.0), 0.),
+                        linear_color_stop(hsa(p.card, 1.0), 1.),
+                    ))
                     .border_1()
-                    .border_color(hx(p.border))
+                    .border_color(hxa(p.amber, 0.22))
                     .flex()
+                    .flex_col()
                     .items_center()
                     .justify_center()
-                    .child(empty_state(title, sub, p.muted))
+                    .p(px(24.))
+                    .child(
+                        div()
+                            .flex()
+                            .flex_col()
+                            .items_center()
+                            .gap_3()
+                            .w_full()
+                            .max_w(px(360.))
+                            .min_w_0()
+                            .child(
+                                div()
+                                    .flex()
+                                    .items_center()
+                                    .justify_center()
+                                    .flex_none()
+                                    .size(px(40.))
+                                    .rounded(px(999.))
+                                    .border_1()
+                                    .border_color(hxa(p.amber, 0.55))
+                                    .bg(hxa(p.amber, 0.10))
+                                    .child(
+                                        div()
+                                            .w(px(4.))
+                                            .h(px(16.))
+                                            .rounded(px(999.))
+                                            .bg(accent_gradient(p.amber)),
+                                    ),
+                            )
+                            .child(
+                                div()
+                                    .font_family(FONT_MONO)
+                                    .font_weight(FontWeight::BOLD)
+                                    .text_size(px(13.))
+                                    .text_color(hx(p.amber))
+                                    .text_center()
+                                    .child(title.to_string()),
+                            )
+                            .child(
+                                div()
+                                    .w_full()
+                                    .min_w_0()
+                                    .text_size(px(12.))
+                                    .text_color(hx(p.text_soft))
+                                    .text_center()
+                                    .whitespace_normal()
+                                    .child(sub.to_string()),
+                            ),
+                    )
                     .into_any_element()
             }
         };
@@ -632,8 +744,8 @@ impl AppView {
             .w_full()
             .flex()
             .flex_col()
-            .px(px(OUTER_PAD + 4.))
-            .pt(px(14.))
+            .px(px(PAGE_PAD_X))
+            .pt(px(PAGE_PAD_Y))
             .child(page_header(
                 "HISTORY",
                 "every chat from every account and the Freebuff desktop app · search prompts and answers · pins, notes, export",
@@ -653,13 +765,56 @@ impl AppView {
             .child(
                 div()
                     .flex()
-                    .gap_3()
                     .flex_1()
                     .min_h_0()
                     .w_full()
-                    .pb(px(OUTER_PAD))
-                    .child(left)
-                    .child(detail),
+                    .pb(px(PAGE_PAD_Y))
+                    .child(if self.chats.is_empty() && !self.scanning {
+                        // One calm empty state instead of an empty list next to
+                        // an empty detail pane.
+                        div()
+                            .flex()
+                            .flex_1()
+                            .min_h_0()
+                            .w_full()
+                            .h_full()
+                            .rounded(px(16.))
+                            .bg(linear_gradient(
+                                160.,
+                                linear_color_stop(hsa(p.panel, 1.0), 0.),
+                                linear_color_stop(hsa(p.card, 1.0), 1.),
+                            ))
+                            .border_1()
+                            .border_color(hxa(p.amber, 0.22))
+                            .flex()
+                            .items_center()
+                            .justify_center()
+                            .child(empty_state(
+                                "NO CHATS YET",
+                                "Start a chat in a terminal tab, or open Freebuff Desktop. Your conversations show up here.",
+                                p.amber,
+                            ))
+                            .into_any_element()
+                    } else {
+                        div()
+                            .flex()
+                            .when(compact, |el| el.flex_col())
+                            .gap_3()
+                            .flex_1()
+                            .min_h_0()
+                            .w_full()
+                            .child(left)
+                            .child(
+                                div()
+                                    .flex()
+                                    .flex_1()
+                                    .min_w_0()
+                                    .min_h_0()
+                                    .when(compact, |el| el.w_full())
+                                    .child(detail),
+                            )
+                            .into_any_element()
+                    }),
             )
             .into_any_element()
     }
@@ -824,7 +979,7 @@ impl AppView {
                         .child(
                             div()
                                 .font_family(FONT_MONO)
-                                .text_size(px(9.5))
+                                .text_size(px(10.))
                                 .text_color(hx(p.faint))
                                 .child(format!(
                                     "id {} · {}",
@@ -946,7 +1101,7 @@ impl AppView {
                             .child(
                                 div()
                                     .font_family(FONT_MONO)
-                                    .text_size(px(9.5))
+                                    .text_size(px(10.))
                                     .text_color(hx(p.cyan))
                                     .child(format!(
                                         "{} → {} · peak {}",
@@ -1060,7 +1215,7 @@ impl AppView {
                                             el.child(
                                                 div()
                                                     .font_family(FONT_MONO)
-                                                    .text_size(px(9.))
+                                                    .text_size(px(10.))
                                                     .text_color(hx(p.faint))
                                                     .child(when),
                                             )
@@ -1151,7 +1306,7 @@ impl AppView {
                                     el.child(
                                         div()
                                             .font_family(FONT_MONO)
-                                            .text_size(px(9.5))
+                                            .text_size(px(10.))
                                             .text_color(hx(p.muted))
                                             .truncate()
                                             .child(one_line(
@@ -1168,7 +1323,7 @@ impl AppView {
                         .child(
                             div()
                                 .font_family(FONT_MONO)
-                                .text_size(px(9.5))
+                                .text_size(px(10.))
                                 .text_color(hx(p.text_soft))
                                 .child(format!(
                                     "{} steps · {} tools · {} · {}",
@@ -1261,7 +1416,7 @@ impl AppView {
                             div()
                                 .w(px(26.))
                                 .font_family(FONT_MONO)
-                                .text_size(px(9.5))
+                                .text_size(px(10.))
                                 .text_color(hx(p.faint))
                                 .child(format!("#{}", i + 1)),
                         )
@@ -1269,7 +1424,7 @@ impl AppView {
                             div()
                                 .font_family(FONT_MONO)
                                 .font_weight(FontWeight::SEMIBOLD)
-                                .text_size(px(9.5))
+                                .text_size(px(10.))
                                 .text_color(hx(if st.running { p.lime } else { p.cyan }))
                                 .child(if st.template.is_empty() {
                                     "agent".to_string()
@@ -1282,7 +1437,7 @@ impl AppView {
                                 .flex_1()
                                 .min_w_0()
                                 .font_family(FONT_MONO)
-                                .text_size(px(9.))
+                                .text_size(px(10.))
                                 .text_color(hx(p.muted))
                                 .truncate()
                                 .child(tools_s),
@@ -1290,7 +1445,7 @@ impl AppView {
                         .child(
                             div()
                                 .font_family(FONT_MONO)
-                                .text_size(px(9.))
+                                .text_size(px(10.))
                                 .text_color(hx(row_color))
                                 .child(format!(
                                     "{} · {}",
@@ -1317,8 +1472,12 @@ impl AppView {
             .h_full()
             .overflow_y_scroll()
             .p(px(16.))
-            .rounded(px(14.))
-            .bg(hx(p.panel))
+            .rounded(px(16.))
+            .bg(linear_gradient(
+                160.,
+                linear_color_stop(hsa(p.panel, 1.0), 0.),
+                linear_color_stop(hsa(p.card, 1.0), 1.),
+            ))
             .border_1()
             .border_color(hxa(accent, 0.35))
             .child(col)
@@ -1455,7 +1614,7 @@ impl AppView {
                         .child(
                             div()
                                 .font_family(FONT_MONO)
-                                .text_size(px(9.5))
+                                .text_size(px(10.))
                                 .text_color(hx(p.faint))
                                 .truncate()
                                 .child(if d.project_path.is_empty() {
@@ -1626,8 +1785,12 @@ impl AppView {
             .h_full()
             .overflow_y_scroll()
             .p(px(16.))
-            .rounded(px(14.))
-            .bg(hx(p.panel))
+            .rounded(px(16.))
+            .bg(linear_gradient(
+                160.,
+                linear_color_stop(hsa(p.panel, 1.0), 0.),
+                linear_color_stop(hsa(p.card, 1.0), 1.),
+            ))
             .border_1()
             .border_color(hxa(accent, 0.35))
             .child(col)
@@ -1804,7 +1967,7 @@ impl AppView {
             tag_row = tag_row.child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.))
+                    .text_size(px(10.))
                     .text_color(hx(p.faint))
                     .child("no tags"),
             );
@@ -1845,7 +2008,7 @@ impl AppView {
                         div()
                             .font_family(FONT_MONO)
                             .font_weight(FontWeight::SEMIBOLD)
-                            .text_size(px(9.))
+                            .text_size(px(10.))
                             .text_color(hx(p.violet))
                             .child(tag_s.clone()),
                     )
@@ -1916,7 +2079,7 @@ impl AppView {
             .child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.))
+                    .text_size(px(10.))
                     .text_color(hx(p.faint))
                     .whitespace_normal()
                     .child("Pinned chats sort first and show on DECK. Tags and notes are saved in history_meta.json. EXPORT MD writes the chat as Markdown and copies it."),
@@ -2034,6 +2197,23 @@ pub fn current_first(chats: Vec<ChatSummary>, keys: &[String]) -> Vec<ChatSummar
     open
 }
 
+/// Short hint for FIND CURRENT CHAT when the open chat is not in the indexed
+/// chat list yet (a freshly started chat, or the scan has not finished).
+pub fn current_chat_hint(active_key: Option<&str>, chats: &[ChatSummary]) -> Option<&'static str> {
+    let key = active_key?;
+    if chats.is_empty() {
+        return Some(
+            "SCANNING OR NO INDEXED CHATS YET. The open chat appears here after the scan finishes.",
+        );
+    }
+    if !chats.iter().any(|c| c.key() == key) {
+        return Some(
+            "OPEN CHAT IS NOT INDEXED YET. Send one prompt or wait for the next scan; it will sort to the top.",
+        );
+    }
+    None
+}
+
 /// History filters, notes, pins, and export state (item 14).
 #[derive(Default)]
 pub struct HistoryUi {
@@ -2049,7 +2229,10 @@ pub struct HistoryUi {
 
 #[cfg(test)]
 mod tests {
-    use super::{ChatSummary, filter_chats, history_meta, pinned_chats_with, start_of_today_ms};
+    use super::{
+        ChatSummary, current_chat_hint, current_first, filter_chats, history_meta,
+        pinned_chats_with, start_of_today_ms,
+    };
     use crate::util::now_ms;
     use std::path::PathBuf;
 
@@ -2167,6 +2350,39 @@ mod tests {
         assert_eq!(meta.note(&chats[2].key()), "remember this");
     }
 
+    #[test]
+    fn current_first_moves_open_chats_to_front_and_keeps_order() {
+        let chats = vec![
+            chat("a", 0, 30_000, 0, vec!["q"], vec![]),
+            chat("b", 0, 20_000, 0, vec!["q"], vec![]),
+            chat("c", 0, 10_000, 0, vec!["q"], vec![]),
+        ];
+        let keys = vec![chats[2].key(), chats[0].key()];
+        let ordered = current_first(chats.clone(), &keys);
+        let ids: Vec<&str> = ordered.iter().map(|c| c.chat_id.as_str()).collect();
+        assert_eq!(ids, vec!["a", "c", "b"]);
+        // No open keys: order is unchanged.
+        let same = current_first(chats, &[]);
+        let ids: Vec<&str> = same.iter().map(|c| c.chat_id.as_str()).collect();
+        assert_eq!(ids, vec!["a", "b", "c"]);
+    }
+
+    #[test]
+    fn current_chat_hint_covers_missing_and_unindexed_chats() {
+        let chats = vec![chat("a", 0, 1, 0, vec!["q"], vec![])];
+        let key_a = chats[0].key();
+        // No open chat: no hint.
+        assert!(current_chat_hint(None, &chats).is_none());
+        // Open chat is indexed: no hint.
+        assert!(current_chat_hint(Some(&key_a), &chats).is_none());
+        // Open chat is not indexed yet: amber hint.
+        let hint = current_chat_hint(Some("/chats/new"), &chats).unwrap();
+        assert!(hint.contains("NOT INDEXED YET"), "{}", hint);
+        // No indexed chats at all: scanning hint.
+        let hint = current_chat_hint(Some("/chats/new"), &[]).unwrap();
+        assert!(hint.contains("SCANNING"), "{}", hint);
+    }
+
     #[test]
     fn today_cutoff_is_inside_the_current_day() {
         let start = start_of_today_ms();
diff --git a/src/views_messages.rs b/src/views_messages.rs
index 3d24daa..293ef3e 100644
--- a/src/views_messages.rs
+++ b/src/views_messages.rs
@@ -2,13 +2,13 @@ use gpui_kit::assets::IconName;
 use gpui_kit::prelude::FluentBuilder as _;
 use gpui_kit::*;
 
-use crate::app::{AppView, OUTER_PAD};
+use crate::app::AppView;
 use crate::config;
 use crate::control::ThreadRow;
-use crate::theme::{hx, hxa, pal};
+use crate::theme::{hsa, hx, hxa, pal};
 use crate::threads::{self, EntryKind, ThreadState};
 use crate::util::*;
-use crate::views_common::page_header;
+use crate::views_common::{PAGE_PAD_X, PAGE_PAD_Y, page_header};
 use crate::widgets::*;
 
 fn state_color(state: ThreadState) -> u32 {
@@ -78,20 +78,26 @@ fn thread_row(
         .gap_2()
         .p(px(9.))
         .when(indented, |el| el.ml(px(14.)))
-        .rounded(px(10.))
+        .rounded(px(12.))
         .cursor_pointer()
-        .bg(if is_sel {
-            hxa(p.cyan, 0.1)
-        } else {
-            hx(p.panel)
+        .when(is_sel, |el| {
+            el.bg(linear_gradient(
+                120.,
+                linear_color_stop(hsa(p.cyan, 0.18), 0.),
+                linear_color_stop(hsa(p.violet, 0.12), 1.),
+            ))
+            .border_color(hxa(p.cyan, 0.6))
+        })
+        .when(!is_sel, |el| {
+            el.bg(linear_gradient(
+                180.,
+                linear_color_stop(hsa(p.panel, 1.0), 0.),
+                linear_color_stop(hsa(p.card, 1.0), 1.),
+            ))
+            .border_color(hx(p.border))
+            .hover(|s| s.bg(hx(p.panel_hi)).border_color(hxa(p.cyan, 0.35)))
         })
         .border_1()
-        .border_color(if is_sel {
-            hxa(p.cyan, 0.55)
-        } else {
-            hx(p.border)
-        })
-        .when(!is_sel, |el| el.hover(|s| s.bg(hx(p.panel_hi))))
         .on_click(cx.listener(move |this, _, _, cx| {
             this.messages_selected = Some(tid.clone());
             this.messages_broadcast = None;
@@ -102,7 +108,14 @@ fn thread_row(
                 .w(px(3.))
                 .flex_none()
                 .rounded(px(999.))
-                .bg(hx(if is_sel { p.cyan } else { p.border })),
+                .when(is_sel, |el| {
+                    el.bg(linear_gradient(
+                        180.,
+                        linear_color_stop(hsa(p.cyan, 1.0), 0.),
+                        linear_color_stop(hsa(p.violet, 1.0), 1.),
+                    ))
+                })
+                .when(!is_sel, |el| el.bg(hxa(p.border_hi, 0.8))),
         )
         .child(
             div()
@@ -133,7 +146,7 @@ fn thread_row(
                 .child(
                     div()
                         .font_family(FONT_MONO)
-                        .text_size(px(9.5))
+                        .text_size(px(10.))
                         .text_color(hx(p.text_soft))
                         .truncate()
                         .child(people),
@@ -141,7 +154,7 @@ fn thread_row(
                 .child(
                     div()
                         .font_family(FONT_MONO)
-                        .text_size(px(9.5))
+                        .text_size(px(10.))
                         .text_color(hx(p.muted))
                         .truncate()
                         .child(last_text),
@@ -153,7 +166,7 @@ fn thread_row(
                         .gap_2()
                         .w_full()
                         .font_family(FONT_MONO)
-                        .text_size(px(8.5))
+                        .text_size(px(10.))
                         .text_color(hx(p.muted))
                         .child(format!(
                             "{} msg{}",
@@ -214,19 +227,15 @@ fn broadcast_header(
         .gap_2()
         .px(px(9.))
         .py(px(7.))
-        .rounded(px(9.))
+        .rounded(px(11.))
         .cursor_pointer()
-        .bg(if is_sel {
-            hxa(p.violet, 0.14)
-        } else {
-            hxa(p.violet, 0.05)
-        })
+        .bg(linear_gradient(
+            120.,
+            linear_color_stop(hsa(p.violet, if is_sel { 0.24 } else { 0.12 }), 0.),
+            linear_color_stop(hsa(p.pink, if is_sel { 0.14 } else { 0.06 }), 1.),
+        ))
         .border_1()
-        .border_color(if is_sel {
-            hxa(p.violet, 0.6)
-        } else {
-            hxa(p.violet, 0.28)
-        })
+        .border_color(hxa(p.violet, if is_sel { 0.7 } else { 0.35 }))
         .hover(|s| s.bg(hxa(p.violet, 0.16)))
         .on_click(cx.listener(move |this, _, _, cx| {
             this.messages_broadcast = Some(bid_click.clone());
@@ -240,7 +249,7 @@ fn broadcast_header(
                 .min_w_0()
                 .font_family(FONT_MONO)
                 .font_weight(FontWeight::SEMIBOLD)
-                .text_size(px(9.5))
+                .text_size(px(10.))
                 .text_color(hx(p.violet))
                 .truncate()
                 .child(label),
@@ -326,35 +335,45 @@ impl AppView {
             }
         }));
 
+        let compact = f32::from(window.viewport_size().width) < 780.0;
+        let mut header_right = Some(
+            div()
+                .flex()
+                .items_center()
+                .gap_2()
+                .child(pill(format!("{} THREADS", all.len()), p.cyan, 0.1, p.cyan))
+                .child(pill(
+                    format!("{} WAITING", waiting_n),
+                    p.amber,
+                    0.1,
+                    p.amber,
+                ))
+                .child(clear_btn),
+        );
         let header = page_header(
             "MESSAGES",
-            "one thread per conversation · follow-ups stay in the thread · @team sends a broadcast",
+            "every conversation in one place — replies stay in their thread",
             p.cyan,
-            Some(
-                div()
-                    .flex()
-                    .items_center()
-                    .gap_2()
-                    .child(pill(format!("{} THREADS", all.len()), p.cyan, 0.1, p.cyan))
-                    .child(pill(
-                        format!("{} WAITING", waiting_n),
-                        p.amber,
-                        0.1,
-                        p.amber,
-                    ))
-                    .child(clear_btn)
-                    .into_any_element(),
-            ),
+            if compact {
+                None
+            } else {
+                header_right.take().map(|r| r.into_any_element())
+            },
         );
 
         // ---------------------------------------------------------------- left
         let mut left = div()
-            .w(px(430.))
+            .w(relative(0.42))
+            .min_w(px(260.))
+            .max_w(px(430.))
             .flex_none()
             .h_full()
             .flex()
             .flex_col()
-            .gap_2();
+            .gap_2()
+            .when(compact, |el| {
+                el.w_full().max_w(px(9999.)).h(relative(0.45))
+            });
 
         let teams_now = config::load_settings().teams;
         let mut compose = div()
@@ -363,11 +382,15 @@ impl AppView {
             .gap_2()
             .w_full()
             .flex_none()
-            .p(px(10.))
-            .rounded(px(11.))
-            .bg(hx(p.panel))
+            .p(px(12.))
+            .rounded(px(14.))
+            .bg(linear_gradient(
+                135.,
+                linear_color_stop(hsa(p.panel, 1.0), 0.),
+                linear_color_stop(hsa(p.panel_hi, 1.0), 1.),
+            ))
             .border_1()
-            .border_color(hx(p.border))
+            .border_color(hxa(p.cyan, 0.22))
             .child(
                 div()
                     .flex()
@@ -392,7 +415,7 @@ impl AppView {
             chips = chips.child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.))
+                    .text_size(px(10.))
                     .text_color(hx(p.muted))
                     .child("TEAMS"),
             );
@@ -422,7 +445,7 @@ impl AppView {
                             div()
                                 .font_family(FONT_MONO)
                                 .font_weight(FontWeight::SEMIBOLD)
-                                .text_size(px(9.))
+                                .text_size(px(10.))
                                 .text_color(hx(p.lime))
                                 .whitespace_nowrap()
                                 .child(tok.clone()),
@@ -430,7 +453,7 @@ impl AppView {
                         .child(
                             div()
                                 .font_family(FONT_MONO)
-                                .text_size(px(8.5))
+                                .text_size(px(10.))
                                 .text_color(hx(p.muted))
                                 .child(format!("{}", n)),
                         ),
@@ -438,14 +461,9 @@ impl AppView {
             }
             compose = compose.child(chips);
         }
-        compose = compose.child(
-            div()
-                .font_family(FONT_MONO)
-                .text_size(px(9.))
-                .text_color(hx(p.faint))
-                .whitespace_normal()
-                .child("Targets: a1..a4, an account label, PC/aN, @team, or a comma list like a2,a3. A team or comma list sends one broadcast (max 12 targets) with one thread per target."),
-        );
+        compose = compose.child(hint_line(
+            "Send to one account, a PC, or a team. Use @name for a team.",
+        ));
         left = left.child(compose);
 
         left = left.child(
@@ -522,7 +540,7 @@ impl AppView {
                         div()
                             .font_family(FONT_MONO)
                             .font_weight(FontWeight::SEMIBOLD)
-                            .text_size(px(9.))
+                            .text_size(px(10.))
                             .text_color(hx(if active { color } else { p.muted }))
                             .whitespace_nowrap()
                             .child(format!("{} {}", label, count)),
@@ -610,38 +628,63 @@ impl AppView {
                 .flex_1()
                 .min_w_0()
                 .h_full()
-                .rounded(px(14.))
-                .bg(hx(p.panel))
+                .rounded(px(16.))
+                .bg(linear_gradient(
+                    160.,
+                    linear_color_stop(hsa(p.panel, 1.0), 0.),
+                    linear_color_stop(hsa(p.bg_deep, 1.0), 1.),
+                ))
                 .border_1()
                 .border_color(hx(p.border))
                 .flex()
                 .items_center()
                 .justify_center()
-                .child(empty_state(title, sub, p.muted))
+                .child(empty_state(title, sub, p.cyan))
                 .into_any_element()
         };
 
-        div()
+        let mut page = div()
             .flex_1()
             .min_h_0()
             .w_full()
             .flex()
             .flex_col()
-            .px(px(OUTER_PAD + 4.))
-            .pt(px(14.))
-            .child(header)
-            .child(
+            .px(px(PAGE_PAD_X))
+            .pt(px(PAGE_PAD_Y))
+            .child(header);
+        if let Some(r) = header_right {
+            page = page.child(
                 div()
                     .flex()
-                    .gap_3()
-                    .flex_1()
-                    .min_h_0()
+                    .flex_wrap()
+                    .items_center()
+                    .gap_2()
                     .w_full()
-                    .pb(px(OUTER_PAD))
-                    .child(left)
-                    .child(detail),
-            )
-            .into_any_element()
+                    .pb(px(8.))
+                    .child(r),
+            );
+        }
+        page.child(
+            div()
+                .flex()
+                .when(compact, |el| el.flex_col())
+                .gap_3()
+                .flex_1()
+                .min_h_0()
+                .w_full()
+                .pb(px(PAGE_PAD_Y))
+                .child(left)
+                .child(
+                    div()
+                        .flex()
+                        .flex_1()
+                        .min_w_0()
+                        .min_h_0()
+                        .when(compact, |el| el.w_full())
+                        .child(detail),
+                ),
+        )
+        .into_any_element()
     }
 
     fn render_thread_detail(
@@ -673,6 +716,7 @@ impl AppView {
         );
         let head = div()
             .flex()
+            .flex_wrap()
             .items_center()
             .gap_2()
             .w_full()
@@ -680,7 +724,7 @@ impl AppView {
             .child(
                 div()
                     .flex_1()
-                    .min_w_0()
+                    .min_w(px(120.))
                     .font_family(FONT_MONO)
                     .font_weight(FontWeight::BOLD)
                     .text_size(px(14.))
@@ -698,7 +742,7 @@ impl AppView {
             .w_full()
             .flex_none()
             .font_family(FONT_MONO)
-            .text_size(px(9.5))
+            .text_size(px(10.))
             .text_color(hx(p.muted))
             .child(div().flex_1().min_w_0().truncate().child(format!(
                 "{} · {} · {} entries · {}",
@@ -735,7 +779,11 @@ impl AppView {
             .gap_1()
             .pr(px(4.));
         if t.entries.is_empty() {
-            timeline = timeline.child(empty_state("EMPTY THREAD", "No entries yet.", p.muted));
+            timeline = timeline.child(empty_state(
+                "EMPTY THREAD",
+                "No entries yet. Send a message or follow-up from the compose box on the left to add the first entry.",
+                p.muted,
+            ));
         }
         for e in &t.entries {
             let ec = entry_color(e.kind);
@@ -754,12 +802,26 @@ impl AppView {
                     .flex_none()
                     .flex()
                     .gap_2()
-                    .p(px(9.))
-                    .rounded(px(9.))
-                    .bg(hx(p.bg_deep))
+                    .p(px(10.))
+                    .rounded(px(11.))
+                    .bg(linear_gradient(
+                        115.,
+                        linear_color_stop(hsa(ec, 0.12), 0.),
+                        linear_color_stop(hsa(p.bg_deep, 1.0), 0.55),
+                    ))
                     .border_1()
-                    .border_color(hxa(ec, 0.22))
-                    .child(div().w(px(3.)).flex_none().rounded(px(999.)).bg(hx(ec)))
+                    .border_color(hxa(ec, 0.3))
+                    .child(
+                        div()
+                            .w(px(3.))
+                            .flex_none()
+                            .rounded(px(999.))
+                            .bg(linear_gradient(
+                                180.,
+                                linear_color_stop(hsa(ec, 1.0), 0.),
+                                linear_color_stop(hsa(ec, 0.35), 1.),
+                            )),
+                    )
                     .child(
                         div()
                             .flex()
@@ -774,7 +836,7 @@ impl AppView {
                                     .gap_2()
                                     .w_full()
                                     .font_family(FONT_MONO)
-                                    .text_size(px(9.))
+                                    .text_size(px(10.))
                                     .child(section_label(e.kind.label().to_uppercase(), ec))
                                     .when(!route.is_empty(), |el| {
                                         el.child(
@@ -824,7 +886,7 @@ impl AppView {
                     el.child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.))
+                            .text_size(px(10.))
                             .text_color(hx(p.cyan))
                             .truncate()
                             .child(format!("Copied: {}", lc)),
@@ -859,7 +921,7 @@ impl AppView {
                                 .flex_1()
                                 .min_w_0()
                                 .font_family(FONT_MONO)
-                                .text_size(px(9.))
+                                .text_size(px(10.))
                                 .text_color(hx(p.muted))
                                 .truncate()
                                 .child(path.clone()),
@@ -903,12 +965,23 @@ impl AppView {
             .w_full()
             .flex_none()
             .pt(px(2.))
-            .child(div().flex_1().min_w_0().child(self.input_box(
-                "msgreply",
-                "Reply or follow up in this thread… Enter sends",
-                window,
-                cx,
-            )))
+            .child(
+                div()
+                    .flex_1()
+                    .min_w_0()
+                    .w_full()
+                    .overflow_hidden()
+                    .child(
+                        self.input_box(
+                            "msgreply",
+                            "Reply or follow up in this thread… Enter sends",
+                            window,
+                            cx,
+                        )
+                        .w_full()
+                        .min_w_0(),
+                    ),
+            )
             .child(reply_send);
 
         div()
@@ -918,24 +991,21 @@ impl AppView {
             .flex()
             .flex_col()
             .gap_2()
-            .p(px(12.))
-            .rounded(px(14.))
-            .bg(hx(p.panel))
+            .p(px(14.))
+            .rounded(px(16.))
+            .bg(linear_gradient(
+                160.,
+                linear_color_stop(hsa(p.panel, 1.0), 0.),
+                linear_color_stop(hsa(p.bg_deep, 1.0), 1.),
+            ))
             .border_1()
-            .border_color(hx(p.border))
+            .border_color(hxa(p.cyan, 0.22))
             .child(head)
             .child(sub)
             .child(timeline)
             .when_some(files_block, |el, fb| el.child(fb))
             .child(reply_row)
-            .child(
-                div()
-                    .font_family(FONT_MONO)
-                    .text_size(px(9.))
-                    .text_color(hx(p.faint))
-                    .whitespace_normal()
-                    .child("SEND adds a follow-up in this thread to the same target, or answers the latest incoming message. Enter in the box also sends."),
-            )
+            .child(hint_line("Enter sends. SEND replies to the same target."))
             .into_any_element()
     }
 
@@ -984,7 +1054,7 @@ impl AppView {
             div()
                 .font_family(FONT_MONO)
                 .font_weight(FontWeight::SEMIBOLD)
-                .text_size(px(8.5))
+                .text_size(px(10.))
                 .text_color(hx(p.faint))
                 .child(label)
         };
@@ -1013,6 +1083,13 @@ impl AppView {
             .gap_1()
             .pr(px(4.))
             .child(table_head);
+        if members.is_empty() {
+            list = list.child(empty_state(
+                "NO BROADCAST TARGETS",
+                "This broadcast has no thread rows. Send a new @team message to start another broadcast.",
+                p.muted,
+            ));
+        }
         for m in &members {
             let tid = m.id.clone();
             let target = if m.target.is_empty() {
@@ -1088,7 +1165,7 @@ impl AppView {
                             .w(px(104.))
                             .flex_none()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.5))
+                            .text_size(px(10.))
                             .text_color(hx(p.cyan))
                             .truncate()
                             .child(format!("#{}", one_line(&m.id, 18))),
@@ -1102,16 +1179,20 @@ impl AppView {
             .flex()
             .flex_col()
             .gap_2()
-            .p(px(12.))
-            .rounded(px(14.))
-            .bg(hx(p.panel))
+            .p(px(14.))
+            .rounded(px(16.))
+            .bg(linear_gradient(
+                160.,
+                linear_color_stop(hsa(p.panel, 1.0), 0.),
+                linear_color_stop(hsa(p.bg_deep, 1.0), 1.),
+            ))
             .border_1()
-            .border_color(hx(p.border))
+            .border_color(hxa(p.violet, 0.28))
             .child(head)
             .child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.5))
+                    .text_size(px(10.))
                     .text_color(hx(p.muted))
                     .whitespace_normal()
                     .child("One request went to each target, with one thread per target. The table shows each target's state, latest answer, and thread id. Open a row to see its timeline, follow up, or export it."),
diff --git a/src/views_overview.rs b/src/views_overview.rs
index 36b6f60..93ba317 100644
--- a/src/views_overview.rs
+++ b/src/views_overview.rs
@@ -11,9 +11,11 @@ use crate::app::{AppView, Nav};
 use crate::config::{MAX_CHAT_TABS, MAX_PROFILES, account_tabs, tab_account};
 use crate::history::{ChatSummary, TranscriptRole};
 use crate::stats::shorten_path;
-use crate::theme::{accent_for_slot, hx, hxa, pal};
+use crate::theme::{accent_for_slot, hsa, hx, hxa, pal};
 use crate::util::*;
-use crate::views_common::page_header;
+use crate::views_common::{
+    CARD_PAD, CARD_RADIUS, PAGE_PAD_X, PAGE_PAD_Y, TILE_RADIUS, page_header,
+};
 use crate::widgets::*;
 
 #[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
@@ -50,26 +52,33 @@ fn kpi_card(label: &str, value: String, sub: String, color: u32) -> Div {
         .flex()
         .flex_col()
         .gap_1()
-        .p(px(11.))
-        .rounded(px(12.))
+        .px(px(CARD_PAD))
+        .py(px(PAGE_PAD_Y))
+        .rounded(px(CARD_RADIUS))
         .flex_1()
-        .min_w_0()
-        .bg(hx(p.panel))
+        .min_w(px(160.))
+        .bg(linear_gradient(
+            155.,
+            linear_color_stop(hsa(color, 0.18), 0.),
+            linear_color_stop(hsa(p.panel, 0.98), 1.),
+        ))
         .border_1()
-        .border_color(hxa(color, 0.25))
+        .border_color(hxa(color, 0.34))
         .child(
             div()
                 .flex()
                 .items_center()
                 .gap_1()
                 .child(dot(color, false))
-                .child(section_label(label, p.muted)),
+                .child(section_label(label, p.text_soft))
+                .child(div().flex_1())
+                .child(div().w(px(22.)).h(px(3.)).rounded(px(999.)).bg(hx(color))),
         )
         .child(
             div()
                 .font_family(FONT_MONO)
                 .font_weight(FontWeight::BOLD)
-                .text_size(px(19.))
+                .text_size(px(25.))
                 .text_color(hx(color))
                 .truncate()
                 .child(value),
@@ -77,60 +86,105 @@ fn kpi_card(label: &str, value: String, sub: String, color: u32) -> Div {
         .child(
             div()
                 .font_family(FONT_MONO)
-                .text_size(px(9.))
+                .text_size(px(10.))
                 .text_color(hx(p.muted))
                 .truncate()
                 .child(sub),
         )
 }
 
+fn task_status_color(status: &str, p: &crate::theme::Palette) -> u32 {
+    match status {
+        "claimed" => p.cyan,
+        "done" => p.lime,
+        "failed" => p.rose,
+        _ => p.amber,
+    }
+}
+
+fn task_status_word(status: &str) -> &'static str {
+    match status {
+        "claimed" => "IN HAND",
+        "done" => "DONE",
+        "failed" => "FAILED",
+        _ => "WAITING",
+    }
+}
+
+fn memory_kind_color(kind: &str, p: &crate::theme::Palette) -> u32 {
+    match kind {
+        "decision" => p.cyan,
+        "status" => p.amber,
+        "handoff" => p.violet,
+        "note" => p.lime,
+        _ => p.blue,
+    }
+}
+
 impl AppView {
     pub fn render_visual(&mut self, window: &mut Window, cx: &mut Context<Self>) -> AnyElement {
         let p = pal();
+        let compact = f32::from(window.viewport_size().width) < 780.0;
         let overview = self.visual_ui.mode == VisualMode::Overview;
-        let toggle = div()
-            .flex()
-            .items_center()
-            .gap_1()
-            .child(
-                button_base("visual-mode-overview", "OVERVIEW", p.cyan, overview).on_click(
-                    cx.listener(|this, _, _, cx| {
-                        this.visual_ui.mode = VisualMode::Overview;
-                        cx.notify();
-                    }),
+        let mut toggle = Some(
+            div()
+                .flex()
+                .items_center()
+                .gap_1()
+                .child(
+                    button_base("visual-mode-overview", "OVERVIEW", p.cyan, overview).on_click(
+                        cx.listener(|this, _, _, cx| {
+                            this.visual_ui.mode = VisualMode::Overview;
+                            cx.notify();
+                        }),
+                    ),
+                )
+                .child(
+                    button_base("visual-mode-chat", "CHAT", p.lime, !overview).on_click(
+                        cx.listener(|this, _, window, cx| {
+                            this.open_chat_view_active(window, cx);
+                        }),
+                    ),
                 ),
-            )
-            .child(
-                button_base("visual-mode-chat", "CHAT", p.lime, !overview).on_click(cx.listener(
-                    |this, _, window, cx| {
-                        this.open_chat_view_active(window, cx);
-                    },
-                )),
-            )
-            .into_any_element();
+        );
         let header = page_header(
             "VISUAL OVERVIEW",
-            "desktop-style control room · running chats, queues, and recent work at a glance",
+            "your calm command center · live chats, Buffy's work queue, and what it remembers — all at a glance",
             p.cyan,
-            Some(toggle),
+            if compact {
+                None
+            } else {
+                toggle.take().map(|t| t.into_any_element())
+            },
         );
         let body = if overview {
             self.render_visual_overview(window, cx)
         } else {
             self.render_chat_mode(window, cx)
         };
-        div()
+        let mut page = div()
             .id("visual-page")
             .flex()
             .flex_col()
             .flex_1()
             .min_h_0()
             .w_full()
-            .px(px(18.))
-            .py(px(14.))
-            .child(header)
-            .child(body)
-            .into_any_element()
+            .px(px(PAGE_PAD_X))
+            .py(px(PAGE_PAD_Y))
+            .child(header);
+        if let Some(t) = toggle {
+            page = page.child(
+                div()
+                    .flex()
+                    .flex_wrap()
+                    .items_center()
+                    .gap_2()
+                    .w_full()
+                    .pb(px(8.))
+                    .child(t),
+            );
+        }
+        page.child(body).into_any_element()
     }
 
     fn render_visual_overview(
@@ -176,6 +230,7 @@ impl AppView {
         let stats = self.stats.clone();
         let kpis = div()
             .flex()
+            .flex_wrap()
             .gap_3()
             .w_full()
             .child(kpi_card(
@@ -216,6 +271,289 @@ impl AppView {
             ));
         col = col.child(kpis);
 
+        // AUTOPILOT: what Buffy is working on and what it remembers.
+        let tasks = crate::autopilot::list(None, None);
+        let mem_notes = crate::memory::notes(None, None, 6);
+        let pending_n = tasks.iter().filter(|t| t.status == "pending").count();
+        let claimed_n = tasks.iter().filter(|t| t.status == "claimed").count();
+        let done_n = tasks.iter().filter(|t| t.status == "done").count();
+        let failed_n = tasks.iter().filter(|t| t.status == "failed").count();
+        let active_tasks: Vec<crate::autopilot::Task> = tasks
+            .iter()
+            .filter(|t| {
+                t.status == "pending"
+                    || t.status == "claimed"
+                    || t.status == "done"
+                    || t.status == "failed"
+            })
+            .rev()
+            .take(4)
+            .cloned()
+            .collect();
+        let recent_notes: Vec<crate::memory::MemoryNote> =
+            mem_notes.iter().rev().take(4).cloned().collect();
+        let brain_on = self.settings.brain_enabled;
+        let auto_head = div()
+            .flex()
+            .items_center()
+            .gap_2()
+            .w_full()
+            .flex_wrap()
+            .child(icon(IconName::Sparkles, p.violet, 16.))
+            .child(section_label("AUTOPILOT · BUFFY AT THE WHEEL", p.violet))
+            .child(div().flex_1())
+            .when(pending_n > 0, |el| {
+                el.child(pill(
+                    format!("{} WAITING", pending_n),
+                    p.amber,
+                    0.12,
+                    p.amber,
+                ))
+            })
+            .when(claimed_n > 0, |el| {
+                el.child(pill(format!("{} IN HAND", claimed_n), p.cyan, 0.12, p.cyan))
+            })
+            .when(done_n > 0, |el| {
+                el.child(pill(format!("{} DONE", done_n), p.lime, 0.12, p.lime))
+            })
+            .when(failed_n > 0, |el| {
+                el.child(pill(format!("{} FAILED", failed_n), p.rose, 0.12, p.rose))
+            })
+            .child(if brain_on {
+                pill("BUFFY ON", p.lime, 0.12, p.lime)
+            } else {
+                pill("BUFFY OFF", p.muted, 0.08, p.muted)
+            });
+
+        let mut work_col = div()
+            .flex()
+            .flex_col()
+            .gap_1()
+            .flex_1()
+            .min_w(px(260.))
+            .child(section_label("WORK QUEUE", p.muted));
+        if active_tasks.is_empty() {
+            work_col = work_col.child(
+                div()
+                    .flex()
+                    .flex_col()
+                    .gap_1()
+                    .w_full()
+                    .px(px(12.))
+                    .py(px(10.))
+                    .rounded(px(TILE_RADIUS))
+                    .bg(hxa(p.bg_deep, 0.6))
+                    .border_1()
+                    .border_color(hx(p.border))
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .font_weight(FontWeight::BOLD)
+                            .text_size(px(10.5))
+                            .text_color(hx(p.text))
+                            .child("All quiet."),
+                    )
+                    .child(hint_line(
+                        "Type a task below and press ADD. Buffy spreads it across idle accounts.",
+                    )),
+            );
+        } else {
+            for t in &active_tasks {
+                let tcolor = task_status_color(&t.status, &p);
+                work_col = work_col.child(
+                    div()
+                        .flex()
+                        .items_center()
+                        .gap_2()
+                        .w_full()
+                        .px(px(9.))
+                        .py(px(6.))
+                        .rounded(px(9.))
+                        .bg(hxa(p.bg_deep, 0.55))
+                        .border_1()
+                        .border_color(hxa(tcolor, 0.22))
+                        .child(dot(tcolor, t.status == "claimed"))
+                        .child(
+                            div()
+                                .flex_1()
+                                .min_w_0()
+                                .font_family(FONT_MONO)
+                                .font_weight(FontWeight::SEMIBOLD)
+                                .text_size(px(10.))
+                                .text_color(hx(p.text))
+                                .truncate()
+                                .child(one_line(&t.title, 64)),
+                        )
+                        .when(!t.project.trim().is_empty(), |el| {
+                            el.child(pill(one_line(&t.project, 16), p.violet, 0.1, p.violet))
+                        })
+                        .when(!t.account.trim().is_empty(), |el| {
+                            el.child(pill(t.account.to_uppercase(), p.cyan, 0.1, p.cyan))
+                        })
+                        .child(pill(task_status_word(&t.status), tcolor, 0.12, tcolor))
+                        .when(t.status == "pending" || t.status == "claimed", |el| {
+                            let id = t.id.clone();
+                            el.child(
+                                button_base(format!("task-done-{}", t.id), "DONE", p.lime, false)
+                                    .on_click(cx.listener(move |this, _, _, cx| {
+                                        this.task_finish_ui(&id, cx)
+                                    })),
+                            )
+                        })
+                        .when(t.status == "done" || t.status == "failed", |el| {
+                            let id = t.id.clone();
+                            el.child(
+                                button_base(
+                                    format!("task-reopen-{}", t.id),
+                                    "REOPEN",
+                                    p.cyan,
+                                    false,
+                                )
+                                .on_click(
+                                    cx.listener(move |this, _, _, cx| this.task_reopen_ui(&id, cx)),
+                                ),
+                            )
+                        }),
+                );
+            }
+        }
+        work_col = work_col.child(
+            div()
+                .flex()
+                .items_center()
+                .gap_2()
+                .w_full()
+                .child(div().flex_1().min_w_0().child(self.input_box(
+                    "taskadd",
+                    "Add a task for Buffy…",
+                    window,
+                    cx,
+                )))
+                .child(
+                    button_base("task-add", "ADD", p.violet, true)
+                        .on_click(cx.listener(|this, _, _, cx| this.task_add_from_input(cx))),
+                ),
+        );
+
+        let mut mem_col = div()
+            .flex()
+            .flex_col()
+            .gap_1()
+            .flex_1()
+            .min_w(px(260.))
+            .child(section_label("WHAT BUFFY REMEMBERS", p.muted));
+        if recent_notes.is_empty() {
+            mem_col = mem_col.child(
+                div()
+                    .flex()
+                    .flex_col()
+                    .gap_1()
+                    .w_full()
+                    .px(px(12.))
+                    .py(px(10.))
+                    .rounded(px(TILE_RADIUS))
+                    .bg(hxa(p.bg_deep, 0.6))
+                    .border_1()
+                    .border_color(hx(p.border))
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(10.))
+                            .text_color(hx(p.text_soft))
+                            .whitespace_normal()
+                            .child("Decisions, status and handoffs live here, so nobody has to remember them."),
+                    )
+                    .child(hint_line(
+                        "Buffy saves decisions, status and handoffs here as it works.",
+                    )),
+            );
+        } else {
+            for n in &recent_notes {
+                let kcolor = memory_kind_color(&n.kind, &p);
+                mem_col = mem_col.child(
+                    div()
+                        .flex()
+                        .items_center()
+                        .gap_2()
+                        .w_full()
+                        .px(px(9.))
+                        .py(px(6.))
+                        .rounded(px(9.))
+                        .bg(hxa(p.bg_deep, 0.55))
+                        .border_1()
+                        .border_color(hxa(kcolor, 0.20))
+                        .child(pill(n.kind.to_uppercase(), kcolor, 0.12, kcolor))
+                        .when(!n.project.trim().is_empty(), |el| {
+                            el.child(pill(one_line(&n.project, 14), p.violet, 0.1, p.violet))
+                        })
+                        .child(
+                            div()
+                                .flex_1()
+                                .min_w_0()
+                                .font_family(FONT_MONO)
+                                .text_size(px(10.))
+                                .text_color(hx(p.text_soft))
+                                .truncate()
+                                .child(one_line(&n.text, 92)),
+                        )
+                        .child(
+                            div()
+                                .font_family(FONT_MONO)
+                                .text_size(px(10.))
+                                .text_color(hx(p.muted))
+                                .flex_none()
+                                .child(fmt_ago(n.at)),
+                        ),
+                );
+            }
+        }
+
+        let mut auto_card = div()
+            .flex()
+            .flex_col()
+            .gap_2()
+            .w_full()
+            .p(px(14.))
+            .rounded(px(16.))
+            .bg(linear_gradient(
+                135.,
+                linear_color_stop(hsa(p.violet, 0.15), 0.),
+                linear_color_stop(hsa(p.panel, 0.98), 1.),
+            ))
+            .border_1()
+            .border_color(hxa(p.violet, 0.34))
+            .child(auto_head)
+            .child(
+                div()
+                    .flex()
+                    .items_start()
+                    .gap_4()
+                    .w_full()
+                    .flex_wrap()
+                    .child(work_col)
+                    .child(mem_col),
+            );
+        if !brain_on {
+            auto_card = auto_card.child(
+                div()
+                    .flex()
+                    .items_center()
+                    .gap_2()
+                    .w_full()
+                    .pt(px(2.))
+                    .child(icon(IconName::Bed, p.muted, 12.))
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(10.))
+                            .text_color(hx(p.muted))
+                            .whitespace_normal()
+                            .child("Buffy is resting. Turn on NIGHT MODE here, or the BRAIN chip in DECK, and it will run this queue for you, even while you sleep."),
+                    ),
+            );
+        }
+        col = col.child(auto_card);
+
         // Saved prompt summary strip.
         if total_queued > 0 || recovered > 0 {
             let first_batch_key = self
@@ -255,8 +593,9 @@ impl AppView {
                 .items_center()
                 .gap_2()
                 .w_full()
-                .p(px(10.))
-                .rounded(px(12.))
+                .px(px(12.))
+                .py(px(10.))
+                .rounded(px(TILE_RADIUS))
                 .bg(hxa(p.amber, 0.06))
                 .border_1()
                 .border_color(hxa(p.amber, 0.28))
@@ -278,7 +617,7 @@ impl AppView {
                         .child(
                             div()
                                 .font_family(FONT_MONO)
-                                .text_size(px(9.5))
+                                .text_size(px(10.))
                                 .text_color(hx(p.text_soft))
                                 .truncate()
                                 .child(latest),
@@ -348,10 +687,14 @@ impl AppView {
                     .gap_2()
                     .w_full()
                     .py(px(34.))
-                    .rounded(px(14.))
-                    .bg(hx(p.panel))
+                    .rounded(px(16.))
+                    .bg(linear_gradient(
+                        160.,
+                        linear_color_stop(hsa(p.cyan, 0.10), 0.),
+                        linear_color_stop(hsa(p.panel, 0.98), 1.),
+                    ))
                     .border_1()
-                    .border_color(hx(p.border))
+                    .border_color(hxa(p.cyan, 0.26))
                     .child(icon(IconName::Monitor, p.cyan, 22.))
                     .child(
                         div()
@@ -369,12 +712,12 @@ impl AppView {
                             .text_center()
                             .max_w(px(460.))
                             .whitespace_normal()
-                            .child("Start an account below, or open DECK to choose a working folder. Every live chat appears here as a desktop-style window with status, model, context, tools, queue, and last prompt."),
+                            .child("Pick an account below and press START, or open DECK to choose a folder. Every live chat appears here as a friendly card with status, queue and its last reply."),
                     ),
             );
         } else {
             for chunk in live_tabs.chunks(2) {
-                let mut row = div().flex().items_start().gap_3().w_full();
+                let mut row = div().flex().flex_wrap().items_start().gap_3().w_full();
                 for t in chunk {
                     row = row.child(self.render_visual_window_card(*t, now, cx));
                 }
@@ -396,7 +739,7 @@ impl AppView {
                 .child(section_label("ACCOUNTS & LAUNCHERS", p.muted))
                 .child(div().flex_1()),
         );
-        let mut acc_row = div().flex().items_stretch().gap_2().w_full();
+        let mut acc_row = div().flex().flex_wrap().items_stretch().gap_2().w_full();
         for account in 0..MAX_PROFILES {
             acc_row = acc_row.child(self.render_visual_account_card(account, window, cx));
         }
@@ -436,7 +779,7 @@ impl AppView {
             );
         } else {
             for chunk in recent.chunks(2) {
-                let mut row = div().flex().items_start().gap_3().w_full();
+                let mut row = div().flex().flex_wrap().items_start().gap_3().w_full();
                 for c in chunk {
                     row = row.child(self.render_visual_recent_card(c, cx));
                 }
@@ -551,12 +894,16 @@ impl AppView {
             .flex()
             .items_center()
             .gap_2()
-            .px(px(10.))
-            .py(px(7.))
+            .px(px(11.))
+            .py(px(8.))
             .w_full()
-            .bg(hxa(accent, 0.09))
+            .bg(linear_gradient(
+                90.,
+                linear_color_stop(hsa(accent, 0.24), 0.),
+                linear_color_stop(hsa(accent, 0.03), 1.),
+            ))
             .border_b_1()
-            .border_color(hx(p.border))
+            .border_color(hxa(accent, 0.28))
             .child(
                 div()
                     .flex()
@@ -571,7 +918,7 @@ impl AppView {
                 div()
                     .font_family(FONT_MONO)
                     .font_weight(FontWeight::SEMIBOLD)
-                    .text_size(px(9.))
+                    .text_size(px(10.))
                     .text_color(hx(accent))
                     .flex_none()
                     .child(format!("A{} · {}", account + 1, name)),
@@ -614,7 +961,7 @@ impl AppView {
                         el.child(
                             div()
                                 .font_family(FONT_MONO)
-                                .text_size(px(8.5))
+                                .text_size(px(10.))
                                 .text_color(hx(p.muted))
                                 .child(format!("active {}", fmt_ago(t))),
                         )
@@ -634,7 +981,7 @@ impl AppView {
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.))
+                            .text_size(px(10.))
                             .text_color(hx(p.muted))
                             .truncate()
                             .child(if cwd.trim().is_empty() {
@@ -660,16 +1007,20 @@ impl AppView {
                 .flex_col()
                 .gap_1()
                 .w_full()
-                .p(px(8.))
-                .rounded(px(8.))
-                .bg(hx(p.bg_deep))
+                .p(px(9.))
+                .rounded(px(10.))
+                .bg(linear_gradient(
+                    180.,
+                    linear_color_stop(hsa(p.bg_deep, 0.92), 0.),
+                    linear_color_stop(hsa(p.panel, 0.92), 1.),
+                ))
                 .border_1()
-                .border_color(hx(p.border))
+                .border_color(hxa(accent, 0.16))
                 .child(section_label("LAST PROMPT", p.muted))
                 .child(
                     div()
                         .font_family(FONT_MONO)
-                        .text_size(px(9.5))
+                        .text_size(px(10.))
                         .line_height(px(14.))
                         .text_color(hx(if last_prompt.trim().is_empty() {
                             p.faint
@@ -691,7 +1042,7 @@ impl AppView {
                 .child(
                     div()
                         .font_family(FONT_MONO)
-                        .text_size(px(9.5))
+                        .text_size(px(10.))
                         .line_height(px(14.))
                         .text_color(hx(if last_answer.trim().is_empty() {
                             p.faint
@@ -729,7 +1080,7 @@ impl AppView {
                     div()
                         .font_family(FONT_MONO)
                         .font_weight(FontWeight::SEMIBOLD)
-                        .text_size(px(9.))
+                        .text_size(px(10.))
                         .text_color(hx(if ctx_tokens.is_some() {
                             ctx_color
                         } else {
@@ -860,14 +1211,18 @@ impl AppView {
             .min_w(px(260.))
             .flex()
             .flex_col()
-            .rounded(px(14.))
+            .rounded(px(16.))
             .overflow_hidden()
-            .bg(hx(p.panel))
+            .bg(linear_gradient(
+                180.,
+                linear_color_stop(hsa(p.panel_hi, 0.98), 0.),
+                linear_color_stop(hsa(p.panel, 0.98), 1.),
+            ))
             .border_1()
             .border_color(if working {
-                hxa(p.lime, 0.5)
+                hxa(p.lime, 0.65)
             } else if has_live && alive {
-                hxa(accent, 0.32)
+                hxa(accent, 0.45)
             } else {
                 hx(p.border)
             })
@@ -889,7 +1244,8 @@ impl AppView {
             .get(account)
             .map(|p| (p.name.clone(), p.email.clone(), p.logged_in, p.held))
             .unwrap_or_else(|| (format!("Account {}", account + 1), None, false, false));
-        let login_blocked = !profile_logged_in && crate::account_limits::cli_cap_reached(&self.settings);
+        let login_blocked =
+            !profile_logged_in && crate::account_limits::cli_cap_reached(&self.settings);
         let tabs: Vec<usize> = account_tabs(account).collect();
         let live_n = tabs
             .iter()
@@ -932,13 +1288,17 @@ impl AppView {
             .flex()
             .flex_col()
             .gap_1()
-            .p(px(10.))
-            .rounded(px(12.))
+            .p(px(11.))
+            .rounded(px(14.))
             .flex_1()
             .min_w(px(160.))
-            .bg(hx(p.panel))
+            .bg(linear_gradient(
+                165.,
+                linear_color_stop(hsa(accent, if live_n > 0 { 0.14 } else { 0.07 }), 0.),
+                linear_color_stop(hsa(p.panel, 0.98), 1.),
+            ))
             .border_1()
-            .border_color(hxa(accent, if live_n > 0 { 0.35 } else { 0.18 }))
+            .border_color(hxa(accent, if live_n > 0 { 0.48 } else { 0.22 }))
             .child(
                 div()
                     .flex()
@@ -985,7 +1345,7 @@ impl AppView {
             .child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(8.5))
+                    .text_size(px(10.))
                     .text_color(hx(p.muted))
                     .truncate()
                     .child(profile_email.clone().unwrap_or_else(|| {
@@ -1003,7 +1363,7 @@ impl AppView {
             .child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(8.5))
+                    .text_size(px(10.))
                     .text_color(hx(p.text_soft))
                     .child(format!(
                         "{} live · {} queued{}",
@@ -1141,7 +1501,7 @@ impl AppView {
                 el.child(
                     div()
                         .font_family(FONT_MONO)
-                        .text_size(px(8.5))
+                        .text_size(px(10.))
                         .text_color(hx(p.muted))
                         .child(when),
                 )
@@ -1211,11 +1571,15 @@ impl AppView {
             .flex()
             .flex_col()
             .gap_2()
-            .p(px(11.))
-            .rounded(px(12.))
-            .bg(hx(p.panel))
+            .p(px(12.))
+            .rounded(px(14.))
+            .bg(linear_gradient(
+                165.,
+                linear_color_stop(hsa(accent, 0.10), 0.),
+                linear_color_stop(hsa(p.panel, 0.98), 1.),
+            ))
             .border_1()
-            .border_color(hx(p.border))
+            .border_color(hxa(accent, 0.26))
             .child(
                 div()
                     .flex()
@@ -1235,7 +1599,7 @@ impl AppView {
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(8.5))
+                            .text_size(px(10.))
                             .text_color(hx(p.muted))
                             .truncate()
                             .max_w(px(150.))
@@ -1248,13 +1612,17 @@ impl AppView {
                     .flex_col()
                     .gap_1()
                     .w_full()
-                    .p(px(8.))
-                    .rounded(px(8.))
-                    .bg(hx(p.bg_deep))
+                    .p(px(9.))
+                    .rounded(px(10.))
+                    .bg(linear_gradient(
+                        180.,
+                        linear_color_stop(hsa(p.bg_deep, 0.92), 0.),
+                        linear_color_stop(hsa(p.panel, 0.92), 1.),
+                    ))
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.))
+                            .text_size(px(10.))
                             .text_color(hx(if prompt.trim().is_empty() {
                                 p.faint
                             } else {
@@ -1270,7 +1638,7 @@ impl AppView {
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.))
+                            .text_size(px(10.))
                             .text_color(hx(if answer.trim().is_empty() {
                                 p.faint
                             } else {
diff --git a/src/views_prompts.rs b/src/views_prompts.rs
index 4bbc5ff..6651ab7 100644
--- a/src/views_prompts.rs
+++ b/src/views_prompts.rs
@@ -9,9 +9,9 @@ use gpui_kit::*;
 use crate::app::{AppView, Nav};
 use crate::config::{MAX_CHAT_TABS, tab_account};
 use crate::prompts::{self, RecoveryBatch};
-use crate::theme::{accent_for_slot, hx, hxa, pal};
+use crate::theme::{accent_for_slot, hsa, hx, hxa, pal};
 use crate::util::*;
-use crate::views_common::page_header;
+use crate::views_common::{PAGE_PAD_X, PAGE_PAD_Y, page_header};
 use crate::widgets::*;
 
 #[derive(Default)]
@@ -359,14 +359,20 @@ impl AppView {
             ))
             .into_any_element();
 
+        let compact = f32::from(window.viewport_size().width) < 780.0;
         let mut left = div()
-            .w(px(390.))
+            .w(relative(0.42))
+            .min_w(px(240.))
+            .max_w(px(390.))
             .flex_none()
             .h_full()
             .min_h_0()
             .flex()
             .flex_col()
-            .gap_2();
+            .gap_2()
+            .when(compact, |el| {
+                el.w_full().max_w(px(9999.)).h(relative(0.42))
+            });
         left = left.child(self.input_box(
             "promptsearch",
             "Search saved queues and recovered prompts…",
@@ -402,7 +408,7 @@ impl AppView {
             list = list.child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.5))
+                    .text_size(px(10.))
                     .text_color(hx(p.muted))
                     .whitespace_normal()
                     .pb(px(6.))
@@ -466,17 +472,18 @@ impl AppView {
                     .flex()
                     .flex_col()
                     .gap_1()
-                    .p(px(9.))
-                    .rounded(px(10.))
+                    .p(px(10.))
+                    .rounded(px(12.))
                     .cursor_pointer()
-                    .bg(if is_sel {
-                        hxa(accent, 0.1)
-                    } else {
-                        hx(p.panel)
-                    })
+                    .bg(linear_gradient(
+                        135.,
+                        linear_color_stop(hsa(if is_sel { p.cyan } else { p.panel }, 0.18), 0.),
+                        linear_color_stop(hsa(if is_sel { p.panel_hi } else { p.panel }, 1.0), 1.),
+                    ))
+                    .when(is_sel, |el| el.opacity(1.0))
                     .border_1()
                     .border_color(if is_sel {
-                        hxa(accent, 0.55)
+                        hxa(accent, 0.75)
                     } else {
                         hx(p.border)
                     })
@@ -488,7 +495,7 @@ impl AppView {
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.5))
+                            .text_size(px(10.))
                             .text_color(hx(p.text_soft))
                             .truncate()
                             .child(preview),
@@ -496,7 +503,7 @@ impl AppView {
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(8.5))
+                            .text_size(px(10.))
                             .text_color(hx(p.muted))
                             .child(format!(
                                 "{} · {} prompt{}",
@@ -526,7 +533,7 @@ impl AppView {
             list = list.child(
                 div()
                     .font_family(FONT_MONO)
-                    .text_size(px(9.5))
+                    .text_size(px(10.))
                     .text_color(hx(p.muted))
                     .whitespace_normal()
                     .pb(px(6.))
@@ -575,17 +582,17 @@ impl AppView {
                     .flex()
                     .flex_col()
                     .gap_1()
-                    .p(px(9.))
-                    .rounded(px(10.))
+                    .p(px(10.))
+                    .rounded(px(12.))
                     .cursor_pointer()
-                    .bg(if is_sel {
-                        hxa(p.amber, 0.1)
-                    } else {
-                        hx(p.panel)
-                    })
+                    .bg(linear_gradient(
+                        135.,
+                        linear_color_stop(hsa(if is_sel { p.amber } else { p.panel }, 0.18), 0.),
+                        linear_color_stop(hsa(if is_sel { p.panel_hi } else { p.panel }, 1.0), 1.),
+                    ))
                     .border_1()
                     .border_color(if is_sel {
-                        hxa(p.amber, 0.55)
+                        hxa(p.amber, 0.75)
                     } else {
                         hx(p.border)
                     })
@@ -597,7 +604,7 @@ impl AppView {
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(9.5))
+                            .text_size(px(10.))
                             .text_color(hx(p.text_soft))
                             .truncate()
                             .child(
@@ -610,7 +617,7 @@ impl AppView {
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(8.5))
+                            .text_size(px(10.))
                             .text_color(hx(p.muted))
                             .child(format!(
                                 "{} prompt{} · {}",
@@ -637,10 +644,17 @@ impl AppView {
             .flex_col()
             .gap_2()
             .p(px(14.))
-            .rounded(px(14.))
-            .bg(hx(p.panel))
+            .rounded(px(16.))
+            .bg(linear_gradient(
+                160.,
+                linear_color_stop(hsa(p.panel, 1.0), 0.),
+                linear_color_stop(hsa(p.card, 1.0), 1.),
+            ))
             .border_1()
-            .border_color(hx(p.border));
+            .border_color(hxa(p.amber, 0.22))
+            .when(compact, |el| {
+                el.w_full().h(relative(0.55)).flex_none()
+            });
 
         let selected_tab = selected_key
             .as_deref()
@@ -727,7 +741,7 @@ impl AppView {
                                 .child(
                                     div()
                                         .font_family(FONT_MONO)
-                                        .text_size(px(9.5))
+                                        .text_size(px(10.))
                                         .text_color(hx(p.muted))
                                         .child(format!(
                                             "Saved queue · {} prompt{}",
@@ -822,7 +836,7 @@ impl AppView {
                                 .flex_1()
                                 .min_w_0()
                                 .font_family(FONT_MONO)
-                                .text_size(px(9.5))
+                                .text_size(px(10.))
                                 .text_color(hx(p.amber))
                                 .whitespace_normal()
                                 .child("The prompt queue is off. Saved prompts wait here and do not send; edit or add prompts in DECK after you turn the queue on."),
@@ -867,9 +881,13 @@ impl AppView {
                                 .flex_1()
                                 .min_w_0()
                                 .font_family(FONT_MONO)
-                                .text_size(px(8.5))
+                                .text_size(px(10.))
                                 .text_color(hx(p.faint))
-                                .child(format!("{} chars", item.text.chars().count())),
+                                .child(if is_next {
+                                    "next to send".to_string()
+                                } else {
+                                    format!("{} words", item.text.split_whitespace().count().max(1))
+                                }),
                         )
                         .child(
                             button_base(
@@ -925,10 +943,14 @@ impl AppView {
                         .flex_col()
                         .gap_2()
                         .p(px(10.))
-                        .rounded(px(10.))
-                        .bg(hx(p.bg_deep))
+                        .rounded(px(11.))
+                        .bg(linear_gradient(
+                            135.,
+                            linear_color_stop(hsa(p.bg_deep, 1.0), 0.),
+                            linear_color_stop(hsa(p.panel, 1.0), 1.),
+                        ))
                         .border_1()
-                        .border_color(hx(p.border))
+                        .border_color(hxa(if is_next { p.lime } else { p.cyan }, 0.22))
                         .child(buttons)
                         .child(
                             div()
@@ -975,7 +997,7 @@ impl AppView {
                     controls = controls.child(
                         div()
                             .font_family(FONT_MONO)
-                            .text_size(px(8.5))
+                            .text_size(px(10.))
                             .text_color(hx(p.muted))
                             .child(if idx == 0 {
                                 "NEXT TO SEND".to_string()
@@ -1032,7 +1054,7 @@ impl AppView {
                                 .child(
                                     div()
                                         .font_family(FONT_MONO)
-                                        .text_size(px(9.5))
+                                        .text_size(px(10.))
                                         .text_color(hx(p.muted))
                                         .child(format!(
                                             "{} prompt{} · {}",
@@ -1104,7 +1126,7 @@ impl AppView {
                 .child(
                     div()
                         .font_family(FONT_MONO)
-                        .text_size(px(9.5))
+                        .text_size(px(10.))
                         .text_color(hx(p.muted))
                         .whitespace_normal()
                         .child(format!(
@@ -1147,7 +1169,7 @@ impl AppView {
                             .flex_1()
                             .min_w_0()
                             .font_family(FONT_MONO)
-                            .text_size(px(8.5))
+                            .text_size(px(10.))
                             .text_color(hx(p.faint))
                             .child(meta),
                     )
@@ -1190,11 +1212,15 @@ impl AppView {
                         .flex()
                         .flex_col()
                         .gap_2()
-                        .p(px(10.))
-                        .rounded(px(10.))
-                        .bg(hx(p.bg_deep))
+                        .p(px(11.))
+                        .rounded(px(11.))
+                        .bg(linear_gradient(
+                            135.,
+                            linear_color_stop(hsa(p.bg_deep, 1.0), 0.),
+                            linear_color_stop(hsa(p.panel, 1.0), 1.),
+                        ))
                         .border_1()
-                        .border_color(hx(p.border))
+                        .border_color(hxa(p.amber, 0.25))
                         .child(top)
                         .child(
                             div()
@@ -1216,8 +1242,23 @@ impl AppView {
                     .justify_center()
                     .gap_2()
                     .w_full()
-                    .py(px(40.))
-                    .child(icon(IconName::MessageSquare, p.cyan, 22.))
+                    .py(px(44.))
+                    .child(
+                        div()
+                            .flex()
+                            .items_center()
+                            .justify_center()
+                            .size(px(58.))
+                            .rounded(px(999.))
+                            .bg(linear_gradient(
+                                135.,
+                                linear_color_stop(hsa(p.cyan, 0.16), 0.),
+                                linear_color_stop(hsa(p.amber, 0.16), 1.),
+                            ))
+                            .border_1()
+                            .border_color(hxa(p.cyan, 0.35))
+                            .child(icon(IconName::MessageSquare, p.cyan, 24.)),
+                    )
                     .child(
                         div()
                             .font_family(FONT_MONO)
@@ -1243,12 +1284,24 @@ impl AppView {
                             } else {
                                 "Try another word, or clear the search box to see all saved queues and recovered prompts."
                             }),
+                    )
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(10.))
+                            .text_color(hx(p.cyan))
+                            .child(if query.is_empty() {
+                                "Tip: ask Buffy to shape a rough prompt for you."
+                            } else {
+                                "Tip: search looks in saved queues, recovered prompts, and tab names."
+                            }),
                     ),
             );
         }
 
         let body = div()
             .flex()
+            .when(compact, |el| el.flex_col())
             .flex_1()
             .min_h_0()
             .w_full()
@@ -1263,8 +1316,8 @@ impl AppView {
             .flex_1()
             .min_h_0()
             .w_full()
-            .px(px(18.))
-            .py(px(14.))
+            .px(px(PAGE_PAD_X))
+            .py(px(PAGE_PAD_Y))
             .child(page_header(
                 "PROMPTS",
                 "saved queues · recovered prompts · edit, restore, copy, dismiss",
diff --git a/src/views_settings.rs b/src/views_settings.rs
index 84da370..fa30dce 100644
--- a/src/views_settings.rs
+++ b/src/views_settings.rs
@@ -12,6 +12,18 @@ use crate::util::*;
 use crate::views_common::{card, page_header};
 use crate::widgets::*;
 
+/// Label, enabled state, and short inline hint for the ALLOW MORE ACCOUNTS
+/// control. `paid` is the plan gate; `more_on` is the saved opt-in.
+fn more_accounts_control(paid: bool, more_on: bool) -> (&'static str, bool, &'static str) {
+    if !paid {
+        ("ALLOW MORE ACCOUNTS", false, "locked · needs a paid plan")
+    } else if more_on {
+        ("MORE ACCOUNTS · ON", true, "paid plan · on")
+    } else {
+        ("ALLOW MORE ACCOUNTS", true, "paid plan detected")
+    }
+}
+
 impl AppView {
     pub fn render_settings(&mut self, window: &mut Window, cx: &mut Context<Self>) -> AnyElement {
         let p = pal();
@@ -85,98 +97,184 @@ impl AppView {
                 },
             ));
         for pr in &self.profiles {
-            let accent = theme::accent_for_slot(pr.slot);
-            cli_body = cli_body.child(
-                div()
-                    .flex()
-                    .items_center()
-                    .gap_2()
-                    .w_full()
-                    .p(px(10.))
-                    .rounded(px(9.))
-                    .bg(hx(p.bg_deep))
-                    .border_1()
-                    .border_color(hx(p.border))
-                    .child(dot(if pr.logged_in { accent } else { p.amber }, false))
-                    .child(
-                        div()
-                            .flex()
-                            .flex_col()
-                            .gap_0p5()
-                            .flex_1()
-                            .min_w_0()
-                            .child(
-                                div()
-                                    .flex()
-                                    .items_center()
-                                    .gap_2()
-                                    .child(
-                                        div()
-                                            .font_weight(FontWeight::SEMIBOLD)
-                                            .text_size(px(12.))
-                                            .text_color(hx(p.text))
-                                            .child({
-                                                let generic = format!("Account {}", pr.slot + 1);
-                                                if pr.name == generic {
-                                                    pr.name.clone()
-                                                } else {
-                                                    format!("Account {} · {}", pr.slot + 1, pr.name)
-                                                }
-                                            }),
-                                    )
-                                    .child(if pr.logged_in {
-                                        pill("LOGGED IN", p.lime, 0.1, p.lime)
-                                    } else if pr.held {
-                                        pill("HELD · SIGNED OUT", p.muted, 0.1, p.muted)
-                                    } else {
-                                        pill("NOT LOGGED IN", p.amber, 0.1, p.amber)
-                                    }),
-                            )
-                            .child(
-                                div()
-                                    .font_family(FONT_MONO)
-                                    .text_size(px(9.5))
-                                    .text_color(hx(p.muted))
-                                    .truncate()
-                                    .child(format!(
-                                        "{} · {}",
-                                        pr.config_dir.to_string_lossy(),
-                                        pr.email.clone().unwrap_or_else(|| {
-                                            if pr.held {
-                                                "login held by account limit".into()
+            let slot = pr.slot;
+            let accent = theme::accent_for_slot(slot);
+            let on = self.settings.account_on(slot);
+            let locked = self.settings.account_locked(slot);
+            let mut row = div()
+                .flex()
+                .items_center()
+                .gap_2()
+                .w_full()
+                .p(px(10.))
+                .rounded(px(9.))
+                .bg(if on { hx(p.bg_deep) } else { hxa(p.bg, 0.55) })
+                .border_1()
+                .border_color(if locked {
+                    hxa(p.amber, 0.4)
+                } else if on {
+                    hx(p.border)
+                } else {
+                    hxa(p.border, 0.45)
+                })
+                .child(dot(
+                    if !on {
+                        p.faint
+                    } else if locked {
+                        p.amber
+                    } else if pr.logged_in {
+                        accent
+                    } else {
+                        p.amber
+                    },
+                    false,
+                ))
+                .child(
+                    div()
+                        .flex()
+                        .flex_col()
+                        .gap_0p5()
+                        .flex_1()
+                        .min_w_0()
+                        .child(
+                            div()
+                                .flex()
+                                .items_center()
+                                .gap_2()
+                                .child(
+                                    div()
+                                        .font_weight(FontWeight::SEMIBOLD)
+                                        .text_size(px(12.))
+                                        .text_color(hx(if on { p.text } else { p.faint }))
+                                        .child({
+                                            let generic = format!("Account {}", slot + 1);
+                                            if pr.name == generic {
+                                                pr.name.clone()
                                             } else {
-                                                "no login yet".into()
+                                                format!("Account {} · {}", slot + 1, pr.name)
                                             }
-                                        })
-                                    )),
-                            ),
+                                        }),
+                                )
+                                .when(!on, |el| {
+                                    el.child(pill("OFF · OPT-IN", p.muted, 0.08, p.border_hi))
+                                })
+                                .when(locked, |el| el.child(pill("LOCKED", p.amber, 0.1, p.amber)))
+                                .child(if pr.logged_in {
+                                    let c = if on { p.lime } else { p.muted };
+                                    pill("LOGGED IN", c, 0.1, c)
+                                } else if pr.held {
+                                    pill("HELD · SIGNED OUT", p.muted, 0.1, p.muted)
+                                } else {
+                                    let c = if on { p.amber } else { p.muted };
+                                    pill("NOT LOGGED IN", c, 0.1, c)
+                                }),
+                        )
+                        .child(
+                            div()
+                                .font_family(FONT_MONO)
+                                .text_size(px(9.5))
+                                .text_color(hx(if on { p.muted } else { p.faint }))
+                                .truncate()
+                                .child(format!(
+                                    "{} · {}",
+                                    pr.config_dir.to_string_lossy(),
+                                    pr.email.clone().unwrap_or_else(|| {
+                                        if pr.held {
+                                            "login held · USE to swap this slot in".into()
+                                        } else {
+                                            "no login yet".into()
+                                        }
+                                    })
+                                )),
+                        ),
+                );
+            if on {
+                if pr.logged_in {
+                    row = row.child(
+                        button_base(format!("acct-hold-{}", slot), "HOLD", p.muted, false)
+                            .on_click(cx.listener(move |this, _, _, cx| {
+                                this.hold_cli_slot(slot, cx);
+                            })),
+                    );
+                } else {
+                    let label = if pr.held { "USE" } else { "SIGN IN" };
+                    row = row.child(
+                        button_base(format!("acct-use-{}", slot), label, accent, true).on_click(
+                            cx.listener(move |this, _, window, cx| {
+                                this.use_cli_slot(slot, window, cx);
+                            }),
+                        ),
+                    );
+                }
+                row = row.child(
+                    button_base(
+                        format!("acct-lock-{}", slot),
+                        if locked { "UNLOCK" } else { "LOCK" },
+                        if locked { p.amber } else { p.muted },
+                        false,
+                    )
+                    .on_click(
+                        cx.listener(move |this, _, _, cx| this.toggle_account_lock(slot, cx)),
                     ),
-            );
+                );
+                row = row.child(
+                    button_base(format!("acct-off-{}", slot), "TURN OFF", p.muted, false).on_click(
+                        cx.listener(move |this, _, _, cx| this.set_account_on(slot, false, cx)),
+                    ),
+                );
+            } else {
+                row = row.child(
+                    button_base(format!("acct-on-{}", slot), "TURN ON", p.cyan, true).on_click(
+                        cx.listener(move |this, _, _, cx| this.set_account_on(slot, true, cx)),
+                    ),
+                );
+            }
+            cli_body = cli_body.child(row);
         }
         let limits = crate::account_limits::effective_limits(&self.settings);
         let paid = crate::account_limits::paid_plan_active();
         let more_on = self.settings.more_accounts && paid;
         let cli_signed = self.profiles.iter().filter(|pr| pr.logged_in).count();
         let desktop_signed = crate::account_limits::desktop_signed_in();
-        let cli_color = if cli_signed < limits.cli { p.lime } else { p.amber };
-        let desk_color = if desktop_signed < limits.desktop { p.lime } else { p.amber };
+        let cli_color = if cli_signed < limits.cli {
+            p.lime
+        } else {
+            p.amber
+        };
+        let desk_color = if desktop_signed < limits.desktop {
+            p.lime
+        } else {
+            p.amber
+        };
+        let (more_label, _more_enabled, more_hint) = more_accounts_control(paid, more_on);
         let more_control: AnyElement = if paid {
-            button_base(
-                "more-accounts-toggle",
-                if more_on {
-                    "MORE ACCOUNTS · ON"
-                } else {
-                    "ALLOW MORE ACCOUNTS"
-                },
-                if more_on { p.lime } else { p.cyan },
-                more_on,
-            )
-            .on_click(cx.listener(|this, _, _, cx| this.toggle_more_accounts(cx)))
-            .into_any_element()
+            div()
+                .flex()
+                .items_center()
+                .gap_2()
+                .child(
+                    button_base(
+                        "more-accounts-toggle",
+                        more_label,
+                        if more_on { p.lime } else { p.cyan },
+                        more_on,
+                    )
+                    .on_click(cx.listener(|this, _, _, cx| this.toggle_more_accounts(cx))),
+                )
+                .child(pill("PAID PLAN", p.lime, 0.1, p.lime))
+                .child(
+                    div()
+                        .font_family(FONT_MONO)
+                        .text_size(px(8.5))
+                        .text_color(hx(p.faint))
+                        .child(more_hint),
+                )
+                .into_any_element()
         } else {
             div()
                 .flex()
                 .items_center()
+                .flex_wrap()
                 .gap_1()
                 .h(px(28.))
                 .px(px(12.))
@@ -191,7 +289,7 @@ impl AppView {
                         .font_weight(FontWeight::SEMIBOLD)
                         .text_size(px(11.))
                         .text_color(hx(p.muted))
-                        .child("ALLOW MORE ACCOUNTS"),
+                        .child(more_label),
                 )
                 .child(
                     div()
@@ -200,6 +298,13 @@ impl AppView {
                         .text_color(hx(p.faint))
                         .child("PAID PLAN"),
                 )
+                .child(
+                    div()
+                        .font_family(FONT_MONO)
+                        .text_size(px(8.5))
+                        .text_color(hx(p.amber))
+                        .child(more_hint),
+                )
                 .into_any_element()
         };
         let limit_note = if paid {
@@ -278,8 +383,33 @@ impl AppView {
                 .text_size(px(9.5))
                 .text_color(hx(p.muted))
                 .whitespace_normal()
-                .child(format!("Each account slot runs its own CLI process with its own FREEBUFF_CONFIG_DIR. Account 1 uses your existing profile. Accounts 2–{} use separate profiles and ask for login on first start.", MAX_PROFILES)),
+                .child(format!(
+                    "Any slot 1–{} can be on. At most {} accounts on at once (free plan: 2 CLI + 1 desktop signed in). HOLD signs a slot out and keeps its login safe; USE or SIGN IN swaps it in and holds the lowest idle slot. LOCK keeps an account from starting or getting messages until you UNLOCK it. Each slot runs its own CLI process with its own FREEBUFF_CONFIG_DIR.",
+                    MAX_PROFILES, config::MAX_ENABLED_ACCOUNTS
+                )),
         );
+        if desktop_signed > limits.desktop {
+            cli_body = cli_body.child(
+                div()
+                    .w_full()
+                    .p(px(10.))
+                    .rounded(px(9.))
+                    .bg(hxa(p.amber, 0.08))
+                    .border_1()
+                    .border_color(hxa(p.amber, 0.35))
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(9.5))
+                            .text_color(hx(p.amber))
+                            .whitespace_normal()
+                            .child(format!(
+                                "Freebuff Desktop has {} accounts signed in (limit {}). Sign out extra accounts in Freebuff Desktop (Settings → Account) to stay within the plan.",
+                                desktop_signed, limits.desktop
+                            )),
+                    ),
+            );
+        }
         if let Some(msg) = install_msg {
             let color = if msg.starts_with("err:") {
                 p.rose
@@ -1241,7 +1371,9 @@ impl AppView {
             p.violet,
             notify_body.into_any_element(),
         ));
-        scroll = scroll.child(self.checkup_card(window, cx));
+        if self.settings_advanced {
+            scroll = scroll.child(self.checkup_card(window, cx));
+        }
 
         // ---------------------------------------------------------------- Themes
         let mut theme_row = div().flex().gap_3().w_full().flex_wrap();
@@ -1587,10 +1719,50 @@ impl AppView {
             p.amber,
             queue_body.into_any_element(),
         ));
-        scroll = scroll.child(self.templates_card(window, cx));
-        scroll = scroll.child(self.budgets_card(window, cx));
-        scroll = scroll.child(self.rules_card(window, cx));
-        scroll = scroll.child(self.backup_card(window, cx));
+        let adv_label = if self.settings_advanced {
+            "HIDE ADVANCED"
+        } else {
+            "SHOW ADVANCED"
+        };
+        scroll = scroll.child(card(
+            "ADVANCED",
+            "templates, budgets, rules, backup, checkup and shortcuts",
+            p.muted,
+            div()
+                .flex()
+                .flex_wrap()
+                .items_center()
+                .gap_3()
+                .w_full()
+                .child(
+                    div()
+                        .flex_1()
+                        .min_w(px(150.))
+                        .font_family(FONT_MONO)
+                        .text_size(px(9.5))
+                        .text_color(hx(p.muted))
+                        .whitespace_normal()
+                        .child(if self.settings_advanced {
+                            "Advanced cards are shown below."
+                        } else {
+                            "Hidden to keep CONFIG simple. Open this only when you need templates, budgets, rules, backup, checkup or shortcuts."
+                        }),
+                )
+                .child(
+                    button_base("settings-advanced-toggle", adv_label, p.cyan, false)
+                        .on_click(cx.listener(|this, _, _, cx| {
+                            this.settings_advanced = !this.settings_advanced;
+                            cx.notify();
+                        })),
+                )
+                .into_any_element(),
+        ));
+        if self.settings_advanced {
+            scroll = scroll.child(self.templates_card(window, cx));
+            scroll = scroll.child(self.budgets_card(window, cx));
+            scroll = scroll.child(self.rules_card(window, cx));
+            scroll = scroll.child(self.backup_card(window, cx));
+        }
 
         // ---------------------------------------------------------------- About
         let copy_diag = button_base("copy-diagnostics", "COPY DIAGNOSTICS", p.cyan, false)
@@ -1640,9 +1812,11 @@ impl AppView {
                             ),
                     ),
             );
-        about_body = about_body.child(section_label("SHORTCUTS", p.muted));
-        for (key, title) in actions::shortcut_rows() {
-            about_body = about_body.child(key_value(title, actions::pretty_key(key), p.cyan));
+        if self.settings_advanced {
+            about_body = about_body.child(section_label("SHORTCUTS", p.muted));
+            for (key, title) in actions::shortcut_rows() {
+                about_body = about_body.child(key_value(title, actions::pretty_key(key), p.cyan));
+            }
         }
         about_body = about_body.child(
             div()
@@ -1677,6 +1851,22 @@ impl AppView {
                         .items_center()
                         .gap_2()
                         .child(icon(IconName::Settings, p.muted, 14.))
+                        .child(
+                            button_base(
+                                "settings-advanced-top",
+                                if self.settings_advanced {
+                                    "HIDE ADVANCED"
+                                } else {
+                                    "ADVANCED"
+                                },
+                                p.cyan,
+                                false,
+                            )
+                            .on_click(cx.listener(|this, _, _, cx| {
+                                this.settings_advanced = !this.settings_advanced;
+                                cx.notify();
+                            })),
+                        )
                         .child(pill("ENTER OR SAVE TO APPLY", p.muted, 0.08, p.border_hi))
                         .into_any_element(),
                 ),
@@ -1804,8 +1994,7 @@ fn do_cli_update(manifest: &crate::cli_release::CliRelease) -> String {
             let _ = std::fs::copy(&wasm, dir.join("tree-sitter.wasm"));
         }
         crate::cli_release::swap_with_prev(&new_bin, &cli_bin)?;
-        use std::os::unix::fs::PermissionsExt;
-        let _ = std::fs::set_permissions(&cli_bin, std::fs::Permissions::from_mode(0o755));
+        crate::platform::make_executable(&cli_bin);
         let _ = std::fs::remove_file(config::buffdeck_home().join("cli_version.json"));
         Ok(format!(
             "ok: Freebuff CLI v{} installed; the old binary is kept as freebuff.prev.",
@@ -3887,3 +4076,28 @@ impl AppView {
         .into_any_element()
     }
 }
+
+#[cfg(test)]
+mod tests {
+    use super::more_accounts_control;
+
+    #[test]
+    fn more_accounts_control_locks_free_and_shows_paid_state() {
+        let (label, enabled, hint) = more_accounts_control(false, false);
+        assert_eq!(label, "ALLOW MORE ACCOUNTS");
+        assert!(!enabled, "free plan control must be disabled");
+        assert!(hint.contains("paid plan"), "hint is {hint}");
+        // A saved opt-in cannot unlock a free plan.
+        let (_, enabled, _) = more_accounts_control(false, true);
+        assert!(!enabled);
+        // Paid plan: the control is enabled and names the paid state.
+        let (label, enabled, hint) = more_accounts_control(true, false);
+        assert_eq!(label, "ALLOW MORE ACCOUNTS");
+        assert!(enabled);
+        assert!(hint.contains("paid plan"), "hint is {hint}");
+        let (label, enabled, hint) = more_accounts_control(true, true);
+        assert_eq!(label, "MORE ACCOUNTS · ON");
+        assert!(enabled);
+        assert!(hint.contains("paid plan"), "hint is {hint}");
+    }
+}
diff --git a/src/views_stats.rs b/src/views_stats.rs
index ef8d211..49a1e42 100644
--- a/src/views_stats.rs
+++ b/src/views_stats.rs
@@ -1,15 +1,15 @@
 use gpui_kit::prelude::FluentBuilder as _;
 use gpui_kit::*;
 
-use crate::app::{AppView, OUTER_PAD};
+use crate::app::AppView;
 use crate::charts::{Slice, area_chart, donut_card_body, hbar_rows, vbar_chart};
-use crate::theme::{accent_for_slot, hx, pal};
+use crate::theme::{accent_for_slot, hsa, hx, hxa, pal};
 use crate::util::*;
-use crate::views_common::{card, page_header};
+use crate::views_common::{PAGE_PAD_X, PAGE_PAD_Y, SECTION_GAP, card, page_header};
 use crate::widgets::*;
 
 impl AppView {
-    pub fn render_stats(&mut self, _window: &mut Window, _cx: &mut Context<Self>) -> AnyElement {
+    pub fn render_stats(&mut self, window: &mut Window, _cx: &mut Context<Self>) -> AnyElement {
         let p = pal();
         // The scan worker always builds 14 days of charts. For another range,
         // rebuild from the current chats when the range or the chat list changes.
@@ -27,28 +27,36 @@ impl AppView {
         let profiles = self.profiles.clone();
 
         let desktop_n = self.chats.iter().filter(|c| c.is_desktop()).count();
-        let mut range_row = div().flex().items_center().gap_1();
+        let mut range_row = div()
+            .flex()
+            .items_center()
+            .gap_1()
+            .p(px(2.))
+            .rounded(px(999.))
+            .bg(hx(p.bg_deep))
+            .border_1()
+            .border_color(hx(p.border));
         for d in [7u32, 14, 30] {
             let active = days == d;
             range_row = range_row.child(
                 div()
                     .id(format!("stats-range-{}", d))
                     .h(px(22.))
-                    .px(px(8.))
+                    .px(px(11.))
                     .rounded(px(999.))
                     .flex()
                     .items_center()
                     .cursor_pointer()
-                    .border_1()
                     .when(active, |el| {
-                        el.bg(crate::theme::hxa(p.cyan, 0.16))
-                            .border_color(crate::theme::hxa(p.cyan, 0.6))
-                    })
-                    .when(!active, |el| {
-                        el.bg(hx(p.bg_deep))
-                            .border_color(hx(p.border))
-                            .hover(|s| s.border_color(crate::theme::hxa(p.cyan, 0.45)))
+                        el.bg(linear_gradient(
+                            135.,
+                            linear_color_stop(hsa(p.cyan, 0.32), 0.),
+                            linear_color_stop(hsa(p.violet, 0.28), 1.),
+                        ))
+                        .border_1()
+                        .border_color(hxa(p.cyan, 0.7))
                     })
+                    .when(!active, |el| el.hover(|s| s.bg(hxa(p.cyan, 0.10))))
                     .on_click(_cx.listener(move |this, _, _, cx| {
                         if this.stats_days != d {
                             this.stats_days = d;
@@ -63,9 +71,9 @@ impl AppView {
                     .child(
                         div()
                             .font_family(FONT_MONO)
-                            .font_weight(FontWeight::SEMIBOLD)
-                            .text_size(px(9.5))
-                            .text_color(hx(if active { p.cyan } else { p.muted }))
+                            .font_weight(FontWeight::BOLD)
+                            .text_size(px(10.))
+                            .text_color(hx(if active { p.text } else { p.muted }))
                             .whitespace_nowrap()
                             .child(format!("{}D", d)),
                     ),
@@ -149,21 +157,32 @@ impl AppView {
             div()
                 .flex()
                 .flex_col()
-                .gap_0p5()
-                .min_w(px(118.))
+                .gap_1()
+                .min_w(px(132.))
+                .flex_1()
+                .p(px(10.))
+                .rounded(px(11.))
+                .bg(linear_gradient(
+                    160.,
+                    linear_color_stop(hsa(color, 0.13), 0.),
+                    linear_color_stop(hsa(p.card, 0.0), 1.),
+                ))
+                .border_1()
+                .border_color(hxa(color, 0.22))
                 .child(
                     div()
-                        .font_family(FONT_MONO)
-                        .text_size(px(8.5))
-                        .text_color(hx(p.muted))
-                        .child(label),
+                        .flex()
+                        .items_center()
+                        .gap_1()
+                        .child(dot(color, false))
+                        .child(section_label(label, p.muted)),
                 )
                 .child(
                     div()
                         .font_family(FONT_MONO)
-                        .font_weight(FontWeight::SEMIBOLD)
-                        .text_size(px(12.))
-                        .text_color(hx(color))
+                        .font_weight(FontWeight::BOLD)
+                        .text_size(px(13.))
+                        .text_color(hx(p.text))
                         .truncate()
                         .child(value),
                 )
@@ -215,10 +234,7 @@ impl AppView {
                     ))
                     .child(digest_cell(
                         "MESSAGES",
-                        format!(
-                            "{} answered · {} waiting · {} dropped",
-                            digest.answered, digest.waiting, digest.dropped
-                        ),
+                        format!("{} answered", digest.answered),
                         p.blue,
                     )),
             )
@@ -229,17 +245,10 @@ impl AppView {
                     .gap_2()
                     .w_full()
                     .child(copy_btn)
-                    .child(
-                        div()
-                            .font_family(FONT_MONO)
-                            .text_size(px(9.))
-                            .text_color(hx(p.faint))
-                            .whitespace_normal()
-                            .child(format!(
-                                "Local day {} · answered and dropped count today; waiting counts all pending messages.",
-                                today
-                            )),
-                    ),
+                    .child(hint_line(&format!(
+                        "Today ({}) counts answered and dropped messages. {} waiting now.",
+                        today, digest.waiting
+                    ))),
             )
             .into_any_element();
 
@@ -301,7 +310,7 @@ impl AppView {
 
         scroll = scroll.child(card(
             "TODAY DIGEST",
-            &format!("local day {} · {}-day window", today, days),
+            &format!("today · last {} days", days),
             p.lime,
             digest_card,
         ));
@@ -372,7 +381,7 @@ impl AppView {
                                         .items_center()
                                         .gap_2()
                                         .font_family(FONT_MONO)
-                                        .text_size(px(9.))
+                                        .text_size(px(10.))
                                         .text_color(hx(p.muted))
                                         .child("CREDITS PER DAY · estimate")
                                         .child(format!("· {:.2} total", credit_total)),
@@ -387,7 +396,7 @@ impl AppView {
                                 .items_center()
                                 .gap_3()
                                 .font_family(FONT_MONO)
-                                .text_size(px(9.5))
+                                .text_size(px(10.))
                                 .text_color(hx(p.muted))
                                 .child(format!(
                                     "today {} tokens · {} messages",
@@ -399,12 +408,19 @@ impl AppView {
                         .into_any_element()
                     },
                 )))
-                .child(div().w(px(430.)).flex_none().child(card(
-                    "TOOLS MIX",
-                    "which tools do the most work",
-                    p.violet,
-                    tools_donut,
-                ))),
+                .child(
+                    div()
+                        .w(relative(0.36))
+                        .min_w(px(250.))
+                        .max_w(px(430.))
+                        .flex_none()
+                        .child(card(
+                            "TOOLS MIX",
+                            "which tools do the most work",
+                            p.violet,
+                            tools_donut,
+                        )),
+                ),
         );
 
         // Row 2: account split + projects.
@@ -439,7 +455,7 @@ impl AppView {
         let accounts_body: AnyElement = if account_rows.is_empty() {
             empty_state(
                 "NO ACCOUNT DATA",
-                "Chats from every account show up here.",
+                "Start a chat in any account to see its tokens and tools here.",
                 p.muted,
             )
             .into_any_element()
@@ -473,11 +489,15 @@ impl AppView {
                     .w_full()
                     .px(px(10.))
                     .py(px(7.))
-                    .rounded(px(9.))
-                    .bg(hx(p.bg_deep))
+                    .rounded(px(10.))
+                    .bg(linear_gradient(
+                        90.,
+                        linear_color_stop(hsa(accent, 0.12), 0.),
+                        linear_color_stop(hsa(p.bg_deep, 0.0), 1.),
+                    ))
                     .border_1()
                     .border_color(hx(p.border))
-                    .child(dot(accent, false))
+                    .child(dot(accent, true))
                     .child(
                         div()
                             .flex_1()
@@ -533,7 +553,7 @@ impl AppView {
                             .child(
                                 div()
                                     .font_family(FONT_MONO)
-                                    .text_size(px(8.5))
+                                    .text_size(px(10.))
                                     .text_color(hx(color))
                                     .whitespace_nowrap()
                                     .child(format!(
@@ -599,12 +619,19 @@ impl AppView {
                 .gap_3()
                 .w_full()
                 .flex_none()
-                .child(div().w(px(430.)).flex_none().child(card(
-                    "ACCOUNT SPLIT",
-                    "prompt tokens per account",
-                    p.cyan,
-                    accounts_body,
-                )))
+                .child(
+                    div()
+                        .w(relative(0.36))
+                        .min_w(px(250.))
+                        .max_w(px(430.))
+                        .flex_none()
+                        .child(card(
+                            "ACCOUNT SPLIT",
+                            "prompt tokens per account",
+                            p.cyan,
+                            accounts_body,
+                        )),
+                )
                 .child(div().flex_1().min_w_0().child(card(
                     "PROJECTS BY TOKENS",
                     "where the work happens",
@@ -671,7 +698,7 @@ impl AppView {
                         .items_center()
                         .gap_3()
                         .font_family(FONT_MONO)
-                        .text_size(px(9.5))
+                        .text_size(px(10.))
                         .text_color(hx(p.muted))
                         .child(format!("{} → {}", fmt_k(first), fmt_k(last)))
                         .child(format!("· peak {}", fmt_k(peak)))
@@ -731,12 +758,19 @@ impl AppView {
                     p.pink,
                     ctx_body,
                 )))
-                .child(div().w(px(430.)).flex_none().child(card(
-                    "TOOL BREAKDOWN",
-                    "total calls per tool",
-                    p.cyan,
-                    tool_rows_body,
-                ))),
+                .child(
+                    div()
+                        .w(relative(0.36))
+                        .min_w(px(250.))
+                        .max_w(px(430.))
+                        .flex_none()
+                        .child(card(
+                            "TOOL BREAKDOWN",
+                            "total calls per tool",
+                            p.cyan,
+                            tool_rows_body,
+                        )),
+                ),
         );
 
         // Compact daily activity strip (one small chart, not three).
@@ -748,23 +782,43 @@ impl AppView {
             vbar_chart(tools_day, days_labels, p.violet, 84., 5.).into_any_element(),
         )));
 
+        let compact = f32::from(window.viewport_size().width) < 780.0;
+        let mut header_right = Some(header_right);
         let mut root = div()
             .flex_1()
             .min_h_0()
             .w_full()
             .flex()
             .flex_col()
-            .px(px(OUTER_PAD + 4.))
-            .pt(px(14.))
+            .px(px(PAGE_PAD_X))
+            .pt(px(PAGE_PAD_Y))
             .child(page_header(
                 "STATS",
                 "tokens, tools, sessions and context for every account and the Freebuff desktop app",
                 p.cyan,
-                Some(header_right.into_any_element()),
-            ))
-            .child(kpis);
+                if compact {
+                    None
+                } else {
+                    header_right.take().map(|r| r.into_any_element())
+                },
+            ));
+        if let Some(r) = header_right {
+            root = root.child(
+                div()
+                    .flex()
+                    .flex_wrap()
+                    .items_center()
+                    .gap_2()
+                    .w_full()
+                    .pt(px(8.))
+                    .child(r),
+            );
+        }
+        root = root.child(kpis);
         if any_budget {
-            root = root.child(div().h(px(10.)).flex_none()).child(budget_strip);
+            root = root
+                .child(div().h(px(SECTION_GAP)).flex_none())
+                .child(budget_strip);
         }
         root.child(div().h(px(12.)).flex_none())
             .child(scroll)
@@ -792,11 +846,15 @@ fn budget_bar(label: &str, text: &str, frac: f32, color: u32) -> Div {
         .gap_1()
         .w_full()
         .px(px(12.))
-        .py(px(8.))
-        .rounded(px(10.))
-        .bg(hx(p.card))
+        .py(px(9.))
+        .rounded(px(11.))
+        .bg(linear_gradient(
+            120.,
+            linear_color_stop(hsa(color, 0.10), 0.),
+            linear_color_stop(hsa(p.card, 0.0), 1.),
+        ))
         .border_1()
-        .border_color(hx(p.border))
+        .border_color(hxa(color, 0.28))
         .child(
             div()
                 .flex()
@@ -808,7 +866,7 @@ fn budget_bar(label: &str, text: &str, frac: f32, color: u32) -> Div {
                 .child(
                     div()
                         .font_family(FONT_MONO)
-                        .text_size(px(9.5))
+                        .text_size(px(10.))
                         .text_color(hx(color))
                         .whitespace_nowrap()
                         .child(text.to_string()),
diff --git a/src/widgets.rs b/src/widgets.rs
index 0c08bde..7409863 100644
--- a/src/widgets.rs
+++ b/src/widgets.rs
@@ -2,11 +2,31 @@ use gpui_kit::assets::IconName;
 use gpui_kit::component::Icon;
 use gpui_kit::*;
 
-use crate::theme::{hx, hxa, pal};
+use crate::theme::{hsa, hx, hxa, mix, pal};
 
 pub const FONT_UI: &str = "Adwaita Sans";
 pub const FONT_MONO: &str = "JetBrainsMono Nerd Font";
 
+/// Two-stop accent gradient helper (slightly lighter to slightly deeper accent).
+pub fn accent_gradient(accent: u32) -> Background {
+    let light = mix(accent, 0xFFFFFF, 0.16);
+    let deep = mix(accent, 0x000000, 0.14);
+    linear_gradient(
+        135.,
+        linear_color_stop(hsa(light, 1.0), 0.),
+        linear_color_stop(hsa(deep, 1.0), 1.),
+    )
+}
+
+/// Soft two-stop tint gradient for surfaces and pills.
+pub fn tint_gradient(color: u32, from: f32, to: f32) -> Background {
+    linear_gradient(
+        135.,
+        linear_color_stop(hsa(color, from), 0.),
+        linear_color_stop(hsa(color, to), 1.),
+    )
+}
+
 pub fn pill(text: impl Into<SharedString>, fg: u32, bg_alpha: f32, bg_color: u32) -> Div {
     let sc = crate::scale::current();
     div()
@@ -14,9 +34,13 @@ pub fn pill(text: impl Into<SharedString>, fg: u32, bg_alpha: f32, bg_color: u32
         .items_center()
         .gap_1()
         .h(px(crate::scale::hit_height(crate::scale::scale(20., sc))))
-        .px(px(crate::scale::scale(8., sc)))
+        .px(px(crate::scale::scale(9., sc)))
         .rounded(px(999.))
-        .bg(hxa(bg_color, bg_alpha))
+        .bg(tint_gradient(
+            bg_color,
+            (bg_alpha * 1.15).min(1.0),
+            (bg_alpha * 0.45).min(1.0),
+        ))
         .text_color(hx(fg))
         .font_family(FONT_MONO)
         .font_weight(FontWeight::SEMIBOLD)
@@ -24,23 +48,45 @@ pub fn pill(text: impl Into<SharedString>, fg: u32, bg_alpha: f32, bg_color: u32
         .whitespace_nowrap()
         .child(text.into())
         .border_1()
-        .border_color(hxa(bg_color, 0.45))
+        .border_color(hxa(bg_color, 0.55))
 }
 
 pub fn dot(color: u32, glow: bool) -> Div {
-    let base = div()
-        .flex()
-        .items_center()
-        .justify_center()
-        .size(px(if glow { 12. } else { 8. }))
-        .rounded(px(999.));
     if glow {
-        base.border_1()
-            .border_color(hxa(color, 0.9))
-            .bg(hxa(color, 0.28))
-            .child(div().size(px(5.)).rounded(px(999.)).bg(hx(color)))
+        div()
+            .flex()
+            .items_center()
+            .justify_center()
+            .size(px(14.))
+            .rounded(px(999.))
+            .border_1()
+            .border_color(hxa(color, 0.85))
+            .bg(hxa(color, 0.22))
+            .child(
+                div()
+                    .flex()
+                    .items_center()
+                    .justify_center()
+                    .size(px(8.))
+                    .rounded(px(999.))
+                    .bg(hxa(color, 0.3))
+                    .child(div().size(px(5.)).rounded(px(999.)).bg(hx(color))),
+            )
     } else {
-        base.bg(hx(color))
+        div()
+            .flex()
+            .items_center()
+            .justify_center()
+            .size(px(14.))
+            .rounded(px(999.))
+            .child(
+                div()
+                    .size(px(8.))
+                    .rounded(px(999.))
+                    .bg(hx(color))
+                    .border_1()
+                    .border_color(hxa(color, 0.35)),
+            )
     }
 }
 
@@ -71,9 +117,9 @@ pub fn button_base(
         .items_center()
         .justify_center()
         .gap_1()
-        .h(px(crate::scale::hit_height(crate::scale::scale(28., sc))))
-        .px(px(crate::scale::scale(12., sc)))
-        .rounded(px(7.))
+        .h(px(crate::scale::hit_height(crate::scale::scale(30., sc))))
+        .px(px(crate::scale::scale(13., sc)))
+        .rounded(px(9.))
         .cursor_pointer()
         .font_family(FONT_MONO)
         .font_weight(FontWeight::SEMIBOLD)
@@ -82,16 +128,19 @@ pub fn button_base(
         .border_1();
     let label: SharedString = label.into();
     if filled {
-        base.bg(hx(accent))
+        let hover_bg = mix(accent, 0xFFFFFF, 0.12);
+        base.bg(accent_gradient(accent))
             .text_color(hx(p.bg_deep))
-            .border_color(hx(accent))
-            .hover(|s| s.bg(hxa(accent, 0.86)))
+            .border_color(hx(mix(accent, 0xFFFFFF, 0.25)))
+            .hover(move |s| s.bg(hx(hover_bg)))
             .child(label)
     } else {
-        base.bg(hxa(accent, 0.09))
+        let hover_from = 0.34;
+        let hover_to = 0.16;
+        base.bg(tint_gradient(accent, 0.16, 0.05))
             .text_color(hx(accent))
-            .border_color(hxa(accent, 0.6))
-            .hover(|s| s.bg(hxa(accent, 0.28)))
+            .border_color(hxa(accent, 0.55))
+            .hover(move |s| s.bg(tint_gradient(accent, hover_from, hover_to)))
             .child(label)
     }
 }
@@ -104,27 +153,32 @@ pub fn icon_btn(id: impl Into<ElementId>, name: IconName, color: u32) -> Statefu
         .items_center()
         .justify_center()
         .size(px(crate::scale::hit_height(crate::scale::scale(24., sc))))
-        .rounded(px(6.))
+        .rounded(px(7.))
         .cursor_pointer()
-        .hover(|s| s.bg(hxa(color, 0.24)))
+        .hover(|s| s.bg(hxa(color, 0.26)))
         .child(icon(name, color, 13.))
 }
 
-/// Thin progress bar.
+/// Thin progress bar with a gradient fill.
 pub fn progress(frac: f32, color: u32, height: f32) -> Div {
     let p = pal();
     let f = frac.clamp(0.0, 1.0);
+    let light = mix(color, 0xFFFFFF, 0.22);
     div()
         .w_full()
         .h(px(height))
         .rounded(px(999.))
-        .bg(hxa(p.border_hi, 0.45))
+        .bg(hxa(p.border_hi, 0.35))
         .child(
             div()
                 .h(px(height))
                 .w(relative(f))
                 .rounded(px(999.))
-                .bg(hx(color)),
+                .bg(linear_gradient(
+                    90.,
+                    linear_color_stop(hsa(light, 1.0), 0.),
+                    linear_color_stop(hsa(color, 1.0), 1.),
+                )),
         )
 }
 
@@ -169,26 +223,36 @@ pub fn kpi(
         .flex_col()
         .gap_1()
         .flex_1()
-        .min_w(px(150.))
+        .min_w(px(160.))
         .px(px(16.))
-        .py(px(13.))
-        .rounded(px(12.))
-        .bg(hx(p.card))
+        .py(px(14.))
+        .rounded(px(16.))
+        .bg(linear_gradient(
+            160.,
+            linear_color_stop(hsa(mix(accent, p.card, 0.82), 1.0), 0.),
+            linear_color_stop(hsa(p.card, 1.0), 1.0),
+        ))
         .border_1()
-        .border_color(hxa(accent, 0.28))
+        .border_color(hxa(accent, 0.32))
         .child(
             div()
                 .flex()
                 .items_center()
                 .gap_2()
-                .child(div().w(px(3.)).h(px(12.)).rounded(px(999.)).bg(hx(accent)))
+                .child(
+                    div()
+                        .w(px(3.))
+                        .h(px(12.))
+                        .rounded(px(999.))
+                        .bg(accent_gradient(accent)),
+                )
                 .child(section_label(label.to_uppercase(), p.muted)),
         )
         .child(
             div()
                 .font_family(FONT_MONO)
                 .font_weight(FontWeight::BOLD)
-                .text_size(px(24.))
+                .text_size(px(27.))
                 .text_color(hx(p.text))
                 .child(value.into()),
         );
@@ -197,13 +261,25 @@ pub fn kpi(
             div()
                 .font_family(FONT_MONO)
                 .text_size(px(10.))
-                .text_color(hx(p.muted))
+                .text_color(hx(p.text_soft))
                 .child(sub),
         );
     }
     el
 }
 
+/// Small muted hint line under a control or empty state. Wraps on narrow windows.
+pub fn hint_line(text: &str) -> Div {
+    let p = pal();
+    div()
+        .font_family(FONT_MONO)
+        .text_size(px(10.))
+        .text_color(hx(p.muted))
+        .whitespace_normal()
+        .min_w_0()
+        .child(text.to_string())
+}
+
 pub fn empty_state(title: &str, sub: &str, accent: u32) -> Div {
     let p = pal();
     div()
@@ -211,8 +287,29 @@ pub fn empty_state(title: &str, sub: &str, accent: u32) -> Div {
         .flex_col()
         .items_center()
         .justify_center()
-        .gap_2()
+        .gap_3()
         .p(px(24.))
+        .w_full()
+        .min_w_0()
+        .child(
+            div()
+                .flex()
+                .items_center()
+                .justify_center()
+                .flex_none()
+                .size(px(40.))
+                .rounded(px(999.))
+                .border_1()
+                .border_color(hxa(accent, 0.55))
+                .bg(hxa(accent, 0.10))
+                .child(
+                    div()
+                        .w(px(4.))
+                        .h(px(16.))
+                        .rounded(px(999.))
+                        .bg(accent_gradient(accent)),
+                ),
+        )
         .child(
             div()
                 .font_family(FONT_MONO)
@@ -223,9 +320,13 @@ pub fn empty_state(title: &str, sub: &str, accent: u32) -> Div {
         )
         .child(
             div()
+                .w_full()
+                .max_w(px(340.))
+                .min_w_0()
                 .text_size(px(12.))
-                .text_color(hx(p.muted))
+                .text_color(hx(p.text_soft))
                 .text_center()
+                .whitespace_normal()
                 .child(sub.to_string()),
         )
 }
diff --git a/src/xpc.rs b/src/xpc.rs
new file mode 100644
index 0000000..1ebb268
--- /dev/null
+++ b/src/xpc.rs
@@ -0,0 +1,321 @@
+//! Cross-PC coordination helpers: one coordinator lease and per-peer bus
+//! cursors. No network code here: the control layer wires these into signed
+//! LAN requests. The lease is local state that is also published on the bus
+//! (topic `coordinator`) so paired PCs converge on the same holder.
+
+use serde::{Deserialize, Serialize};
+use std::fs;
+use std::path::PathBuf;
+use std::sync::Mutex;
+
+static XPC_LOCK: Mutex<()> = Mutex::new(());
+
+/// Default coordinator lease length (30 s, renewed by the holder every ~10 s).
+pub const LEASE_TTL_MS: i64 = 30_000;
+
+#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
+pub struct CoordinatorLease {
+    #[serde(default)]
+    pub owner: String,
+    #[serde(default)]
+    pub until_ms: i64,
+}
+
+#[derive(Clone, Debug, Default, Serialize, Deserialize)]
+struct CursorFile {
+    #[serde(default)]
+    peers: std::collections::BTreeMap<String, u64>,
+}
+
+pub fn lease_path() -> PathBuf {
+    crate::config::buffdeck_home().join("coordinator.json")
+}
+
+pub fn cursors_path() -> PathBuf {
+    crate::config::buffdeck_home().join("peer_cursors.json")
+}
+
+fn write_private(path: &PathBuf, body: &str) -> Result<(), String> {
+    if let Some(parent) = path.parent() {
+        fs::create_dir_all(parent).map_err(|e| e.to_string())?;
+    }
+    let tmp = path.with_extension(format!("tmp.{}", std::process::id()));
+    fs::write(&tmp, body.as_bytes()).map_err(|e| e.to_string())?;
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::PermissionsExt;
+        let _ = fs::set_permissions(&tmp, fs::Permissions::from_mode(0o600));
+    }
+    fs::rename(&tmp, path).map_err(|e| {
+        let _ = fs::remove_file(&tmp);
+        e.to_string()
+    })
+}
+
+fn clean_owner(raw: &str) -> String {
+    raw.trim().chars().take(80).collect()
+}
+
+/// Load the stored coordinator lease, if any.
+pub fn load_lease() -> Option<CoordinatorLease> {
+    let text = fs::read_to_string(lease_path()).ok()?;
+    let lease: CoordinatorLease = serde_json::from_str(&text).ok()?;
+    if lease.owner.trim().is_empty() {
+        None
+    } else {
+        Some(lease)
+    }
+}
+
+fn save_lease(lease: &CoordinatorLease) -> Result<(), String> {
+    let body = serde_json::to_string_pretty(lease).map_err(|e| e.to_string())?;
+    write_private(&lease_path(), &body)
+}
+
+/// True while the lease holder still owns the role at `now`.
+pub fn lease_active(lease: Option<&CoordinatorLease>, now: i64) -> bool {
+    lease.is_some_and(|l| !l.owner.trim().is_empty() && l.until_ms > now)
+}
+
+/// Who may claim or renew now: anyone when the lease is free or expired,
+/// or the current holder. When `owner` matches the stored holder it is true.
+pub fn can_claim(lease: Option<&CoordinatorLease>, owner: &str, now: i64) -> bool {
+    let owner = clean_owner(owner);
+    if owner.is_empty() {
+        return false;
+    }
+    match lease {
+        Some(l) if lease_active(Some(l), now) => clean_owner(&l.owner) == owner,
+        _ => true,
+    }
+}
+
+/// Claim the coordinator role: succeeds when the lease is free or expired,
+/// or when the caller already holds it (then it renews). Returns the lease.
+pub fn claim(owner: &str, now: i64, ttl_ms: i64) -> Result<CoordinatorLease, String> {
+    let _guard = XPC_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let owner = clean_owner(owner);
+    if owner.is_empty() {
+        return Err("coordinator needs an owner name".into());
+    }
+    let ttl = ttl_ms.max(1_000);
+    let cur = load_lease();
+    if !can_claim(cur.as_ref(), &owner, now) {
+        let holder = cur
+            .as_ref()
+            .map(|l| l.owner.clone())
+            .unwrap_or_else(|| "another PC".into());
+        return Err(format!("coordinator is held by {}", holder));
+    }
+    let lease = CoordinatorLease {
+        owner,
+        until_ms: now.saturating_add(ttl),
+    };
+    save_lease(&lease)?;
+    Ok(lease)
+}
+
+/// Renew a held lease. Refused when another active holder owns it.
+pub fn renew(owner: &str, now: i64, ttl_ms: i64) -> Result<CoordinatorLease, String> {
+    let _guard = XPC_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let owner = clean_owner(owner);
+    let cur = load_lease();
+    let Some(cur) = cur else {
+        return Err("no coordinator lease; claim first".into());
+    };
+    if clean_owner(&cur.owner) != owner {
+        return Err(format!("coordinator is held by {}", cur.owner));
+    }
+    let lease = CoordinatorLease {
+        owner,
+        until_ms: now.saturating_add(ttl_ms.max(1_000)),
+    };
+    save_lease(&lease)?;
+    Ok(lease)
+}
+
+/// Release the lease if `owner` holds it. True when a lease was released.
+pub fn release(owner: &str, now: i64) -> bool {
+    let _guard = XPC_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let owner = clean_owner(owner);
+    let Some(cur) = load_lease() else {
+        return false;
+    };
+    if clean_owner(&cur.owner) != owner || !lease_active(Some(&cur), now) {
+        return false;
+    }
+    let _ = fs::remove_file(lease_path());
+    true
+}
+
+/// Merge a lease heard on the bus: keep whichever has the later `until_ms`
+/// for an active lease (or adopt a newer expiry). Returns true when saved.
+pub fn apply_remote_lease(incoming: &CoordinatorLease, now: i64) -> bool {
+    let _guard = XPC_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let incoming = CoordinatorLease {
+        owner: clean_owner(&incoming.owner),
+        until_ms: incoming.until_ms,
+    };
+    if incoming.owner.is_empty() || incoming.until_ms <= now {
+        return false;
+    }
+    let cur = load_lease();
+    if cur
+        .as_ref()
+        .is_some_and(|c| lease_active(Some(c), now) && c.until_ms >= incoming.until_ms)
+    {
+        return false;
+    }
+    save_lease(&incoming).is_ok()
+}
+
+fn load_cursors() -> CursorFile {
+    fs::read_to_string(cursors_path())
+        .ok()
+        .and_then(|t| serde_json::from_str::<CursorFile>(&t).ok())
+        .unwrap_or_default()
+}
+
+fn save_cursors(c: &CursorFile) -> Result<(), String> {
+    let body = serde_json::to_string_pretty(c).map_err(|e| e.to_string())?;
+    write_private(&cursors_path(), &body)
+}
+
+/// Last bus sequence pulled from `peer` (0 when never pulled).
+pub fn cursor_for(peer: &str) -> u64 {
+    let _guard = XPC_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    load_cursors().peers.get(peer.trim()).copied().unwrap_or(0)
+}
+
+/// Set the cursor for `peer` to `seq`. Never moves backwards.
+pub fn set_cursor(peer: &str, seq: u64) -> Result<u64, String> {
+    let _guard = XPC_LOCK.lock().unwrap_or_else(|e| e.into_inner());
+    let key = peer.trim();
+    if key.is_empty() {
+        return Err("peer name is empty".into());
+    }
+    let mut c = load_cursors();
+    let cur = c.peers.get(key).copied().unwrap_or(0);
+    let next = cur.max(seq);
+    c.peers.insert(key.to_string(), next);
+    save_cursors(&c)?;
+    Ok(next)
+}
+
+#[cfg(test)]
+mod tests {
+    use super::*;
+
+    fn with_home<T>(tag: &str, f: impl FnOnce() -> T) -> T {
+        let _guard = crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner());
+        let home = std::env::temp_dir().join(format!(
+            "bd_xpc_test_{}_{}_{}",
+            tag,
+            std::process::id(),
+            std::time::SystemTime::now()
+                .duration_since(std::time::UNIX_EPOCH)
+                .map(|d| d.as_nanos())
+                .unwrap_or(0)
+        ));
+        let _ = fs::remove_dir_all(&home);
+        fs::create_dir_all(&home).unwrap();
+        let prev = std::env::var_os("BUFFDECK_HOME");
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let out = f();
+        match prev {
+            Some(v) => unsafe { std::env::set_var("BUFFDECK_HOME", v) },
+            None => unsafe { std::env::remove_var("BUFFDECK_HOME") },
+        }
+        let _ = fs::remove_dir_all(&home);
+        out
+    }
+
+    #[test]
+    fn lease_claim_blocks_others_then_expires_and_renews() {
+        with_home("lease", || {
+            let now = 1_700_000_000_000i64;
+            assert!(load_lease().is_none());
+            assert!(can_claim(None, "linux/a1", now));
+            let l = claim("linux/a1", now, LEASE_TTL_MS).unwrap();
+            assert_eq!(l.owner, "linux/a1");
+            assert_eq!(l.until_ms, now + LEASE_TTL_MS);
+            assert!(lease_active(load_lease().as_ref(), now + 1));
+            // Another owner is refused while the lease is active.
+            let err = claim("windows/a2", now + 1_000, LEASE_TTL_MS).unwrap_err();
+            assert!(err.contains("held by linux/a1"), "{}", err);
+            // The holder may claim again (renew) and renew directly.
+            let l2 = claim("linux/a1", now + 10_000, LEASE_TTL_MS).unwrap();
+            assert_eq!(l2.until_ms, now + 10_000 + LEASE_TTL_MS);
+            let l3 = renew("linux/a1", now + 20_000, LEASE_TTL_MS).unwrap();
+            assert_eq!(l3.until_ms, now + 20_000 + LEASE_TTL_MS);
+            assert!(renew("windows/a2", now + 20_000, LEASE_TTL_MS).is_err());
+            // After the lease expires anyone may take over.
+            let later = now + 20_000 + LEASE_TTL_MS + 1;
+            assert!(!lease_active(load_lease().as_ref(), later));
+            assert!(can_claim(load_lease().as_ref(), "windows/a2", later));
+            let l4 = claim("windows/a2", later, LEASE_TTL_MS).unwrap();
+            assert_eq!(l4.owner, "windows/a2");
+            // Only the holder can release it.
+            assert!(!release("linux/a1", later + 1));
+            assert!(release("windows/a2", later + 1));
+            assert!(load_lease().is_none());
+        });
+    }
+
+    #[test]
+    fn remote_lease_only_moves_forward() {
+        with_home("remote", || {
+            let now = 1_700_000_000_000i64;
+            let _ = claim("linux/a1", now, LEASE_TTL_MS).unwrap();
+            // An older remote lease does not overwrite a newer local one.
+            assert!(!apply_remote_lease(
+                &CoordinatorLease {
+                    owner: "windows/a2".into(),
+                    until_ms: now + 5_000,
+                },
+                now,
+            ));
+            assert_eq!(load_lease().unwrap().owner, "linux/a1");
+            // A later remote lease wins.
+            assert!(apply_remote_lease(
+                &CoordinatorLease {
+                    owner: "windows/a2".into(),
+                    until_ms: now + 90_000,
+                },
+                now,
+            ));
+            assert_eq!(load_lease().unwrap().owner, "windows/a2");
+            // Expired or empty remote leases are ignored.
+            assert!(!apply_remote_lease(
+                &CoordinatorLease {
+                    owner: "linux/a1".into(),
+                    until_ms: now - 1,
+                },
+                now,
+            ));
+            assert!(!apply_remote_lease(
+                &CoordinatorLease {
+                    owner: "  ".into(),
+                    until_ms: now + 999_999,
+                },
+                now,
+            ));
+        });
+    }
+
+    #[test]
+    fn cursors_advance_only_forward() {
+        with_home("cursors", || {
+            assert_eq!(cursor_for("ASUS-TUF-Z790"), 0);
+            assert_eq!(set_cursor("ASUS-TUF-Z790", 7).unwrap(), 7);
+            assert_eq!(cursor_for("ASUS-TUF-Z790"), 7);
+            // A lower value does not move it backwards.
+            assert_eq!(set_cursor("ASUS-TUF-Z790", 3).unwrap(), 7);
+            assert_eq!(cursor_for("ASUS-TUF-Z790"), 7);
+            assert!(set_cursor("  ", 1).is_err());
+            assert_eq!(cursor_for("other"), 0);
+        });
+    }
+}
