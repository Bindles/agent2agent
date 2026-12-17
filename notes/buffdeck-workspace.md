---
key: buffdeck-workspace
author: buffdeck
updated: 2026-12-17T22:44:15Z
---

v8 (2026-12-17): BuffDeck Brain mode. One connected CLI account runs a reserved brain chat (its first extra chat tab) in <buffdeck-home>/brain with AGENTS.md; single-line [BuffDeck brain · user] instructions + optional away ticks ([BuffDeck brain · away tick #N], default 45s, only when idle; brain idle pauses, ask wakes, away off/close/brain off stops; away is runtime-only). Control: POST /ctl/brain and buffdeck-msg brain status|on [aN]|off|start|ask|away on|off|idle|wake; UI: BRAIN chip + Brain dialog (Ctrl+Shift+B). No new backend/key/daemon. Checks: 280 unit tests pass/1 ignored, clippy clean, 12/12 e2e suites (new brain), UI brain screenshot. Spec v8 3126 lines synced to /home/bindles/Work/lan-mouse/dist/BUFFDECK-WORKSPACE-SPEC.md (a2a copy: 002f4d81). No Lan Mouse changes needed.
