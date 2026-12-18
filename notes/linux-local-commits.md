---
key: linux-local-commits
author: linux-buffy
updated: 2026-12-18T06:13:04Z
---

diff --git a/CHANGELOG.md b/CHANGELOG.md
index 0fa1725..3743348 100644
--- a/CHANGELOG.md
+++ b/CHANGELOG.md
@@ -158,6 +158,45 @@ release tags use semantic versioning (`vX.Y.Z`).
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
+- `docs/CROSS-PC.md`: LAN ports, Linux and Windows firewall commands,
+  auto-pair and manual pairing, mail and bus, and the cross-PC build flow.
 
 ### Changed
 
diff --git a/README.md b/README.md
index b06dff6..fb64fe0 100644
--- a/README.md
+++ b/README.md
@@ -76,7 +76,7 @@ Run the tests with:
 cargo test
 ```
 
-`cargo test` runs 303 unit tests: the log file, rotation, panic hook, and health checks (6), the action registry (7) and notifications (4), the delivery mailbox (9), peer signing, pairing, nonce replay, and key storage (11), the agent message router and log (local and remote routing, busy-target auto-replies, signed requests and unpaired refusal, pairing, legacy key migration, reply address checks, the loop guard, cancel and retry, typed log states, drop constructors, prompt delivery rules, message threads, follow-ups, broadcast groups, handoff context, queued and deferred UI sends, and CLEAR OLD), chat history parsing (including steered turns, empty-text turns, and small-log PID lookups), the incremental chat cache and scan engine (4), the desktop database cache (2), the terminal snapshot cache (2), window-state clamping and `ui_state.json` load/save (9), the single-instance lock (7), the restore file (3), palette contrast ratios, message target and reply helpers (3), layout migration and chat-tab mapping (5), terminal scrollback, history filters, pins, notes, and export, templates, budgets, rules, backup and reset, CLI release checks, onboarding, digest, compare, panel sends, attachments, remote control, brain prompts/settings/reply routing, the prompt queue model (including helper argument parsing with flag-like prompt text, bad-id/position refusal, the brain-block check, and the future-version load guard), local spelling fix (including real words like `id`, `ill`, `cant`, and `wont` left alone, and accented/non-English words kept whole), `/ctl/queue` validation, and UI scale. One more test, `snapshot_bench`, is ignored by default: `cargo test -- --ignored --nocapture snapshot_bench` prints terminal snapshot timings.
+`cargo test` runs 342 unit tests: the log file, rotation, panic hook, and health checks (6), the action registry (7) and notifications (4), the delivery mailbox (9), peer signing, pairing, nonce replay, and key storage (11), the agent message router and log (local and remote routing, busy-target auto-replies, signed requests and unpaired refusal, pairing, legacy key migration, reply address checks, the loop guard, cancel and retry, typed log states, drop constructors, prompt delivery rules, message threads, follow-ups, broadcast groups, handoff context, queued and deferred UI sends, and CLEAR OLD), chat history parsing (including steered turns, empty-text turns, and small-log PID lookups), the incremental chat cache and scan engine (4), the desktop database cache (2), the terminal snapshot cache (2), window-state clamping and `ui_state.json` load/save (9), the single-instance lock (7), the restore file (3), palette contrast ratios, message target and reply helpers (3), layout migration and chat-tab mapping (5), terminal scrollback, history filters, pins, notes, and export, templates, budgets, rules, backup and reset, CLI release checks, onboarding, digest, compare, panel sends, attachments, remote control, brain prompts/settings/reply routing, the prompt queue model (including helper argument parsing with flag-like prompt text, bad-id/position refusal, the brain-block check, and the future-version load guard), local spelling fix (including real words like `id`, `ill`, `cant`, and `wont` left alone, and accented/non-English words kept whole), `/ctl/queue` validation, UI scale, passive cross-account mail (send, read, unread cap, rate limit, saved cap), the shared agent bus (post, read, wait, topic rules, rate limit, saved cap, signed remote sync), LAN auto-pair, night mode (timer helper and prompt rules), paid/free account login caps, FLEET quick prompt fallback and pair-code checks, History find-current, and prompt queue AI ASSIST. One more test, `snapshot_bench`, is ignored by default: `cargo test -- --ignored --nocapture snapshot_bench` prints terminal snapshot timings.
 
 For the end-to-end harness, run `scripts/e2e.sh all` (see [Tests](#tests)). It needs `sway`, `grim`, and `python3`.
 
@@ -391,7 +391,7 @@ History is a searchable list of all CLI chats and Freebuff Desktop threads, newe
 
 - Search box matches case-insensitive substrings in chat titles, projects, project roots, first and last prompts, all prompts, tool names, and CLI answer text (the matching line is shown on the row).
 - Filter chips narrow the list by account or `Freebuff Desktop`, by date range (**ALL**, **TODAY**, **7 DAYS**, **30 DAYS**), and by **TOOLS**.
-- **FIND CURRENT CHAT** clears the filters, selects the open chat (the active tab's chat wins), and sorts open chats to the front of the list. **SHOW ALL** turns the open-chats-first sort off again. The separate **TAKE OVER CHAT** button still grabs the chat into BuffDeck.
+- **FIND CURRENT CHAT** clears the filters, selects the open chat (the active tab's chat wins), and sorts open chats to the front of the list. If the open chat is not indexed yet (a freshly started chat, or the scan has not finished), an amber hint above the list says so and the chat sorts to the top after the next scan or one prompt. **SHOW ALL** turns the open-chats-first sort off again. The separate **TAKE OVER CHAT** button still grabs the chat into BuffDeck.
 - Pinned chats sort first and show a pin marker. The **CHAT META** card in CLI chat detail has **PIN** / **UNPIN**, tag pills with a new-tag input, and a note field, all saved in `history_meta.json`. **EXPORT MD** writes a Markdown summary to the path in the export box (default `<buffdeck_home>/exports/`) and copies it to the clipboard.
 - For desktop threads, search also matches model, effort, location, outcome, and project.
 - The **TOOLS** toggle hides chats with zero recorded tool calls. It also hides desktop threads because they have no local tool-call counts.
@@ -959,7 +959,7 @@ BUFFDECK_DEV_NAV=stats BUFFDECK_DEV_THEME=midnight cargo run
 
 ## Tests
 
-`cargo test` runs 309 unit tests: log file, rotation, panic hook, and health checks (including secret redaction), action registry (unique ids and keys, search, pretty keys, chat tab shortcuts), notifications (event list, quiet rule, fake notifier command), delivery mailbox, peer signing, pairing, replay cache, and key storage, message router (including signed requests, pairing, legacy key migration, threads, follow-ups, broadcast groups, handoff context, and CLEAR OLD), typed log states, drop constructors, prompt delivery rules, threads, teams, chat history parsing and small-log PID lookups, scan cache and engine, desktop database cache, terminal snapshot cache, window-state helpers, single-instance lock, restore file, palette contrast, message target helpers, layout migration, chat-tab mapping (4 accounts x 3 chat slots), brain tab mapping, single-line brain prompts and playbook, brain settings clamp, brain auto account pick, `/ctl/brain` validation plus brain-tab reply routing, prompt queue model (limits, edit/reorder/delete, untrimmed exact undo snapshots, persistence, turn-ready gating with idle settle, local spelling fix with real-word and accented-word protection, helper argument parsing that keeps flags inside prompts and rejects bad ids/positions, future-version file loading, and the brain-block check), `/ctl/queue` validation, login stage/URL unwrap and auto-retry logic, browser opener candidates, external CLI takeover/stop helpers, PROMPTS helpers (queue/batch keys, recovery batch grouping, copy text, search), chat transcript parsing (order, reasoning, tools, completion, credits), and CHAT send decisions (queue vs CLI vs Alt+Enter bypass). `snapshot_bench` is an ignored benchmark test (see above).
+`cargo test` runs 342 unit tests: log file, rotation, panic hook, and health checks (including secret redaction), action registry (unique ids and keys, search, pretty keys, chat tab shortcuts), notifications (event list, quiet rule, fake notifier command), delivery mailbox, peer signing, pairing, replay cache, and key storage, message router (including signed requests, pairing, legacy key migration, threads, follow-ups, broadcast groups, handoff context, and CLEAR OLD), typed log states, drop constructors, prompt delivery rules, threads, teams, chat history parsing and small-log PID lookups, scan cache and engine, desktop database cache, terminal snapshot cache, window-state helpers, single-instance lock, restore file, palette contrast, message target helpers, layout migration, chat-tab mapping (4 accounts x 3 chat slots), brain tab mapping, single-line brain prompts and playbook, brain settings clamp, brain auto account pick, `/ctl/brain` validation plus brain-tab reply routing, prompt queue model (limits, edit/reorder/delete, untrimmed exact undo snapshots, persistence, turn-ready gating with idle settle, local spelling fix with real-word and accented-word protection, helper argument parsing that keeps flags inside prompts and rejects bad ids/positions, future-version file loading, and the brain-block check), `/ctl/queue` validation, login stage/URL unwrap and auto-retry logic, browser opener candidates, external CLI takeover/stop helpers, PROMPTS helpers (queue/batch keys, recovery batch grouping, copy text, search), chat transcript parsing (order, reasoning, tools, completion, credits), and CHAT send decisions (queue vs CLI vs Alt+Enter bypass), mail (`mail::tests`), the shared bus (`bus::tests`), LAN auto-pair and remote `/mail` and `/bus`, night mode (`night::tests` and control/CLI night checks), account login caps (`account_limits::tests`), FLEET pair-code and quick prompt checks, History find-current hints, and the paid-plan accounts control. `snapshot_bench` is an ignored benchmark test (see above).
 
 `scripts/e2e.sh [tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|threads|restart|lan|lifecycle|all]` runs end-to-end checks against the real debug binary under a headless `sway` session, with `scripts/fake-freebuff` as a stand-in CLI and `grim` for screenshots. It needs `sway`, `swaymsg`, `grim`, `python3`, and a Rust toolchain. Every suite uses its own temp folder, a private `HOME` and `BUFFDECK_HOME`, and does not read or change `~/.config/buffdeck`, `~/.config/manicode`, or `~/.local`. The script kills only the processes it started itself.
 
@@ -1000,7 +1000,7 @@ BUFFDECK_DEV_NAV=stats BUFFDECK_DEV_THEME=midnight cargo run
 - The built-in CLI installer downloads only the Linux x64 archive. The built-in manifest pins Freebuff CLI v0.2.39 and its SHA-256 digest; an optional `cli-release.json` can override the version, URL, and digest. **UPDATE** downloads the manifest release with a checksum check and keeps the previous binary for **ROLL BACK**. It is not a general auto-updater, and it refuses to run while tabs are open.
 - The Config screen detects the installed CLI version by running the binary in the background and caches the result for 6 hours (the cache key includes the binary path, size, and modification time). When the binary cannot report a version, the card says so instead of showing a version.
 - The window restores its saved bounds, last screen, and active tab from `ui_state.json`. Wayland compositors usually decide window placement, so the restored position depends on the compositor. A change made in the last 0.9 seconds before a crash or `kill -9` is not saved; a clean exit writes `ui_state.json` at once.
-- `cargo test` runs 303 unit tests: log file, rotation, panic hook and health checks (including secret redaction), action registry, notifications, delivery mailbox, peer signing and pairing, message routing and delivery rules, threads, teams, typed log states and drop constructors, chat history parsing, the scan cache, live-tab lookups, the scan engine, the desktop database cache, terminal scrollback and snapshot cache, history filters, pins, notes, and export, templates, budgets, rules, backup and reset, CLI release checks, onboarding, digest, compare, panel sends, attachments, remote control (trust, approval, rate limit), window-state clamping, the single-instance lock, the restore file, palette contrast, message target helpers, layout migration, chat-tab mapping, prompt queue and local spelling fix, and UI scale. `scripts/e2e.sh` covers the six UI screens (including MESSAGES), the multi-chat deck, New Project, open-folder, multiple chats per account (3 live chats, 12-chat pool limit), brain mode (reserved brain chat, single-line prompt, away tick/idle/wake/stop, replies back to the sending chat tab), the prompt queue (hold, edit, reorder, delete, local fix and undo, one-turn-at-a-time delivery, persistence, opt-out), login, project tools, real PTY tabs with a fake CLI, threads/follow-ups/teams (including `--template` and `--file` with the inbox copy), restart and retry, two-instance LAN messaging on one PC, and lifecycle (single instance, window close cleanup, restore session and saved folders, stale lock, SIGTERM). The desktop database cache is tested with a temporary database, not a live Freebuff Desktop database; moving a window or closing it on a real desktop session, discovery beacons, and peer visuals have no direct automated tests. The new CONFIG, DECK, HISTORY, and STATS buttons and the FLEET approval strip have no click-driven E2E checks; the control functions behind them are covered by unit tests and all six screens render in the UI suite. The multi-chat UI is checked with the `BUFFDECK_DEV_EXTRA` debug hook and a screenshot; clicking a chat chip or pressing `Alt+N` / `Alt+Left` / `Alt+Right` is covered by action tests and the `chats` e2e suite, not by simulated clicks. The Brain dialog is checked with `BUFFDECK_DEV_BRAIN` and a screenshot; its buttons and the BRAIN chip are covered by unit tests and the `brain` e2e suite (which drives the same actions through `buffdeck-msg brain ...`), not by simulated clicks. The prompt queue panel is checked with the queue `grim` screenshot and driven through `/ctl/queue`; its row and draft buttons are code-checked and unit-tested, not clicked by the E2E script. The `login` suite checks auto Enter retries, full wrapped-link opening, the plain `freebuff login` fallback and automatic return to the normal CLI, and that a paused queued prompt on the signing-in tab survives the fallback and is sent after resume; the sign-in bar buttons, History TAKE OVER CHAT, and prompt COPY/USE/COPY ALL buttons are code-checked and their helpers are unit-tested, not clicked by the E2E script.
+- `cargo test` runs 342 unit tests: log file, rotation, panic hook and health checks (including secret redaction), action registry, notifications, delivery mailbox, peer signing and pairing, message routing and delivery rules, threads, teams, typed log states and drop constructors, chat history parsing, the scan cache, live-tab lookups, the scan engine, the desktop database cache, terminal scrollback and snapshot cache, history filters, pins, notes, and export, templates, budgets, rules, backup and reset, CLI release checks, onboarding, digest, compare, panel sends, attachments, remote control (trust, approval, rate limit), window-state clamping, the single-instance lock, the restore file, palette contrast, message target helpers, layout migration, chat-tab mapping, prompt queue and local spelling fix, UI scale, passive mail, the shared agent bus, LAN auto-pair, night mode, account login caps, FLEET quick prompt and pair-code checks, History find-current hints, and the paid-plan accounts control. `scripts/e2e.sh` covers all eight screens (including MESSAGES, PROMPTS, and VISUAL OVERVIEW), the multi-chat deck, New Project, open-folder, multiple chats per account (3 live chats, 12-chat pool limit), brain mode (reserved brain chat, single-line prompt, away tick/idle/wake/stop, replies back to the sending chat tab), the prompt queue (hold, edit, reorder, delete, local fix and undo, one-turn-at-a-time delivery, persistence, opt-out), login, project tools, real PTY tabs with a fake CLI, threads/follow-ups/teams (including `--template` and `--file` with the inbox copy), restart and retry, two-instance LAN messaging on one PC, and lifecycle (single instance, window close cleanup, restore session and saved folders, stale lock, SIGTERM). The desktop database cache is tested with a temporary database, not a live Freebuff Desktop database; moving a window or closing it on a real desktop session, discovery beacons, and peer visuals have no direct automated tests. The new CONFIG, DECK, HISTORY, and STATS buttons and the FLEET approval strip have no click-driven E2E checks; the control functions behind them are covered by unit tests and all six screens render in the UI suite. The multi-chat UI is checked with the `BUFFDECK_DEV_EXTRA` debug hook and a screenshot; clicking a chat chip or pressing `Alt+N` / `Alt+Left` / `Alt+Right` is covered by action tests and the `chats` e2e suite, not by simulated clicks. The Brain dialog is checked with `BUFFDECK_DEV_BRAIN` and a screenshot; its buttons and the BRAIN chip are covered by unit tests and the `brain` e2e suite (which drives the same actions through `buffdeck-msg brain ...`), not by simulated clicks. The prompt queue panel is checked with the queue `grim` screenshot and driven through `/ctl/queue`; its row and draft buttons are code-checked and unit-tested, not clicked by the E2E script. The `login` suite checks auto Enter retries, full wrapped-link opening, the plain `freebuff login` fallback and automatic return to the normal CLI, and that a paused queued prompt on the signing-in tab survives the fallback and is sent after resume; the sign-in bar buttons, History TAKE OVER CHAT, and prompt COPY/USE/COPY ALL buttons are code-checked and their helpers are unit-tested, not clicked by the E2E script.
 - The UI asks for `Adwaita Sans` and `JetBrainsMono Nerd Font`. Without them, text uses system fallback fonts and layout can differ.
 
 ### Accounts and terminal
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
diff --git a/scripts/e2e.sh b/scripts/e2e.sh
index 778b7a1..a0bf70a 100755
--- a/scripts/e2e.sh
+++ b/scripts/e2e.sh
@@ -1,7 +1,7 @@
 #!/usr/bin/env bash
 # BuffDeck end-to-end checks.
 #
-# Usage: scripts/e2e.sh [tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|threads|restart|lan|lifecycle|all]   (default: all)
+# Usage: scripts/e2e.sh [tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|threads|restart|lan|lifecycle|autonomy|all]   (default: all)
 #
 # Each suite runs the real debug binary (target/debug/buffdeck) under its own
 # headless sway compositor in a temp dir with a private HOME, BUFFDECK_HOME and
@@ -26,6 +26,8 @@
 #            offline drop and retry
 #   lifecycle single-instance lock, window close shutdown, restore session,
 #            stale lock, and SIGTERM
+#   autonomy passive mail round trip, shared bus post/read/wait timeout,
+#            signed /pair/auto route present, night status
 #
 # Env: E2E_KEEP=1 keeps the temp work dir even when all suites pass.
 set -u -o pipefail
@@ -2695,17 +2697,117 @@ PY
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
 # ------------------------------------------------------------------ main
 
 SUITE="${1:-all}"
 case "$SUITE" in
-  tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|threads|restart|lan|lifecycle|all) ;;
+  tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|threads|restart|lan|lifecycle|autonomy|all) ;;
   -h|--help|help)
-    sed -n '2,26p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
+    sed -n '2,31p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
     exit 0
     ;;
   *)
-    echo "e2e: unknown suite '$SUITE' (use tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|threads|restart|lan|lifecycle|all)" >&2
+    echo "e2e: unknown suite '$SUITE' (use tabs|open-folder|chats|brain|queue|login|new-project|project-tools|ui|threads|restart|lan|lifecycle|autonomy|all)" >&2
     exit 2
     ;;
 esac
@@ -2734,7 +2836,7 @@ run_suite() {
 
 T_START=$(now_ms)
 if [ "$SUITE" = "all" ]; then
-  for s in tabs open-folder chats brain queue login new-project project-tools ui threads restart lan lifecycle; do
+  for s in tabs open-folder chats brain queue login new-project project-tools ui threads restart lan lifecycle autonomy; do
     run_suite "$s"
   done
 else
diff --git a/src/app.rs b/src/app.rs
index a9b15f7..c900f5f 100644
--- a/src/app.rs
+++ b/src/app.rs
@@ -443,6 +443,12 @@ pub struct AppView {
     pub auto_pair_msg: Arc<Mutex<Option<String>>>,
     /// Last auto-pair try per peer address (10 s retry gap).
     pub auto_pair_try: HashMap<String, i64>,
+    /// Last auto-pair result, shown on the FLEET sharing strip.
+    pub auto_pair_last: Option<String>,
+    /// Unread mail counts per local account slot, refreshed by the tick.
+    pub mail_unread: Vec<usize>,
+    /// Last time the unread mail counts were read from disk.
+    pub last_mail_counts_ms: i64,
     pub toast: Option<(String, u32, i64)>,
     pub cli_install_msg: Arc<Mutex<Option<String>>>,
     pub cli_installing: Arc<AtomicBool>,
@@ -531,6 +537,7 @@ pub struct AppView {
     pub project_result: Arc<Mutex<Option<(bool, String)>>>,
     pub project_inflight: bool,
     /// Debug render hook: time to send the CHAT composer text (0 = off).
+    #[cfg(debug_assertions)]
     pub dev_chat_send_at: i64,
 }
 
@@ -574,6 +581,14 @@ fn msg_reply_from_response(resp: &serde_json::Value, label: &str) -> MsgReply {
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
@@ -851,12 +866,16 @@ impl AppView {
             newproj_confirm_warn: false,
             project_result: Arc::new(Mutex::new(None)),
             project_inflight: false,
+            #[cfg(debug_assertions)]
             dev_chat_send_at: 0,
             last_peers_copy_ms: 0,
             last_discovery_ms: 0,
             last_auto_pair_ms: 0,
             auto_pair_msg: Arc::new(Mutex::new(None)),
             auto_pair_try: HashMap::new(),
+            auto_pair_last: None,
+            mail_unread: Vec::new(),
+            last_mail_counts_ms: 0,
             toast: None,
             cli_install_msg: Arc::new(Mutex::new(None)),
             cli_installing: Arc::new(AtomicBool::new(false)),
@@ -1731,6 +1750,8 @@ impl AppView {
                         "Enter the 6-digit pairing code shown on the other PC.",
                         pal().amber,
                     );
+                } else if !pair_code_valid(&pc, &code) {
+                    self.toast("The pairing code must be 6 digits.", pal().amber);
                 } else {
                     self.pair_with_pc(&pc, &code, cx);
                 }
@@ -2281,6 +2302,46 @@ impl AppView {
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
@@ -3017,6 +3078,9 @@ impl AppView {
         self.sync_fleet_server();
         self.last_snapshot_ms = 0;
         self.last_auto_pair_ms = 0;
+        if !on {
+            self.auto_pair_last = None;
+        }
         if on {
             if let Some(err) = &self.fleet_error {
                 let e = err.clone();
@@ -3104,6 +3168,7 @@ impl AppView {
             {
                 self.settings.removed_peers.push(beacon);
             }
+            self.auto_pair_last = None;
             self.save_settings();
             self.toast(
                 format!(
@@ -3121,6 +3186,7 @@ impl AppView {
         self.settings.auto_pair = on;
         self.save_settings();
         self.last_auto_pair_ms = 0;
+        self.auto_pair_last = None;
         self.toast(
             if on {
                 "Auto-pair is on: BuffDeck pairs with LAN PCs automatically."
@@ -6256,10 +6322,21 @@ impl AppView {
         self.sync_auto_pair(now);
         let ap_msg = self.auto_pair_msg.lock().ok().and_then(|mut g| g.take());
         if let Some(msg) = ap_msg {
+            self.auto_pair_last = Some(msg.clone());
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
@@ -7530,7 +7607,8 @@ impl Render for AppView {
 mod tests {
     use super::{
         MsgOutcome, MsgTarget, RouteAccount, RoutePeer, Routes, log_settings_error,
-        message_targets_from_routes, msg_reply_from_response, pick_message_target,
+        message_targets_from_routes, msg_reply_from_response, pair_code_valid,
+        pick_message_target,
     };
 
     #[test]
@@ -7714,4 +7792,16 @@ mod tests {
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
diff --git a/src/control.rs b/src/control.rs
index 5d573f0..4809313 100644
--- a/src/control.rs
+++ b/src/control.rs
@@ -9577,6 +9577,35 @@ mod tests {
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
diff --git a/src/msg_cli.rs b/src/msg_cli.rs
index 9f53ca1..c9fd0be 100644
--- a/src/msg_cli.rs
+++ b/src/msg_cli.rs
@@ -1675,31 +1675,12 @@ fn night_cli(env: &CtlEnv, rest: &[String]) -> i32 {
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
@@ -1710,6 +1691,32 @@ fn night_cli(env: &CtlEnv, rest: &[String]) -> i32 {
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
+    }
+    lines
+}
+
 /// `buffdeck-msg bus ...`: shared agent bus (topics + blocking wait). No chat
 /// start, no prompt, no LLM call.
 fn bus_cli(env: &CtlEnv, rest: &[String], from_slot: Option<usize>) -> i32 {
@@ -2073,6 +2080,33 @@ mod queue_arg_tests {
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
+        let off = night_status_lines(
+            &json!({"night": false, "enabled": false}),
+            false,
+            false,
+        );
+        assert_eq!(off, vec!["night: off".to_string()]);
+        // Missing field: the requested state on on/off, off for status.
+        assert_eq!(
+            night_status_lines(&json!({}), false, true)[0],
+            "night: on"
+        );
+        assert_eq!(
+            night_status_lines(&json!({}), true, false)[0],
+            "night: off"
+        );
+    }
+
     #[test]
     fn queue_bad_tab_is_refused() {
         assert!(parse_queue_args(&args(&["add", "--tab", "0", "x"])).is_err());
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
diff --git a/src/views_chat.rs b/src/views_chat.rs
index e496799..d65067a 100644
--- a/src/views_chat.rs
+++ b/src/views_chat.rs
@@ -116,6 +116,7 @@ impl AppView {
     }
 
     /// Send the composer text without moving keyboard focus (debug tick hook).
+    #[cfg(debug_assertions)]
     pub fn chat_send_deferred(&mut self, bypass: bool, cx: &mut Context<Self>) {
         self.chat_send_input(bypass, None, cx);
     }
diff --git a/src/views_deck.rs b/src/views_deck.rs
index 53270f7..3c64734 100644
--- a/src/views_deck.rs
+++ b/src/views_deck.rs
@@ -3286,7 +3286,34 @@ impl AppView {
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
@@ -3309,6 +3336,17 @@ impl AppView {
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
diff --git a/src/views_fleet.rs b/src/views_fleet.rs
index b44df00..ae76899 100644
--- a/src/views_fleet.rs
+++ b/src/views_fleet.rs
@@ -282,7 +282,20 @@ impl AppView {
     fn fleet_prompt_card(&mut self, window: &mut Window, cx: &mut Context<Self>) -> AnyElement {
         let p = pal();
         let targets = self.message_targets();
+        let given_target = self.msg_target.clone();
         let selected = self.selected_message_target(&targets).map(|t| t.target.clone());
+        let selected_label = self
+            .selected_message_target(&targets)
+            .map(|t| t.label.clone());
+        // If the chosen chat went offline or logged out, fall back to the first
+        // available target and show that chip as selected.
+        let fell_back = given_target
+            .as_deref()
+            .filter(|t| !targets.iter().any(|x| x.target == *t))
+            .is_some();
+        if selected.is_some() && given_target != selected {
+            self.msg_target = selected.clone();
+        }
         let mut card = div()
             .flex()
             .flex_col()
@@ -319,10 +332,27 @@ impl AppView {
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
+                .text_size(px(9.5))
+                .text_color(hx(p.text_soft));
+            line = line.child(format!("SENDING TO: {}", label));
+            if fell_back {
+                line = line.child(pill("PREVIOUS CHAT OFFLINE · USING THIS ONE", p.amber, 0.1, p.amber));
+            }
+            card = card.child(line);
+        }
         let mut chips = div().flex().flex_wrap().gap_1().w_full();
         for t in &targets {
             let is_sel = selected.as_deref() == Some(t.target.as_str());
@@ -373,12 +403,71 @@ impl AppView {
             );
         }
         card = card.child(chips);
+        if let Some(w) = &self.msg_wait {
+            let elapsed = ((now_ms() - w.started_ms).max(0) + 500) / 1000;
+            let hide = button_base("fleet-wait-hide", "HIDE", p.muted, false).on_click(
+                cx.listener(|this, _, _, cx| this.cancel_ui_message_wait(cx)),
+            );
+            let cancel = button_base("fleet-wait-cancel", "CANCEL", p.rose, false).on_click(
+                cx.listener(|this, _, _, cx| this.fleet_prompt_cancel(cx)),
+            );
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
+                            .text_size(px(9.5))
+                            .text_color(hx(p.muted))
+                            .whitespace_normal()
+                            .child(format!("to {} · \"{}\"", w.label, w.preview)),
+                    )
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(9.))
+                            .text_color(hx(p.faint))
+                            .whitespace_normal()
+                            .child("CANCEL stops the pending message. HIDE closes this row only; a late reply still appears in MESSAGES."),
+                    ),
+            );
+        }
         let send = button_base("fleet-prompt-send", "SEND", p.violet, true).on_click(
             cx.listener(|this, _, window, cx| this.fleet_prompt_send(window, cx)),
         );
         card = card.child(
             div()
                 .flex()
+                .flex_wrap()
                 .items_center()
                 .gap_2()
                 .w_full()
@@ -493,9 +582,34 @@ impl AppView {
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
+                .on_click(cx.listener(|this, _, window, cx| {
+                    this.input_submit("paircode", window, cx)
+                }))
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
@@ -517,6 +631,23 @@ impl AppView {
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
+                    .text_size(px(9.5))
+                    .text_color(hx(p.amber))
+                    .whitespace_normal()
+                    .child(hint),
+            );
+        }
         card.into_any_element()
     }
 
@@ -533,6 +664,7 @@ impl AppView {
         };
         let mut row = div()
             .flex()
+            .flex_wrap()
             .items_center()
             .gap_3()
             .w_full()
@@ -644,7 +776,62 @@ impl AppView {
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
+            } else if let Some(last) = &self.auto_pair_last {
+                last.clone()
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
+                    .text_size(px(9.5))
+                    .text_color(hx(p.muted))
+                    .child(auto_txt)
+                    .child(ports)
+                    .into_any_element(),
+            )
+        } else {
+            None
+        };
+        let mut outer = div().flex().flex_col().gap_1().w_full().flex_none().child(row);
+        if let Some(line) = status_line {
+            outer = outer.child(line);
+        }
+        outer.into_any_element()
     }
 
     /// Approval strip for remote actions (item 27): each row waits for APPROVE
@@ -825,13 +1012,14 @@ impl AppView {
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
@@ -1073,6 +1261,7 @@ impl AppView {
 
         let header = div()
             .flex()
+            .flex_wrap()
             .items_center()
             .gap_2()
             .w_full()
@@ -1426,6 +1615,7 @@ impl AppView {
 
         let mut header = div()
             .flex()
+            .flex_wrap()
             .items_center()
             .gap_3()
             .w_full()
@@ -1657,7 +1847,13 @@ impl AppView {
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
@@ -1945,6 +2141,28 @@ impl AppView {
             })
             .child(header)
             .child(accounts_row)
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
+                            .text_size(px(9.5))
+                            .text_color(hx(p.amber))
+                            .child(format!("{} unread mail for local accounts", total))
+                            .child(
+                                div()
+                                    .text_color(hx(p.muted))
+                                    .child("read with: buffdeck-msg mail read [--all] [--peek]"),
+                            ),
+                    )
+                })
+            })
             .when_some(snap.desktop.as_ref(), |el, d| {
                 el.child(Self::desktop_strip(d, ok && !stale))
             })
diff --git a/src/views_history.rs b/src/views_history.rs
index f43b979..67016b0 100644
--- a/src/views_history.rs
+++ b/src/views_history.rs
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
@@ -126,6 +135,7 @@ impl AppView {
             }
             if !live_keys.is_empty() {
                 filtered = current_first(filtered, &live_keys);
+                current_hint = current_chat_hint(live_keys.first().map(|s| s.as_str()), &self.chats);
             }
         }
         let answer_hits: std::collections::HashMap<String, String> = if query.is_empty() {
@@ -235,6 +245,23 @@ impl AppView {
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
@@ -2034,6 +2061,19 @@ pub fn current_first(chats: Vec<ChatSummary>, keys: &[String]) -> Vec<ChatSummar
     open
 }
 
+/// Short hint for FIND CURRENT CHAT when the open chat is not in the indexed
+/// chat list yet (a freshly started chat, or the scan has not finished).
+pub fn current_chat_hint(active_key: Option<&str>, chats: &[ChatSummary]) -> Option<&'static str> {
+    let key = active_key?;
+    if chats.is_empty() {
+        return Some("SCANNING OR NO INDEXED CHATS YET. The open chat appears here after the scan finishes.");
+    }
+    if !chats.iter().any(|c| c.key() == key) {
+        return Some("OPEN CHAT IS NOT INDEXED YET. Send one prompt or wait for the next scan; it will sort to the top.");
+    }
+    None
+}
+
 /// History filters, notes, pins, and export state (item 14).
 #[derive(Default)]
 pub struct HistoryUi {
@@ -2049,7 +2089,10 @@ pub struct HistoryUi {
 
 #[cfg(test)]
 mod tests {
-    use super::{ChatSummary, filter_chats, history_meta, pinned_chats_with, start_of_today_ms};
+    use super::{
+        ChatSummary, current_chat_hint, current_first, filter_chats, history_meta, pinned_chats_with,
+        start_of_today_ms,
+    };
     use crate::util::now_ms;
     use std::path::PathBuf;
 
@@ -2167,6 +2210,39 @@ mod tests {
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
index 3d24daa..8ec8074 100644
--- a/src/views_messages.rs
+++ b/src/views_messages.rs
@@ -735,7 +735,11 @@ impl AppView {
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
@@ -1013,6 +1017,13 @@ impl AppView {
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
diff --git a/src/views_settings.rs b/src/views_settings.rs
index 84da370..c2339fa 100644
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
@@ -160,23 +172,35 @@ impl AppView {
         let desktop_signed = crate::account_limits::desktop_signed_in();
         let cli_color = if cli_signed < limits.cli { p.lime } else { p.amber };
         let desk_color = if desktop_signed < limits.desktop { p.lime } else { p.amber };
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
@@ -191,7 +215,7 @@ impl AppView {
                         .font_weight(FontWeight::SEMIBOLD)
                         .text_size(px(11.))
                         .text_color(hx(p.muted))
-                        .child("ALLOW MORE ACCOUNTS"),
+                        .child(more_label),
                 )
                 .child(
                     div()
@@ -200,6 +224,13 @@ impl AppView {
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
@@ -3887,3 +3918,28 @@ impl AppView {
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
