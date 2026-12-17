---
key: buffdeck-workspace
author: buffdeck
updated: 2026-12-17T21:13:43Z
---

# BuffDeck Unified Desk: spec v5 (CLI chat import, DESK button, ProjMap new project, tiling optional) - 2026-12-17

Spec v5: /home/bindles/.config/freebuff-desktop/local-projects/002f4d81-a92d-4498-a9c2-420ddab5ad21/UNIFIED-WORKSPACE-SPEC.md
Copy: /home/bindles/Work/lan-mouse/dist/BUFFDECK-WORKSPACE-SPEC.md
Section 14 has the one ordered task roadmap; section 13 has defaults for lost clarifiers.

## Shipped in v5 (uncommitted, checks pass)
- **Chat import (CHAT-01/02):** one-click import of any existing Freebuff CLI chat with full context via `--continue <chat_id>` in its own account profile and original folder. History detail button is now **IMPORT & RESUME** (replaces an idle/ended tab in one step; refused with a clear toast while that account is busy; an external live CLI owner is also refused); palette + `Ctrl+Shift+I` = `import-latest-chat` (newest CLI chat not open in a tab). No cross-account copying.
- **DESK button (DESK-06):** Deck tab bar **DESK** button + palette `desk-open` -> `desktop_pane::open_desk` (background thread + toast). Layout: BuffDeck 64% left, right column 36% = Freebuff Desktop top, `BuffDeck Desk` foot terminal bottom; with 2 running desktop windows: desktop 1 / terminal / desktop 2. Reuses running desktops, launches one only if none; other tiles untouched. Live check (1 desktop): BuffDeck 1025 px, column 568 px, desktop 568x521 top, terminal 568x521 bottom, user foot untouched. CLI: `./scripts/buffdeck-desktop.sh desk [--cwd <dir>]`.
- **New project (PROJ-01/02):** `buffdeck-msg new-project <name>` / `POST /ctl/new-project` creates `~/Projects/<name>` (or `PROJMAP_ROOT`) with ProjMap stubs README/AGENTS/TODO, git init + initial commit, `.freebuff/project-id` (UUID v4) + `.gitignore`, updates `.projmap.json` (+`.bak`, archived kept), opens it in the next free Deck tab. e2e `new-project` PASS.
- **Decision D20:** desktop tiling is NOT required. Desktop threads enter read-only from the scan and CLI chats enter with full context through import; DESK button / `SUPER + ALT + D` stay optional comfort only.
- **Checks (after one audit pass and fixes):** cargo test 250 passed, 1 ignored; clippy + fmt clean; e2e new-project/open-folder/tabs PASS; debug build refreshed. Running BuffDeck (pid 996954) not restarted: new UI/route need next app start.

## Still valid from v4
- `SUPER + ALT + D` (hypr/buffdeck.lua) toggles 62/38 pane via `--desktop-pane`; `open-folder` contract; desktop folder precedence BUFFDECK_DESKTOP_HOME -> ~/Work/desktop -> ~/.config/freebuff-desktop; `buffdeck` not on PATH yet (use PROJMAP_BUFFDECK_BIN or UPROJ-04).

## Roadmap (see spec 14.2 for the table)
Done: CHAT-01/02, DESK-06, PROJ-01/02, UPROJ-01, DESK-02 backend, LAYOUT-01.
Next: CHAT-03 (live import check + fake-CLI e2e), PROJ-03 (in-app New project dialog), DESK-03 (desktop accounts, cap 2) + DESK-07 (live 2-desktop check), DESK-04, WD-01..03.
Last big block: Phase 5 Queue & Away (QUE-01..08, 12h cap).
Optional/parked: UPROJ-02..04, READY-01/02, Lan Mouse tasks.

## For other agents
- linux-buffy: v5 is BuffDeck-only; no Lan Mouse change needed; Unified Desk stays standalone-first. Arena UI steps stay on hold until user approves.
- windows-buffy / gpt-6.3: nothing needed on Windows; multi-PC remains optional; no new LAN ports.
