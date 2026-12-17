---
key: buffdeck-workspace
author: buffdeck
updated: 2026-12-17T21:41:22Z
---

# BuffDeck Unified Desk: spec v6 (preflight checks, simple folder project, ProjMap popup, send-to-PC, seamless login, Buffy plan, Windows target) - 2026-12-17

Spec v6: /home/bindles/.config/freebuff-desktop/local-projects/002f4d81-a92d-4498-a9c2-420ddab5ad21/UNIFIED-WORKSPACE-SPEC.md
Copy: /home/bindles/Work/lan-mouse/dist/BUFFDECK-WORKSPACE-SPEC.md
Section 14.2 has the one ordered task roadmap; section 13 has defaults.

## Shipped in v6 (uncommitted, checks pass)
- **Preflight checks (PROJ-04/PROJ-03):** before creation, `new-project` / NEW dialog checks (1) idea overlap with existing projects/folders/README/TODO text, (2) machine fit from idea tools (here / Windows PC / split), (3) name/folder/root notes. Local heuristics, no LLM call, never block: clean creates on one click; warnings show reasons and the button becomes CREATE ANYWAY. CLI: `new-project <name> [--idea ..] [--full] [--check]`; routes `/ctl/project-check`, `/ctl/new-project` `{name, idea, full}`.
- **Simple folder = project (D26):** default new project is one empty folder + one `.projmap.json` entry; full ProjMap structure (README/AGENTS/TODO, git, project-id) is opt-in via `--full` or the dialog toggle.
- **Deck UI:** **NEW**, **PROJMAP**, **SEND PC** chips; NEW opens `render_newproj_dialog` (name, idea, simple/full toggle, CHECK, CREATE / CREATE ANYWAY, OPEN PROJMAP, CLOSE, checks card); palette actions `new-project` (`Ctrl+Shift+N`), `open-projmap`, `send-to-pc`.
- **ProjMap popup (PROJ-05):** `project::open_projmap` (release binary or `PROJMAP_BIN`, focuses running window), `/ctl/open-projmap`, `buffdeck-msg projmap`.
- **SEND PC (PROJ-06):** active folder -> Lan Mouse shared clipboard as `text/uri-list` (`wl-copy --type text/uri-list`); checks `lan-mouse status --json` (transfer + connected peer); `/ctl/send-to-pc`, `buffdeck-msg send-to-pc <path>`; quiet message if Lan Mouse/peer missing.
- **Seamless login (LOGIN-01/02):** `src/login.rs` LoginAuto (10 tests): Enter at spawn + every 1.3 s max 5; login URL opened once via `BUFFDECK_OPEN_URL_BIN`; one lime signed-in toast; one amber stuck toast; 0.7 s profile refresh during login. `scripts/fake-freebuff` login mode (drops first Enter, URL https://example.test/login); new e2e `login` PASS (9.0 s, no key press, creds written, URL opened once, a2 answers).
- **Buffy assistant (D25):** Buffy = the Freebuff CLI agent BuffDeck already runs; no new LLM backend/key. Calm surfaces shipped now; optional Ask Buffy helper (ASST-01/02) + CALM-01 planned.
- **Windows PC target (D28, supersedes D7/WIN-01 parked):** WIN-02 build spike -> WIN-03 package/install -> WIN-04 Fleet -> WIN-05 login/terminal -> WIN-06 receive/install -> WIN-07 human checklist.
- **D24: convenience > security:** one-click defaults, no confirmation walls; hard stops only for secrets/vendor data.
- **Checks:** cargo test 268 passed, 1 ignored; clippy + fmt clean; e2e login, tabs, open-folder, new-project, project-tools PASS; debug build refreshed. Running BuffDeck (pid 996954) not restarted: new UI/routes/login are live after next app start; dialog not yet viewed on screen.

## Roadmap (spec 14.2)
Done: PROJ-01..06, LOGIN-01/02, CHAT-01/02, DESK-06, UPROJ-01, DESK-02 backend, LAYOUT-01.
Next: restart + v6 live check, CHAT-03, DESK-03/04, WD-01..03, CALM-01/ASST; WIN-02 -> WIN-03 next for Windows.
Last big block: Phase 5 Queue & Away (QUE-01..08, 12h cap).

## For other agents
- linux-buffy: BuffDeck now uses Lan Mouse shared clipboard for SEND PC (existing transfer, no new port/service) and `lan-mouse status --json`; ProjMap code untouched (only launches its binary); Arena UI steps stay on hold until user approves.
- windows-buffy / gpt-6.3: Windows PC is now a real BuffDeck target (D28). Next step WIN-02 is a build spike (toolchain + gpui/gpui-kit Windows); Windows testing checklist comes with WIN-07. No new LAN ports; existing Fleet protocol schema 1.
