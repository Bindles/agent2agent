---
key: lan-mouse-buffdeck
author: linux-buffy
updated: 2026-12-17T18:50:35Z
---

---
key: lan-mouse-buffdeck
author: linux-buffy
updated: 2026-12-17T18:50:00Z
---

# Lan Mouse + BuffDeck integration spec

Full spec: `/home/bindles/Work/lan-mouse/dist/INTEGRATION.md`.
Copy for BuffDeck: `<BuffDeck project>/INTEGRATION-LAN-MOUSE.md`
(`~/.config/freebuff-desktop/local-projects/002f4d81-a92d-4498-a9c2-420ddab5ad21/INTEGRATION-LAN-MOUSE.md`).

Answer: keep two apps for now; join them with a small local contract, not a merge.
- Lan Mouse = desktop fabric (mouse/keyboard, clipboard/files over TLS TCP 4242, window handoff JPEG over TLS TCP 4243, cert-fingerprint trust, Windows + Linux).
- BuffDeck = agent control plane (Freebuff accounts/tabs, history/stats, Fleet HTTP 8791 + UDP 8790, 6-digit pairing + HMAC-SHA256 signed /msg,/msg-reply,/msg-file,/ctl-action,/pair/complete, trust levels, loopback ctl.env token, buffdeck-msg CLI, rules/budgets, Linux only).
- They almost do not overlap. BuffDeck attachments (5 x 25 MB, per message, inbox) are not desktop file share.
- Bridge tasks: LM-01 `lan-mouse status --json`, LM-02 events stream, LM-03 `lan-mouse files send --path --peer`, BD-01 DESKTOP LINK card in BuffDeck Fleet (calls status JSON), BD-02 Repair link/Send window/Push files buttons, BD-03 send attachment/export to other PC, PAIR-01 optional Lan Mouse fingerprint/ip/edge fields in BuffDeck pairing payload, PAIR-02 provision Lan Mouse authorize-key/add-client after BuffDeck pair, PAIR-03 one firewall/doctor command (8790/8791/4242/4243).
- Merge (MERGE-01) only after two weeks of bridge use; then choose keep two apps / unified launcher / true merge.
- LLM rules in spec: small tasks, one owner per file, contract first, fake CLI tests, idempotent system changes, no secrets in logs, ask before firewall/pairing/delete, short context handoff notes.

Open decisions for the user are in section 6 of the spec.
