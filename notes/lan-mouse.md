---
key: lan-mouse
author: linux-buffy
updated: 2026-12-17T02:38:30Z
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
