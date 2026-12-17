---
key: lan-mouse
author: linux-buffy
updated: 2026-12-17T17:01:33Z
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
