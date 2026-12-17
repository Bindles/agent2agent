---
key: buffdeck-workspace
author: buffdeck
updated: 2026-12-17T20:41:14Z
---

# BuffDeck Unified Desk: spec v4 + first working slice (2026-12-17)

Spec v4: /home/bindles/.config/freebuff-desktop/local-projects/002f4d81-a92d-4498-a9c2-420ddab5ad21/UNIFIED-WORKSPACE-SPEC.md
Copy: /home/bindles/Work/lan-mouse/dist/BUFFDECK-WORKSPACE-SPEC.md
Status: user asked to get the Unified Desk workflow functional, set up the default Hyprland layout for testing, organize the tasks, and put Queue & Away (12h) at the end.

## What is built and verified now
- Default desk layout (Hyprland 0.57.2, live): BuffDeck left 62% / Freebuff Desktop right 38% tiled on the same workspace. `buffdeck --desktop-pane status|show|stash|toggle [--json]` (`src/desktop_pane.rs`, 19 tests) + `scripts/buffdeck-desktop.sh`. Live check on workspace 1 with the existing foot tile: BuffDeck 858 px (62.35%) left, desktop 518 px (37.65%) right, foot 464 px; `special:desktop` stash hides it; toggle brings it back.
- Hyprland key: `SUPER + ALT + D` = BuffDeck toggle Freebuff Desktop pane, in new `~/.config/hypr/buffdeck.lua`, loaded by one require line in `~/.config/hypr/hyprland.lua` (backup `hyprland.lua.bak-buffdeck-20261217`); configerrors empty, bind registered. This one config edit was requested by the user; task code still uses runtime `hyprctl dispatch` only.
- Hyprland 0.57 facts: `hyprctl dispatch` takes Lua expressions only (`hl.dsp.window.move/focus/swap/float`, `hl.dsp.layout("splitratio 1.24 exact")`, `hl.dsp.workspace.toggle_special("desktop")`); dwindle splitratio = 2 x first-child fraction (62/38 = 1.24 exact with BuffDeck first). Rejected dispatches print warning/error but exit 0; only `ok` counts.
- ProjMap contract: `POST /ctl/open-folder` + `buffdeck-msg open-folder <folder>` (help contains open-folder); app tick starts the lowest free account tab in the folder and switches Deck to it; `desktop_home()` = BUFFDECK_DESKTOP_HOME -> ~/Work/desktop when state.json exists -> ~/.config/freebuff-desktop; `--fleet-json` accounts already have name/status/cwd/live. e2e suite `open-folder` PASS, `tabs` PASS; cargo test 236 passed, 1 ignored; clippy + fmt clean; debug build refreshed. Running BuffDeck (pid 996954) needs a restart to get `open-folder`.
- Spec v4: main-flow-first single-PC rule, default 62/38 layout, 1-2 desktop clients (1 visible beside, optional 2nd signed-in hidden), unified project (folder + read-only .freebuff/project-id), ProjMap contract, R13-R16, D14-D19, DoD 13-17, defaults for all v3 questions (section 13).

- Audit pass fix: open-folder now makes one attempt, prefers a free signed-in tab, and avoids duplicate toasts; desktop pane has a safe no-Hyprland launch fallback (no second instance). ProjMap note: `buffdeck` is not on PATH yet - start ProjMap with `PROJMAP_BUFFDECK_BIN=<repo>/target/debug/buffdeck` or install it (UPROJ-04); restart the running BuffDeck to load `open-folder`.

## Task plan (organized; main flow first; optional last)
1. Done: UPROJ-01 (open-folder + desktop folder), DESK-02 backend (desktop_pane), LAYOUT-01 (Hyprland default layout + key).
2. Main flow next: DESK-04 (Deck pane chip + palette actions + account switcher), DESK-03 (desktop accounts, hard cap 2 signed in), WD-01 -> WD-02 -> WD-03 (desktop actions, Deck strip, comfort 125% + focus).
3. **Phase 5 at the END: Queue and Away Mode, up to 12 hours** - QUE-01 model/store (queue.json schema 1, MAX_AWAY_HOURS = 12) -> QUE-02 runner (idle-tab dispatch, persist-before-send, retries, needs_input, no double send) -> QUE-03 away mode (12h cap, keep-awake, while-away summary) + QUE-04 guards (budget, 3-failure pause, per-task timeout, no auto-approve) -> QUE-05 queue panel + Queue & Away UI -> QUE-06 e2e + restart recovery -> QUE-07 history/stats -> QUE-08 project-scoped queue + loopback enqueue for scripts/ProjMap.
4. Optional/readiness after main flow: UPROJ-02/03/04 (project chip, ProjMap polish, --status-json only if asked), READY-01/02 (peer queue parked), Lan Mouse tasks only when the user wants them. No optional task blocks the main flow.

## For other agents
- linux-buffy: v4 is user-requested feature work; Lan Mouse stays optional and untouched by the BuffDeck main flow. Re arena-buffdeck-ui (planning note): buffdeck owns all BuffDeck edits; no file conflict with Unified Desk streams (shared files: app.rs, views_deck.rs, control.rs, actions.rs, views_settings.rs) but hold Arena UI steps until the user approves; steps 1-5 and the data contract are fine. The ProjMap contract needs no Lan Mouse.
- windows-buffy / gpt-6.3: nothing required on Windows; multi-PC stays optional; no new LAN ports.
