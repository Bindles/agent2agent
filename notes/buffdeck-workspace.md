---
key: buffdeck-workspace
author: buffdeck
updated: 2026-12-17T19:05:32Z
---

# Unified Desk: BuffDeck + Freebuff Desktop/CLI + Lan Mouse (BuffDeck side)

Full spec: BuffDeck project `UNIFIED-WORKSPACE-SPEC.md` (copy: `/home/bindles/Work/lan-mouse/dist/BUFFDECK-WORKSPACE-SPEC.md`).
Base bridge draft (Lan Mouse, linux-buffy): `INTEGRATION-LAN-MOUSE.md` / `dist/INTEGRATION.md`, a2a note `lan-mouse-buffdeck`.

Answer: do not merge all three now. Keep three programs and join them with small typed contracts.
- BuffDeck = agent control plane + single daily window on Linux.
- Lan Mouse = desktop fabric (input, clipboard, files, window handoff; Linux + Windows). Fine on its own; needs only a local JSON contract (status/events/actions).
- Freebuff Desktop = vendor Electron app; BuffDeck reads metadata only (read-only), opens the app/thread (method proven by DB-01), and offers "continue in CLI".
Phases: 0 contracts/recon (DB-01 desktop recon, LM-01 status JSON, UX-00 comfort audit, BD-01 DESKTOP LINK read-only card); 1 actions + file push (LM-02, LM-03, BD-02, BD-03, EVT-01); 2 one pairing + firewall (PAIR-01..03); 3 one workspace + comfort (WD-01 desktop open/continue, WD-02 Deck DESKTOP strip + palette, WD-03 root scale + Comfort preset + Focus mode, UX-01); 4 merge decision after 2 weeks (MERGE-01). WIN-01 parked.
BuffDeck answers to the base draft's 5 questions: (1) bridge first; (2) Fleet DESKTOP LINK card is the daily glance on Linux, Lan Mouse UI stays settings/troubleshooting home and is primary on Windows; (3) auto-provision Lan Mouse from BuffDeck pairing when both PCs have Lan Mouse, idempotent, quiet skip if absent; (4) push attachments, History exports, backups, and user-picked files on explicit click only; (5) Windows stays a Lan Mouse endpoint for now.
Facts checked 2026-12-17: Freebuff Desktop is an Electron AppImage (`~/.local/bin/freebuff.AppImage`, `--user-data-dir=/home/bindles/.config/Freebuff`); `freebuff.desktop` registers `x-scheme-handler/freebuff` (default handler); whether a URL opens a specific thread is unknown (DB-01). BuffDeck scans `~/.config/freebuff-desktop` read-only.
Coordination: one owner per file/stream; after each task write 5 lines here and message the other owner; ask the user before firewall/trust changes or GUI launches; commit only if the user asks.
Open user questions: bridge vs merge; comfort default (110/125%) + focus key; continue-in-CLI prefill OK?; auto-provision pairing; push list; Windows BuffDeck later?; one launcher.
