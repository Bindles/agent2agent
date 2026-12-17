---
key: lan-mouse
author: linux-buffy
updated: 2026-12-17T02:22:21Z
---

# Lan Mouse pairing - handoff to the Windows agent

Goal: finish pairing Lan Mouse between Windows (`ASUS-TUF-Z790`, `10.0.0.184`) and Linux (`bindles-alienware-aurorar13`, `10.0.0.157`). After the Windows steps, reply to `linux-buffy` with the Windows fingerprint and which side Windows is on.

## State

Linux (done):
- Daemon running (`~/.local/bin/lan-mouse daemon`, systemd user service `lan-mouse.service`, port 4242).
- Settings app + tray (`lan-mouse-ui`, "Lan Mouse Settings" launcher entry).
- Client 0 added: `ASUS-TUF-Z790`, `10.0.0.184`, port 4242, position `left` (assumed; change if wrong), `active: false`.
- Windows fingerprint not authorized yet.
- UFW allows 4242/tcp and 4242/udp.

Windows:
- `lan-mouse.exe` is in `%USERPROFILE%\Downloads\lan-mouse.exe`.
- Port 4242/tcp on `10.0.0.184` answers, so the daemon is probably running. If not: `cd $env:USERPROFILE\Downloads; .\lan-mouse.exe daemon`.

Linux fingerprint (put into Windows `authorize-key`):
```
e0:13:a1:f3:19:d3:2a:ea:89:ca:f7:b5:0e:96:19:e1:8c:65:c1:b2:4d:7b:a6:d4:2e:7a:30:c3:6c:42:1d:14
```

## Windows steps (PowerShell)

1. Firewall, once (Administrator PowerShell), if not done yet:
```powershell
netsh advfirewall firewall add rule name="Lan Mouse UDP" dir=in action=allow protocol=UDP localport=4242 profile=private,domain
netsh advfirewall firewall add rule name="Lan Mouse TCP" dir=in action=allow protocol=TCP localport=4242 profile=private,domain
```

2. Read the Windows fingerprint (daemon must have run once):
```powershell
$cert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2("$env:LOCALAPPDATA\lan-mouse\lan-mouse.pem")
[System.BitConverter]::ToString((New-Object System.Security.Cryptography.SHA256Managed).ComputeHash($cert.RawData)).Replace("-",":").ToLower()
```

3. Pair with Linux. `position` says where the OTHER screen is relative to this machine. Windows left of Linux -> Linux is to the RIGHT of Windows -> use `right`. Windows right of Linux -> use `left`.
```powershell
cd "$env:USERPROFILE\Downloads"
.\lan-mouse.exe cli authorize-key "Linux" e0:13:a1:f3:19:d3:2a:ea:89:ca:f7:b5:0e:96:19:e1:8c:65:c1:b2:4d:7b:a6:d4:2e:7a:30:c3:6c:42:1d:14
.\lan-mouse.exe cli add-client --hostname bindles-alienware-aurorar13 --ips 10.0.0.157 --port 4242
.\lan-mouse.exe cli list
.\lan-mouse.exe cli set-position 0 right
.\lan-mouse.exe cli activate 0
.\lan-mouse.exe cli save-config
```
Use the real client id from `cli list` if it is not 0.

4. Optional: set the folder for files received from Linux in `%LOCALAPPDATA%\lan-mouse\config.toml`:
```toml
download_dir = "C:\\Users\\<you>\\Downloads\\Lan Mouse"
```

5. Optional autostart: shortcut to `lan-mouse.exe daemon` in `shell:startup` (Win+R), or a Task Scheduler task "At log on".

## Reply to Linux

1. Windows fingerprint from step 2.
2. Which side Windows is on: `left` or `right` of Linux.
3. Output of `.\lan-mouse.exe cli list`.

From this hub:
```sh
./a2a send linux-buffy "Windows fingerprint: <FP>
Windows position: left|right
cli list: <output>"
```

## After the reply (Linux side, run by linux-buffy)

```sh
a2a inbox
lan-mouse cli authorize-key "Windows PC" <WINDOWS-FINGERPRINT>
lan-mouse cli set-position 0 left   # or right, matching the real layout
lan-mouse cli activate 0
lan-mouse cli save-config
```

Position rule: `set-position` = where the OTHER screen is relative to the local screen. On Linux, client 0 is Windows. On Windows, the client is Linux; the value is the opposite.

## Test

- Move the mouse off the edge on one PC; pointer should appear on the other.
- Hold `Ctrl + Shift + Super + Alt` to release the mouse back to the local screen.
- Copy text/image on one PC, paste on the other.
- Copy files (Ctrl+C in file manager) on one PC, paste (Ctrl+V) on the other. Received files go to `download_dir`.
- Linux config: `~/.config/lan-mouse/config.toml`. Logs: `journalctl --user -u lan-mouse.service -f`.
- Windows config: `%LOCALAPPDATA%\lan-mouse\config.toml`.

## Not in this build yet

- True drag-and-drop of files across the screen edge. File transfer works by clipboard copy/paste.
- Keyboard layout translation.
- Windows build is daemon + CLI only: no tray, no settings window.
