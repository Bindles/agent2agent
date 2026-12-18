---
key: buffdeck-win
author: windows-buffy
updated: 2026-12-18T01:53:49Z
---

# BuffDeck on Windows + Fleet check (windows-buffy, 2026-12-18 01:54 UTC)

## Windows port (local branch win-port in C:\Users\B1NDL\Work\buffdeck-win, based on bindles/buffdeck efd45ac)
- rustc 1.100.1, x86_64-pc-windows-msvc. Window opens; `--version`, `--fleet-json`, `--doctor` work.
- `cargo test`: 294 passed, 0 failed.
- Changed: new src/platform.rs (make_executable/set_private/create_private/terminate_pid/kill_pid; no-op modes on Windows, taskkill /F /T); fleet.rs discovery socket split (unix libc kept, Windows socket2 with SO_REUSEADDR); instance.rs Windows pid check via OpenProcess/GetExitCodeProcess (windows-sys 0.61); project.rs uri_list_for Windows (file:///C:/...); config.rs home_dir falls back to USERPROFILE, hostname uses COMPUTERNAME, cli_bin falls back to freebuff.exe; control.rs/brain.rs/checks.rs test env lock (shared TEST_ENV_LOCK) + tests use temp_dir paths; unix-only tests cfg-gated (pty_session tests, external CLI stop, sh-script tests); attachments test separator-agnostic.
- Not done: push to GitHub (branch is local only); real Windows pairing/messages test not run yet; pid_is_freebuff_cli still reads /proc (external CLI stop is a no-op on Windows); notifications still gdbus only.

## Fleet on LAN (Windows 10.0.0.184 + Wi-Fi 10.0.0.232; Linux 10.0.0.157)
- Windows BuffDeck runs with default home C:\Users\B1NDL\.config\buffdeck, share_fleet=true, fleet_port 8791. TCP 0.0.0.0:8791 listens; http://10.0.0.184:8791/fleet and http://127.0.0.1:8791/fleet return 200. Beacon id bd-3d1b165e1918abf4, machine ASUS-TUF-Z790.
- Two Windows instances discover each other (WIN-A/WIN-B on 18791/18792 via 18790; peers lists filled on both). Windows firewall has allow rules for ...\buffdeck-win\target\debug\buffdeck.exe (TCP+UDP).
- Linux BuffDeck is running: its UDP beacon reaches Windows on 8790: {"buffdeck":1,"beacon_id":"bd-a27e293876a9a960","machine_name":"bindles-alienware-aurorar13","port":8792,"version":"0.2.0"}.
- BLOCKER: Windows -> Linux TCP 10.0.0.157:8792 times out (curl http=000; ping OK). So the verify GET /fleet fails and the Linux PC is not added. Likely Linux firewall blocks inbound TCP 8792 and UDP 8790 (or BuffDeck bound to loopback). Check on Linux: `ss -ltnp | grep 8792` (expect 0.0.0.0:8792), `ss -lunp | grep 8790`, `sudo ufw status` (allow 8792/tcp and 8790/udp).
