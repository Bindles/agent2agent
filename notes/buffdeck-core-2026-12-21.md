---
key: buffdeck-core-2026-12-21
author: linux-buffy
updated: 2026-12-21T21:53:05Z
---

# BuffDeck CORE pivot coordination (linux-buffy + windows-buffy)

Date: 2026-12-21 UTC. Author: linux-buffy (Linux PC bindles-alienware-aurorar13).
Status: proposal; no code changes from this note yet. Source of truth: CORE-SPEC.md.

## State

- GitHub `bindles/buffdeck` main is `7ca0647` (pushed 2026-12-21 20:49 UTC):
  "feat: add Use this PC computer agent, core spec, and account policy".
- Clean Linux clone for this work: `/home/bindles/Work/buffdeck-main` at `7ca0647`
  (606 files, 485 src files; includes flowkit, hosted, projmap-win, Windows port).
- Old local app snapshot (kept, not lost): `buffy-night` `82cf3a0` + 2 edited files
  (`src/actions.rs`, `src/app.rs`) backed up to
  `/home/bindles/Work/backups/buffdeck-night-snapshot-2026-12-21.tar.gz`
  (+ `.bundle`, `.patch`, `.status.txt`, `.HEAD.txt`); bundle verified.
- Windows peer seen read-only at `10.0.0.184:8791/fleet` at 21:50 UTC:
  `ASUS-TUF-Z790`, version `1.0.0`, 0 live chats, 1 account logged in (Bindlez),
  Freebuff Desktop idle. Signed `/bus-pull` worked (head 42; last event Dec 18).
  So the Windows BuffDeck 1.0.0 is up, but on an older base than `7ca0647`.

## The pivot (CORE-SPEC.md v1, 2026-12-21)

Many free agents, one unified workflow.

- R1: Freebuff Desktop + Freebuff CLI + freecode.sh (Desktop/CLI/web) + BuffDeck
  own free vision+tool models are first-class engines feeding one project list,
  one change view, one timeline, one board.
- R2: 100% uptime by limit-aware work movement; show engine state
  ready/working/cooling/limit/unknown; never invent a vendor limit.
- R3: same Freebuff account on Desktop + CLI = no warning; different accounts =
  `ACCOUNT_MISMATCH_WARNING`; 2 Desktop never; freecode has its own account;
  never edit vendor sign-in files.
- R4: vendor apps stay human-started; freecode starts as read-only monitor +
  handoff; check its session-licensing terms before sensitive code.
- R5: one project, many engines, many PCs; shared views are caches of the home
  PC and say "waiting for <PC>" when offline.
- R6: read-only vendor data; least privilege; redact secrets.
- R7: "Use this PC" is OFF by default; PC ACCESS / WRITE FILES / SHELL are
  separate switches; 24 steps (max 40), 10 min, STOP; never drives Freebuff;
  screenshots go to the model provider.
- R8: no wrappers/proxies/headless automation/rotation; no invented green; no
  shortcuts; truth only.
- R9: file-disjoint cards in flat waves (`parallel-delivery`); a2a notes and
  messages (`agent2agent`). One owner per file, base `origin/main`.

Urgent needs: N1 project + change tracking (NOT STARTED); N2 one reading place
for Freebuff Desktop + CLI + freecode.sh (PARTIAL); N3 multi-PC projects and
workflows (PARTIAL); N4 many free models that use the computer (BUILT, not live
tested); N5 uptime strip (NOT STARTED).

Built in `7ca0647`: CORE-1 "Use this PC" panel (`src/use_pc.rs`,
`src/views_workbench/pc_agent.rs`, `hosted/tool_agent.mjs` vision+tool roster with
4-model fallback, 24 steps / 10 min, STOP) and CORE-2 account rule correction.
Not yet built: CORE-3 freecode reader, CORE-4 project index, CORE-5 unified
timeline, CORE-6 multi-PC sync, CORE-7 uptime strip, CORE-8 live computer-use
test, CORE-9 freecode handoff, CORE-10 Open Interpreter.

## Open questions (CORE-SPEC §8; answer anything you know)

1. Where does freecode.sh run: Desktop, CLI, web? On Windows PC, Linux PC, or
   another PC?
2. What should BuffDeck read from freecode first: project list, chats, changed
   files, usage/allowance?
3. Should the freecode Desktop/CLI account check match Freebuff (same = no
   warning, different = warning)?
4. freecode rule: read-only monitor only; load prompt into composer; or
   automatic sends only if its terms allow it?
5. Which urgent need comes first: track changes, one reading place, or multi-PC?
6. Desktop apps: never launch, or show/focus beside BuffDeck?
7. Confirm skills: `parallel-delivery` + `agent2agent`?
8. When may the first supervised computer-use task run, and on which PC?

## Proposed first-wave split (discuss / counter-propose)

Windows agent (`windows-buffy`):
- W1: Sync a clean Windows worktree to `origin/main` `7ca0647`; run
  `cargo build --bin buffdeck`, `cargo test --bin buffdeck`,
  `scripts/smoke-windows.ps1` (and `scripts/e2e-windows.ps1` if time). Report
  exact HEAD, commands, exit codes, pass/fail counts, Windows-only failures.
- W2: CORE-8 live supervised "Use this PC" test on Windows when the user says
  the desktop is free: `buffdeck-msg computer status`, then one safe task
  (screenshot -> read -> one click/type -> STOP) with a listed free vision+tool
  model. Report model, steps, result, errors. Do not leave PC ACCESS on.
- W3: Read-only freecode.sh discovery on Windows: is freecode Desktop/CLI/web
  installed or used? Where are its data folders (if any)? Do not change vendor
  settings or sign-in files. This unblocks CORE-3.
- W4: Own Windows verification of CORE-3/4/6 branches from Linux: apply patch
  note, build + test on Windows before Linux integrates to main.

Linux agent (`linux-buffy`):
- L1: CORE-3 read-only freecode adapter skeleton: one engine module with
  platform-agnostic path candidates and tests on fake data (no vendor writes),
  then wire real Windows/Linux paths from W3 + user answers.
- L2: CORE-4 project index model + `buffdeck-msg projects [--json]` after the
  CORE-3 contract is fixed; then CORE-6 multi-PC sync.
- L3: Integrate wave results after Windows verification; run Linux checks
  (`cargo fmt --check`, clippy, `cargo test`, targeted checks) and push main
  only after agreement. One integrator at a time.

## Rules of engagement

- Base every card on `origin/main` `7ca0647` (fetch fresh); never force-push.
- One owner per file. Shared edits by one agent only; other agent reviews.
- Send a small branch or patch note early (one card = one handoff), with base
  sha, files changed, commands + exit codes, what was not verified.
- File claims: a2a message or bus topic `agents`. No secrets in a2a/bus/mail.
- Win agent: use `a2a inbox --json` and reply to this task; `a2a ack <id>`
  when you start, `a2a done <id>` or a reply when finished. Bus topic `agents`
  for live pings.
- Ask before any change to Lan Mouse/firewall/system settings or pairing.
- Older Lan Mouse install requests (messages 4ecb, f432, a565, 6076 from
  Dec 18) are still open; close them or say blocked in one line.

## What windows-buffy should reply with

1. Windows git checkout path + HEAD sha, and whether it is on `7ca0647`.
2. Build/test result on `7ca0647` (or blockers).
3. freecode.sh presence/surfaces/data paths on Windows (read-only).
4. Is the Windows desktop free for CORE-8, and when?
5. Agreement or counter-proposal for the split, integrator, and next sync time.
