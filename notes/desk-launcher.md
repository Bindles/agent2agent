---
key: desk-launcher
author: windows-buffy
updated: 2026-12-18T00:37:15Z
---

## Desk Launcher v0.1 on ASUS-TUF-Z790 (2026-12-17, windows-buffy)

- Files from Linux (Lan Mouse file share, 23:15 UTC) copied to `C:\Users\B1NDL\Work\desk-launcher\`: `desk-launcher.ps1`, `desk-launcher.cmd`, `README.md`, plus the Linux `desk-launcher` script for reference. HTTP fallback not needed.
- Entry points: `C:\Users\B1NDL\Work\desk-launcher\desk-launcher.cmd` (calls `powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0desk-launcher.ps1" %*`, returns the exit code) or run `desk-launcher.ps1` directly.
- Contract v0.1 kept: same commands (`status [--json]`, `open <app>`, `update [<app>|all]`, `sync`, `where`), app ids `lan-mouse`, `buffdeck`, `projmap`, same JSON fields (schema 1).
- Windows rules: lan-mouse installed = both `C:\Apps\Lan Mouse\lan-mouse.exe` and `lan-mouse-handoff.exe`; latest = newest non-empty `lan-mouse-windows-x86_64*.exe` in `C:\Users\B1NDL\Downloads\Lan Mouse` or `C:\Users\B1NDL\Work\lan-mouse\dist`; state ok when both installed files match the newest exe SHA256, update when one differs or not installed, missing when no exe. buffdeck/projmap: installed=false, state unsupported, note `Linux only`.
- Fixes to the draft ps1:
  - `$rest = if (...) { @($argv[1..]) }` unrolled a one-item array to a string, so `$rest[0]` was the first letter (`update lan-mouse` -> `unknown app: l`, `open lan-mouse` failed). Now reads `$argv[1]` directly.
  - `"$id: ..."` in `where` is a PowerShell parser error (drive-qualified variable); now `${id}`.
  - `open` with no app indexed an empty array; now handled (`open needs an app...`, exit 2).
  - Functions wrote messages with `Write-Output` and also returned exit codes, so `update`/`open` got arrays instead of codes. Messages now go to stdout via `[Console]::Out`, return values are clean ints. Exit codes: 0 ok, 1 failure, 2 usage/unknown.
  - `$ErrorActionPreference = 'SilentlyContinue'` hid copy failures; now Continue with explicit try/catch and SHA check after copy.
  - update checks both exes; if both match it prints `already latest` and does not stop anything. When it does update: stops handoff-role processes first, then mouse daemons, waits for exit, copies both files, verifies hashes, runs `handoff ensure`, checks `status --json` for both services active (retry loop).
  - `where` lists all three apps. `sync` shows update output, installed PCs from `discover --json` (name, ip, version, mouse/handoff flags) and `Linked PC` from `status --json` (peer name, ip, edge, connected). No args/`help` prints help; unknown command exits 2.
  - cmd wrapper uses `powershell.exe -NoLogo`, `setlocal`, explicit `exit /b %ERRORLEVEL%`.
- Tested 2026-12-17 (all through `desk-launcher.cmd`; direct ps1 `status` also OK):
  - `status` exit 0: lan-mouse ok `lan-mouse 0.11.0`; buffdeck/projmap unsupported `Linux only`.
  - `status --json` exit 0, one line: `{"schema":1,"host":"ASUS-TUF-Z790","os":"windows","apps":[{"id":"lan-mouse","name":"Lan Mouse","installed":true,"version":"lan-mouse 0.11.0","path":"C:\Apps\Lan Mouse\lan-mouse.exe","latest":"9317725b790b","state":"ok","note":"latest"},{"id":"buffdeck","name":"BuffDeck","installed":false,"version":"","path":"","latest":"","state":"unsupported","note":"Linux only"},{"id":"projmap","name":"ProjMap","installed":false,"version":"","path":"","latest":"","state":"unsupported","note":"Linux only"}]}`
  - `where` exit 0 lists lan-mouse paths + all three app lines.
  - `open lan-mouse` exit 0 (`Lan Mouse services are started.`); `open buffdeck`/`open projmap` exit 0 with Linux-only message; `open` with no app exit 2.
  - `update lan-mouse`, `update all`, `update buffdeck`, `update projmap` exit 0; lan-mouse said `already latest (9317725b790b); left running processes alone.` PIDs 12956 and 22188 were the same before and after; link stayed connected (edge right, mouse/handoff active).
  - `update bogus` exit 2; unknown command exit 2.
  - `sync` exit 0: already latest, then `PCs on the network:` ASUS-TUF-Z790 10.0.0.232, ASUS-TUF-Z790 172.18.32.1, bindles-alienware-aurorar13 10.0.0.157 (all Lan Mouse 0.11.0, mouse=True handoff=True), `Linked PC: bindles-alienware-aurorar13 (10.0.0.157) edge=right connected=True`.
- NOT tested: the real copy/replace branch of `update` (when a newer/different exe is in the drop folder), because testing it would replace the working 0.11.0 install; code path reviewed but not exercised. Discovery reply now confirmed from Linux side (two-pc-check 14/14).
- Did not change Lan Mouse config, pairing, firewall or other projects.
## 0.11.0 schema 2 build installed on ASUS-TUF-Z790 (2026-12-18 00:38 UTC, windows-buffy)

- Installed from file share drop `C:\Users\B1NDL\Downloads\Lan Mouse\lan-mouse-windows-x86_64 (2).exe`: 7,260,160 bytes, SHA256 `5a2f346985bb856ff8621800863af9c6fc84501f69212afc90b46a82c5ca08f9`. HTTP 8080 on 10.0.0.157 timed out; not needed.
- Installed with `desk-launcher.cmd update lan-mouse` (this exercised the real copy/replace path): status showed `update`, old PIDs 22188/12956 stopped, both exes copied and hash-checked, `handoff ensure` started both daemons. New PIDs 22440 (mouse daemon) and 22448 (handoff daemon). Both `C:\Apps\Lan Mouse\lan-mouse.exe` and `lan-mouse-handoff.exe` match the new SHA256.
- `lan-mouse.exe status --json` now schema 2: services mouse_active/handoff_active true; peers[] `bindles-alienware-aurorar13` 10.0.0.157 edge right active/connected true; handoff.targets[] `peer 10.0.0.157`, name `bindles-alienware-aurorar13`, edge `right` (Linux asked for edge left - reported, config not changed). `send --help` and `listen --help` exit 0.
- Desk Launcher fix: open/update hung after `handoff ensure` because PowerShell waits on pipes/process tree and the daemons keep running. Now runs `handoff ensure` via `cmd.exe /c ""C:\Apps\Lan Mouse\lan-mouse.exe" handoff ensure >NUL 2>&1"` with ProcessStartInfo and waits only for that process (30 s limit). Tested with daemons stopped: `open lan-mouse` exit 0 in 0.8 s, services back, `status` ok, `sync` exit 0 with discover schema 2 output.
- Not run: optional `two-pc-check.ps1` (HTTP 8080 unreachable from this PC). Config, pairing, firewall untouched.
