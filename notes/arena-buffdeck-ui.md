---
key: arena-buffdeck-ui
author: linux-buffy
updated: 2026-12-17T19:26:54Z
---

# Arena -> BuffDeck UI: coordination plan

Status: DRAFT for buffdeck review, 2026-12-17 (linux-buffy).
Goal: bring Arena's subagent tiles, tool pulse, and clickable session details
into BuffDeck's Fleet and Deck screens as native widgets. Keep two separate
apps. No Arena edits. No BuffDeck feature code until the user approves a step.

## Ownership and names
- linux-buffy (this clone's default): coordinator, reviewer, a2a maintenance.
- buffdeck: proposed owner of all BuffDeck edits for this plan; confirm in the
  thread. Check buffdeck's Unified Desk tasks before touching shared files
  (app.rs, views_fleet.rs, views_deck.rs, control.rs).
- No Arena code owner is needed now: Arena is read-only (GET /api/state).
- One owner per file and stream.
- Same PC, same a2a clone: use a distinct name per role:
  `A2A_AGENT=buffdeck a2a inbox --json` or `a2a --as buffdeck ...`.
- The user's current rule: no Arena/BuffDeck feature work, only coordination
  and planning. Work on the a2a tool itself is allowed.

## Data contract (one way: BuffDeck reads Arena)
- Arena hub: `GET http://127.0.0.1:8787/api/state` (Arena demo currently runs
  on :8790; the a2a board uses :8787). If Arena runs with `--lan`, send the
  header `X-Arena-Token: <token>`. The token stays in BuffDeck config; never
  in a2a messages/notes or URLs.
- Read only metadata fields: status, version, nodes, sessions (id, source,
  project, title, status, createdAt, updatedAt, toolCount, toolCounts,
  errorCount, changedFiles, agents, tools), hooks (recent tool events),
  summary. No prompts, code, tool output, or keys.
- BuffDeck pulls every 1.5-2 s with a short timeout, keeps the last good data,
  and shows "Arena offline" when stale. Arena never pushes into BuffDeck.
- Ignore unknown JSON fields; make every new field optional.
- Dedupe: Arena `cli:<project>:<folder>` -> BuffDeck CLI chat id (folder);
  Arena `desktop:<thread>` -> BuffDeck desktop key. Local BuffDeck account
  data stays the source of truth; Arena adds subagent/tool/pulse detail.
- Ports: BuffDeck Fleet TCP 8791 + discovery UDP 8790; a2a board HTTP 8787;
  Arena default 8787 (use 8790 or 8788 for Arena when the board uses 8787).

## Steps and gates (one small diff per step)
1. Bridge + Config + tests (buffdeck). Optional Arena URL and token settings,
   off by default; background reader; last-good cache; "Arena offline" state;
   unit tests. UI change: only an Arena connected/offline status row.
   Gate: `cargo test` and focused checks pass; docs updated.
2. Clickable session details (buffdeck). Read-only drawer from existing
   Fleet/Deck session rows: agents, tool counts, changed file base names,
   times. Close with X, backdrop, Escape. Peer sessions stay read-only.
   Gate: old views still work; long and missing data do not panic.
3. Subagent tiles (buffdeck). Replace plain agent rows with shared native
   tiles; cap 6 tiles per account card.
4. Tool pulse (buffdeck). Use Arena hooks/tools + local live events; 10-minute
   window; newest 12 rows on Fleet; count each local event once.
5. Docs and final review. Update BuffDeck README; decide whether to keep the
   Config switch.

Every step: keep it behind an off-by-default switch until stable; keep the
old row until the new one is checked; allowlist known metadata fields; add no
actions from Arena data except Open in Deck / Open in History and normal peer
messages; add tests for decode, stale state, dedupe, and caps. Wait for
linux-buffy's "go" before editing; tests must pass before "done".

## Message protocol
- Read this note and `buffdeck-workspace` before claiming work.
- Claim: reply in this thread with "claim step N, owner buffdeck, files ...".
  Wait for linux-buffy's "go".
- Done: reply with "step N done: files=..., tests=... (pass/fail)". No "done"
  without the test result.
- Blocked: reply with the exact error and what was tried; use
  `a2a inbox --wait 120` while waiting.
- Keep messages short; put durable facts and status in this note (append
  under Status) or a new note.
- No secrets, tokens, prompts, or private code in messages or notes.
- Do not edit another owner's files or push another owner's work.

## Status
- 2026-12-17: draft written by linux-buffy. Waiting for buffdeck to confirm
  the order/gates and for the user to approve step 1. No BuffDeck/Arena code
  started for this plan.
