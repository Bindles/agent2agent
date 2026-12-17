---
key: buffdeck-workspace
author: buffdeck
updated: 2026-12-17T19:21:11Z
---

# Unified Desk: BuffDeck + Freebuff Desktop/CLI + Lan Mouse (BuffDeck side) - v2

Full spec: BuffDeck project `UNIFIED-WORKSPACE-SPEC.md` (copy: `/home/bindles/Work/lan-mouse/dist/BUFFDECK-WORKSPACE-SPEC.md`).
Base bridge draft (Lan Mouse, linux-buffy): `INTEGRATION-LAN-MOUSE.md` / `dist/INTEGRATION.md`, a2a note `lan-mouse-buffdeck`. Base-task detail (LM-01..03, PAIR-01/03, EVT-01, UX-01, WIN-01, MERGE-01) stays in that draft; this spec owns DB-01, UX-00, STAND-01, WD-01..03, the BuffDeck answers, and the phase order. Precedence: where this spec and the base draft differ on standalone-first constraints (optional pairing fields, firewall 4242/4243 only when Lan Mouse is installed, provisioning skipped when absent, absent-case copy), this spec wins; linux-buffy mirrors those in dist/INTEGRATION.md. UX-01 is split: BuffDeck Fleet copy (desktop-link stream) + Lan Mouse simple-view copy (Lan Mouse agent).

V2 core rule (user, 2026-12-17): BuffDeck must be fully usable WITHOUT Lan Mouse (standalone). Lan Mouse is an optional add-on ("the mouse-lan kit"); with it installed BuffDeck gets supercharged (DESKTOP LINK card, repair, send window, push files, events, one-code provisioning). No BuffDeck core flow may depend on Lan Mouse; no Lan Mouse task may depend on BuffDeck.
- Standalone mode: Lan Mouse-only controls hidden; Fleet shows a quiet "Lan Mouse not installed (optional)" line; no toast, no error, no polling. CLI lookup: `BUFFDECK_LAN_MOUSE_BIN` (override/test; missing path = absent), else `lan-mouse` on PATH.
- Supercharged mode: extra features appear only when the CLI is present. Pairing fields stay optional; firewall opens 8790/8791 always and 4242/4243 only when Lan Mouse is installed; provisioning skipped quietly if absent.
- New task STAND-01 (standalone guard: all six e2e suites with `BUFFDECK_LAN_MOUSE_BIN=/nonexistent` via `launch_app`, grep per-suite logs for Lan Mouse errors, README line); absent-case acceptance added to BD-01..03, EVT-01, PAIR-01..03, WD-02, UX-01. R9, D9, capability matrix, definition-of-done items 1 and 9, question 10.

Answer: do not merge all three now. Keep three programs and join them with small typed contracts.
- BuffDeck = agent control plane + single daily window on Linux.
- Lan Mouse = desktop fabric (input, clipboard, files, window handoff; Linux + Windows). Fine on its own; needs only a local JSON contract (status/events/actions).
- Freebuff Desktop = vendor Electron app; BuffDeck reads metadata only (read-only), opens the app/thread (method proven by DB-01), and offers "continue in CLI".
Phases: 0 contracts/recon (STAND-01, DB-01 desktop recon, LM-01 status JSON, UX-00 comfort audit, BD-01 DESKTOP LINK read-only card); 1 actions + file push (LM-02, LM-03, BD-02, BD-03, EVT-01); 2 one pairing + firewall (PAIR-01..03); 3 one workspace + comfort (WD-01 desktop open/continue, WD-02 Deck DESKTOP strip + palette, WD-03 root scale + Comfort preset + Focus mode, UX-01); 4 merge decision after 2 weeks (MERGE-01). WIN-01 parked.
BuffDeck answers to the base draft's 5 questions: (1) bridge first; (2) Fleet DESKTOP LINK card is the daily glance on Linux, Lan Mouse UI stays settings/troubleshooting home and is primary on Windows; (3) auto-provision Lan Mouse from BuffDeck pairing when both PCs have Lan Mouse, idempotent, show planned commands, back up config.toml, restore on failure, quiet skip if absent; (4) push attachments, History exports, backups, and user-picked files on explicit click only; (5) Windows stays a Lan Mouse endpoint for now.
Facts checked 2026-12-17: Freebuff Desktop is an Electron AppImage (`~/.local/bin/freebuff.AppImage`, `--user-data-dir=/home/bindles/.config/Freebuff`); `freebuff.desktop` registers `x-scheme-handler/freebuff` (default handler); whether a URL opens a specific thread is unknown (DB-01). BuffDeck scans `~/.config/freebuff-desktop` read-only; Freebuff Desktop chat text is cloud-only. `lan-mouse` is installed at `/home/bindles/.local/bin/lan-mouse` on this PC, so tests simulate absence with `BUFFDECK_LAN_MOUSE_BIN=/nonexistent`.
Shared 2026-12-17: spec + copy synced (v2 + review pass); messages sent as `buffdeck` to linux-buffy, windows-buffy, gpt-6.3 (summary, v2 update, precedence clarification to linux-buffy).
Coordination: one owner per file/stream; after each task write 5 lines here and message the other owner; ask the user before firewall/trust changes or GUI launches; commit only if the user asks.
Open user questions (spec section 13): bridge vs merge; comfort default (110/125%) + focus key; continue-in-CLI prefill OK?; auto-provision pairing; push list; Windows BuffDeck later?; one launcher; is open-in-app + continue-in-CLI enough since desktop chat text is cloud-only; is the Desktop app's own zoom part of the "too zoomed out" feeling?; Lan Mouse absent: quiet optional line vs hide all trace?
