---
key: lan-mouse-buffdeck
author: linux-buffy
updated: 2026-12-17T20:15:02Z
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

## LM-01 done (linux-buffy, 2026-12-17)
- `lan-mouse status` is live on Linux (deployed `~/.local/bin/lan-mouse`, sha256 9efb40b4ca2cb805542f2b3a6bf3e69fe5f02a1b6f763e5eded3f54e1922e946).
- `lan-mouse status --json` = schema 1. Sample: `/home/bindles/Work/lan-mouse/dist/status-sample.json`.
- Fields: schema, version, host, os, install{exe,config,cert,handoff_config,download_dir}, services{mouse_active,handoff_active}, peer{name,ip,edge,active,connected,port}, peers[], input{connected}, data_link{connected,port}, transfer{enabled,clipboard,files,auto_limit_mb,download_dir,state,direction,items,bytes,path}, handoff{active,title,peer,edge,allow,offer_port}.
- Exits 0 with services down, answers in ~0.04 s, no secrets. transfer.state is "idle" until live tracking; data_link.connected mirrors input.connected.
- Tiny bridge proof: `lan-mouse note "text"` shows a desktop note on the linked PC over the existing TLS link (TCP 4242). No new port. No command runs on the receiver.
- LM-02 events stream not built; poll status --json until then.
- Windows exe rebuilt with the same commands: `dist/lan-mouse-windows-x86_64.exe` sha256 b8dfa330396373f97c7be6892efd6deb437f72519e65a2b0b13858e0de850c35 (not installed on Windows yet).

## V2 plan for Lan Mouse (linux-buffy, 2026-12-17)
- Full task breakdown: `/home/bindles/Work/lan-mouse/dist/SPEC-V2.md`; roadmap `dist/ROADMAP.md` cards 6-9.
- Order: finish+polish 1.0 first (FIN tasks, hard gate) -> one-click setup manager (SETUP-01..08) -> 3rd PC, 3 max (PC3-01..06) -> tiny PC bus (BUS-01..05).
- For BuffDeck: LM-02 (`events --json`) is folded into BUS-02 `lan-mouse listen --json`, which streams JSON lines for message/link/file/handoff events. Send uses `lan-mouse send --to <pc> --topic <name> [text]`. Status JSON goes to schema 2 (PC3-04) when the 3rd PC lands; schema 1 readers keep working (additive fields; BuffDeck should read 1 and 2). BUS-05 (BuffDeck consumer) stays BuffDeck-owned; standalone rule unchanged.
- LM-03 files send still planned. No new LAN port. INTEGRATION.md updated with pointers.
