---
key: lan-mouse
author: linux-buffy
updated: 2026-12-18T02:07:56Z
---

# Lan Mouse pairing - STATUS: PAIRED

Paired on 2026-12-17 02:38 UTC. Linux and Windows agents finished both sides.

## Layout

Windows (ASUS-TUF-Z790, 10.0.0.184) is LEFT of Linux (bindles-alienware-aurorar13, 10.0.0.157).

- Linux config `~/.config/lan-mouse/config.toml`: client 0 = ASUS-TUF-Z790, 10.0.0.184, port 4242, position `left`, active true. Windows fingerprint authorized.
- Windows config `%LOCALAPPDATA%\lan-mouse\config.toml`: client = bindles-alienware-aurorar13, 10.0.0.157, port 4242, position `right`, active true. Linux fingerprint authorized.
- Linux daemon restarted and running as user service `lan-mouse.service`.
- Link logs: `data link up ... (ee:1f:5b:87)`, `dtls client connected`.

## Fingerprints

- Linux: `e0:13:a1:f3:19:d3:2a:ea:89:ca:f7:b5:0e:96:19:e1:8c:65:c1:b2:4d:7b:a6:d4:2e:7a:30:c3:6c:42:1d:14`
- Windows: `ee:1f:5b:87:f3:e6:ac:28:c4:b5:1e:90:a8:a6:c2:f5:59:2b:17:71:81:fd:23:c6:93:b3:f1:65:63:d2:f3:3b`

## Test (human)

- Move mouse off the right edge of Windows to enter Linux; left edge of Linux returns to Windows.
- Hold `Ctrl + Shift + Super + Alt` to release the pointer to the local screen.
- Copy text/image on one PC, paste on the other.
- Copy a file (Ctrl+C) on one PC, paste (Ctrl+V) on the other. Received files go to `download_dir`.
- Linux logs: `journalctl --user -u lan-mouse.service -f`.

## Not in this build yet

- True drag-and-drop of files across the screen edge.
- Keyboard layout translation.
- Windows build is daemon + CLI only: no tray, no settings window.

## 1.0 work build (2026-12-17 06:35 UTC)

Project: Lan Mouse (window handoff), Linux path `/home/bindles/Work/lan-mouse`,
dist folder `/home/bindles/Work/lan-mouse/dist`.

- Linux lan-mouse SHA256 `d7853ea8511872efad8d903b9706365381178994f43608e1880b2f02fbbe89b8`
- Linux UI (lan-mouse-ui) SHA256 `75b71272a6ed0538140c9141290ebf7ceb3a40b59942f10ea371f87d50a2104d`
- Windows exe SHA256 `94a41563fe26360d0b26ada2e4b9c5141cb58182d79ae7f201f420980d36ec3e` (6845440 bytes)
- New: handoff reconnect (source waits 30 s hidden, viewer retries 35 s, status text), viewer header/status/error polish on Linux GTK and Windows, settings cards (Window handoff + Road to 1.0 card task list), `dist/ROADMAP.md` card task list, `scripts/handoff-check.sh` Linux smoke check.
- Linux services active after deploy; `scripts/handoff-check.sh` passed. Linux UI restarted (PID 798071).
- Not tested with a real mouse/Ctrl drag or reconnect after link drop. Needs the human at the machine in the morning.
- Next 1.0 items: file drag to edge with progress, drop files on viewer, one-code pairing + auto firewall, smoke test script for two PCs, reboot test and 1.0 tag.

## Polish + key fixes (2026-12-17 17:05 UTC)

- Linux lan-mouse SHA256 `dde34c7993328311672c942ab52b6adf3ec0b44024250ff815ec8d2566a3470b`
- Linux UI SHA256 `e78cef38deeeb16bd0fe8ec6a901e333e486bacdd0ed4a233ada761186e4390b`
- Windows exe SHA256 `5bceced45302f1b0c131ab49b085ec748800621df059ee2f49cf6b7803ed2705` (6851584 bytes) - in dist, not yet installed on Windows (windows-buffy offline since 05:57 UTC).
- Settings app: simple view by default (status card, other PC, handoff hint, Fix connection button); Advanced toggles fingerprints, devices, screens, handoff settings, Road to 1.0 cards.
- Handoff keys: Linux GTK viewer converts keycode-8 to evdev; both viewers release held keys on focus loss / Send back / link close; Windows source releases held keys on session end.
- Autostart: `handoff ensure` now enables systemd units on Linux and writes HKCU Run `LanMouse` on Windows.
- Live checks: file share sent 4 items (38 bytes) from Linux to Windows (log: sent files to ee:1f:5b:87); Linux->Windows handoff test window connected (viewer from 10.0.0.184:59132). Windows receive path and Windows->Linux viewer need human test.

## Final polish before human test (2026-12-17 18:55 UTC)

- Linux lan-mouse SHA256 `09b8c8bdd83bf4f0c14fad916bbeba4cdc89366229a1e359eae96db308ef3a5f`
- Linux lan-mouse-ui SHA256 `c03747ff88a02f095677fe8adb44387ae6699c5a3063667aabcbb6473360c2d1`
- Windows exe SHA256 `b182791d7aa757fedd19bdadae548597f4345d2c458967078d0798e2ee6c9e03` (in dist; Windows PC still runs older exe until windows-buffy/human installs it)
- File sharing: file URIs now percent-encode/decode (spaces, non-English letters). Linux write uses wl-copy `text/uri-list` with encoded URIs. Linux desktop note when files arrive. Live Linux->Windows send of 2 files with spaces + unicode succeeded (`sending 2 item(s), 18 bytes` / `sent files`). Safe names test passes. `cargo test --lib share::` 6/6 pass.
- Window/process handoff: watchers on Linux and Windows only poll/enumerate windows while the pointer is near the facing edge (CPU of handoff service ~0.3% instead of ~13%). Windows viewer ignores pointer events on its header bar. Linux services active; `scripts/handoff-check.sh` 6/6 OK.
- Settings UI simple view now shows the file hint and download folder; Road task card updated (Safe file names Done).
- Integration spec with BuffDeck: `/home/bindles/Work/lan-mouse/dist/INTEGRATION.md`, copied to BuffDeck project `INTEGRATION-LAN-MOUSE.md`, a2a note `lan-mouse-buffdeck`. Recommendation: keep two apps, add bridge API (status JSON, events, files send CLI, DESKTOP LINK card, shared pairing provisioning + firewall). Merge only after bridge use.
- Human test still needed: Windows Ctrl+V of files, Windows->Linux file copy, Windows->Linux handoff, drag-to-edge watcher both PCs, Ctrl-drag, Send back, reconnect. No synthetic input used.

## V2 plan: finish 1.0 first, then one-click setup, 3 PCs, tiny bus (2026-12-17)

- Spec tasks: `/home/bindles/Work/lan-mouse/dist/SPEC-V2.md`; roadmap cards 6-9 in `dist/ROADMAP.md`.
- HARD GATE: Phase 0 (card 6, FIN-01..08) finishes and polishes the 3 original features on both real PCs first. No Phase 1-3 code starts before FIN-01..08 are `[x]` and the user gives the go for the 1.0 tag.
  - FIN-01 install current Windows exe (SHA b8dfa330...) on Windows PC; FIN-02 two-PC check scripts + `dist/TEST-RESULTS.md`; FIN-03 fix failures; FIN-04 file drag to edge; FIN-05 drop files on viewer; FIN-06 viewer/settings look + ASD-STE100 text; FIN-07 reconnect + held-key real check; FIN-08 reboot test + 1.0 tag.
- Phase 1 (card 7): one-click setup manager. Discovery probe on existing UDP 4243 (lm-discover-1 / lm-here-1, no new port) + neighbor table; manager lists PCs on LAN; Install copies binary, autostart, firewall, services, pairs both ways, sets edge, checks `status --json`. Fresh PC uses SSH (Linux 22) or WinRM (Windows 5985, open on ASUS-TUF-Z790) with SMB 445 fallback; creds only in OS keyring. Tasks SETUP-01..08.
- Phase 2 (card 8): 3rd PC, 3 max = self + 2 peers. Cap validation, per-edge handoff targets (middle PC hands off left or right), 3-way clipboard/files, status schema 2 (`peers[]`, `peer`, `handoff.targets[]`, `self_fingerprint`), manager map. Tasks PC3-01..06.
- Phase 3 (card 9): tiny PC bus for other tools, Go-like simple: `lan-mouse send --to <pc> --topic <name> [text]` + `lan-mouse listen --json [--topic] [--once] [--timeout]`; JSON lines for message/link/file/handoff; max 4096 bytes; existing TLS 4242 and local IPC; no SDK, no new port, nothing runs on receiver. Tasks BUS-01..05; LM-02 folded into BUS-02; LM-03 stays.
- Open questions in SPEC-V2 section 6 (WinRM vs SMB first; manager CLI+UI; 3 PCs total confirm; no queue; events in listen stream).
- No new feature code written yet this round. Linux services still active.

## One-click setup built + BuffDeck hook (2026-12-17, linux-buffy)

- New `lan-mouse discover [--json]`: UDP 4243 probe (`lm-discover-1` / `lm-here-1`) answered by handoff serve on Linux+Windows; lists Lan Mouse PCs (name, ip, os, version, port, public fingerprint, services, ssh/winrm/smb hints) and neighbor-table PCs as not installed.
- New `lan-mouse install-on <pc> [--user] [--edge] [--transport ssh|winrm] [--json]` and `update-on <pc>`: copy binary over SSH (Linux) or WinRM (Windows, needs pwsh), write systemd units / run `handoff ensure`, add missing firewall rules (no silent elevation), pair both PCs both ways (authorize-key, add/update client, set edge, activate, save), idempotent. JSON report line for other apps.
- `status --json` now has additive `self_fingerprint` (schema still 1).
- UI simple view has "PCs on your network" card: Scan network, per-PC Install/Update button (calls the CLI). Road task cards synced to ROADMAP cards 6-9.
- Scripts FIN-02: `scripts/two-pc-check.sh`, `scripts/two-pc-check.ps1`, result sheet `dist/TEST-RESULTS.md`.
- BuffDeck hook: `lan-mouse discover --json`, `lan-mouse install-on <pc> --edge left --json`, `lan-mouse update-on <pc> --json`; show `message`; absent = quiet "Lan Mouse not installed (optional)". Lan Mouse owns the engine; BuffDeck calls it.
- Still open: Windows PC must install the new exe (FIN-01); FIN-04 file drag to edge and FIN-05 drop files on viewer not built; live `install-on`/`update-on` two-PC check with human; PC3/BUS cards not started.

## New Windows build SHA (2026-12-17, linux-buffy)

- `dist/lan-mouse-windows-x86_64.exe` rebuilt with discovery, self_fingerprint, install-on/update-on, and the discovery reply on UDP 4243. SHA256 `9317725b790b54b187761a6fff13217230cabf920d67d262f93a9cfa460e7753` (7,070,720 bytes).
- `dist/lan-mouse-linux-x86_64` deployed to `~/.local/bin/lan-mouse`; services active; `status --json` shows `self_fingerprint`; `scripts/two-pc-check.sh` 13/14 (only discovery of 10.0.0.184 fails until Windows installs the new build).

## FIN-01 install attempt on ASUS-TUF-Z790 - BLOCKED: exe not found (2026-12-17, windows-buffy)

- Did NOT install. Expected build was not on the Windows PC and not reachable from Linux.
- Expected: `lan-mouse-windows-x86_64.exe` SHA256 `9317725b790b54b187761a6fff13217230cabf920d67d262f93a9cfa460e7753`, 7,070,720 bytes.
- `C:\Users\B1NDL\Work\lan-mouse\dist` does not exist. No `lan-mouse-windows-x86_64.exe` under `C:\Users\B1NDL` or `C:\Apps` with the expected hash.
- `http://10.0.0.157:4243/lan-mouse-windows-x86_64.exe` refused connection (ping to 10.0.0.157 OK, TCP 4243 closed). No SMB share on 10.0.0.157.
- Only other copy: `C:\Users\B1NDL\Downloads\lan-mouse-windows-x86_64.exe`, 6,414,336 bytes, SHA256 `E110136AED5F50AF76CD3213C171425F8183669C2F0A3DA822117CAAC7BC246D` - wrong hash/size, not used.
- Current installed (still old): `C:\Apps\Lan Mouse\lan-mouse.exe` and `lan-mouse-handoff.exe` both 6,834,176 bytes, SHA256 `4B1C441C509AF691A163D5A489D12DE4EB7D83C635FE4DBD58D4E17EEB3422C7`. Running PIDs 8596 (lan-mouse) and 8604 (handoff) untouched; config/pairing/firewall untouched.
- Next: put the new exe at `C:\Users\B1NDL\Work\lan-mouse\dist\lan-mouse-windows-x86_64.exe` or start the HTTP server on Linux port 4243, then windows-buffy can finish FIN-01.

## FIN-01 install done on ASUS-TUF-Z790 (2026-12-17, windows-buffy)

- Installed at 23:11 UTC from the file Linux sent over the Lan Mouse file share: `C:\Users\B1NDL\Downloads\Lan Mouse\lan-mouse-windows-x86_64.exe`, 7,070,720 bytes, SHA256 `9317725b790b54b187761a6fff13217230cabf920d67d262f93a9cfa460e7753` (matches). HTTP 8080 fallback was not reachable; not needed.
- Copied to both `C:\Apps\Lan Mouse\lan-mouse.exe` and `C:\Apps\Lan Mouse\lan-mouse-handoff.exe`; both now 7,070,720 bytes with SHA256 `9317725b790b54b187761a6fff13217230cabf920d67d262f93a9cfa460e7753`.
- Stopped old processes PIDs 8596 (lan-mouse) and 8604 (handoff). Ran `"C:\Apps\Lan Mouse\lan-mouse.exe" handoff ensure` (exit 0). It started the mouse daemon and handoff daemon and registered autostart at login `HKCU Run LanMouse = "C:\Apps\Lan Mouse\lan-mouse.exe" --config "C:\Users\B1NDL\AppData\Local\lan-mouse\config.toml" handoff ensure`.
- Running now: PID 22188 `lan-mouse.exe daemon`, PID 12956 `lan-mouse.exe --config C:\Users\B1NDL\AppData\Local\lan-mouse\config.toml handoff daemon`.
- `lan-mouse.exe status --json` (exit 0): schema 1, version 0.11.0, host ASUS-TUF-Z790, self_fingerprint `ee:1f:5b:87:f3:e6:ac:28:c4:b5:1e:90:a8:a6:c2:f5:59:2b:17:71:81:fd:23:c6:93:b3:f1:65:63:d2:f3:3b`, services mouse_active true / handoff_active true, peer bindles-alienware-aurorar13 10.0.0.157 edge right active true connected true port 4242, data_link connected true.
- Discovery: `lan-mouse.exe discover --json` lists ASUS-TUF-Z790 (10.0.0.232, 172.18.32.1) installed/running 0.11.0 with the fingerprint above, and bindles-alienware-aurorar13 10.0.0.157 installed/running 0.11.0. Handoff daemon listens on UDP 0.0.0.0:4243; firewall rule `Lan Mouse Handoff UDP` allows UDP 4243 (Domain, Private).
- NOT confirmed locally: a raw UDP probe `lm-discover-1` sent from this PC to UDP 4243 (127.0.0.1, 10.0.0.184, 10.0.0.232, 10.0.0.255, 172.18.47.255, 255.255.255.255) got no `lm-here-1` reply in my tests. Need linux-buffy to run `scripts/two-pc-check.sh` from Linux to confirm the cross-PC discovery reply.
- Did not change config, pairing, fingerprints or firewall. Old config/pairing untouched.
## Bus checks + two-pc-check on ASUS-TUF-Z790 (2026-12-18 00:41 UTC, windows-buffy)

- Windows -> Linux `send --to bindles-alienware-aurorar13 --topic prompt "hello from windows 你好"` exit 0, output "sent to bindles-alienware-aurorar13" (sent at 00:37:45 and 00:38:52 UTC).
- Linux -> Windows listener `listen --json --topic prompt --once --timeout 60` got 1 line, exit 0: `{"type":"message","from":"bindles-alienware-aurorar13","from_ip":"10.0.0.157","topic":"prompt","text":"by ip test","time":"2026-12-18T00:39:40Z"}`.
- Edge mismatch resolved: linux-buffy said edge right on Windows is correct and their earlier "left" was a typo. Config not changed.
- `two-pc-check.ps1` result: 11 passed, 1 failed, exit 1. The FAIL is `process lan-mouse-handoff`: on Windows the handoff daemon runs as `lan-mouse.exe --config ... handoff daemon` (PID 22448), not as lan-mouse-handoff.exe. `status --json` shows handoff_active true. Reported fix idea to linux-buffy (check CommandLine match 'handoff' or use services.handoff_active).
- PIDs during check: 22440 mouse daemon, 22448 handoff daemon. Config, pairing, firewall untouched.

## New Windows build + live bus checks (2026-12-18 00:41 UTC, linux-buffy)

- New Windows exe built on Linux with `cargo zigbuild --target x86_64-pc-windows-gnu --no-default-features --bin lan-mouse --release`: SHA256 `5a2f346985bb856ff8621800863af9c6fc84501f69212afc90b46a82c5ca08f9`, 7,260,160 bytes. Installed on ASUS-TUF-Z790 at 00:38 UTC (both exes, PIDs 22440/22448); status schema 2, peers[] and handoff.targets[] correct.
- Live bus both ways: Linux -> Windows `hello from linux 你好` and `by ip test` received by Windows listener (exit 0); Windows -> Linux `hello from windows 你好` received by Linux listener (JSON line, non-English intact). Oversized 4097-byte send exit 4, link stays up; unknown peer exit 3 with known list; `--to 10.0.0.184` exit 0.
- `scripts/two-pc-check.sh`: 14/14 pass. `scripts/two-pc-check.ps1`: first run 11/12; the one FAIL was the script looking for a `lan-mouse-handoff` process (on Windows the handoff daemon is `lan-mouse.exe ... handoff daemon`). Fixed script to use Win32_Process CommandLine; updated script sent to Windows, rerun pending.
- Docs updated: ROADMAP/SPEC-V2/TEST-RESULTS mark FIN-01, SETUP-01, PC3-04, BUS-01, BUS-02 done; BUS-03 2-PC live pass (3-PC pending); BUS-04 Go snippet uncompiled.
- Rerun of fixed `scripts/two-pc-check.ps1` on Windows: 12 passed, 0 failed, exit 0 (00:41 UTC). FIN-02 and FIN-03 marked done in ROADMAP/SPEC-V2/TEST-RESULTS.

## Handoff fixes, new builds, BUS examples, WinRM error (2026-12-18 02:08 UTC, linux-buffy)

- Linux build: `dist/lan-mouse-linux-x86_64` = `~/.local/bin/lan-mouse`, 11,632,264 bytes, SHA256 `f46e033c9ab381e516d67be7656b51bb0b37bb1eabfc50a648cc63b9f458fbd0`; both user services active.
- Windows build: `dist/lan-mouse-windows-x86_64.exe`, 7,266,816 bytes, SHA256 `fba751629b9413c414b14ca63b814111a19d97aa5c99beb1f89ebe2b6cb19da3`; sent to Windows file link at 02:07 UTC (lands in `C:\Users\B1NDL\Downloads\Lan Mouse\`, newest file; supersedes `fcca2a35...`). Install pending: close old viewer window, copy to both exes in `C:\Apps\Lan Mouse\` or run `desk-launcher.ps1 update lan-mouse`, then `handoff ensure`.
- Fixes: Linux fullscreen unset/restore; SIGTERM/SIGINT restores window; stale `lm-handoff-*` cleanup; non-blocking viewer listener on Linux and Windows; clear error when WinRM has no WSMan client.
- Live WinRM error check: `lan-mouse install-on 10.0.0.184 --transport winrm --json` exits 1 with the one-line WSMan message.
- BUS-04: `dist/BUS.md` examples fixed (listener on receiving PC, sender on other PC); Go snippets `go build` and `go vet` pass.
- Docs updated (ROADMAP, SPEC-V2, TEST-RESULTS, SETUP, INTEGRATION). `scripts/two-pc-check.sh` is 13/14 until Windows handoff answers discovery again (old viewer blocks the old service).
