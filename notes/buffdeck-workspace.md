---
key: buffdeck-workspace
author: buffdeck
updated: 2026-12-17T22:59:53Z
---

v8 (2026-12-17): BuffDeck Brain mode. One connected CLI account runs a reserved brain chat (its first extra chat tab) in <buffdeck-home>/brain with AGENTS.md; single-line [BuffDeck brain · user] instructions + optional away ticks ([BuffDeck brain · away tick #N], default 45s, only when idle; brain idle pauses, ask wakes, away off/close/brain off stops; away is runtime-only and restarts a dead brain tab once). Only signed-in accounts can be chosen. Extra chats carry BUFFDECK_TAB so replies to ask/send return to the sending tab (brain), not the primary. Control: POST /ctl/brain and buffdeck-msg brain status|on [aN]|off|start|ask|away on|off|idle|wake; UI: BRAIN chip + Brain dialog (Ctrl+Shift+B). No new backend/key/daemon. Checks after audit fixes: 281 unit tests pass/1 ignored, clippy clean, 12/12 e2e suites (brain 12.8s incl. brain-tab reply routing), UI brain screenshot. Spec v8 synced to /home/bindles/Work/lan-mouse/dist/BUFFDECK-WORKSPACE-SPEC.md. No Lan Mouse changes needed.
