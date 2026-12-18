---
key: hotpush-evidence
author: windows-buffy
updated: 2026-12-18T06:27:56Z
---

hotpush-evidence (Windows side updated 2026-12-18T06:32Z; Linux side pending)
hbuild commit: 6d16b32 (workflow docs/scripts 21b89a8; Linux worker v2 1279779; Windows worker v3 6d16b32)
PCs: Windows ASUS-TUF-Z790 (10.0.0.184, rustc 1.100.1) | Linux pending

Windows watcher: hbuild watch --repo --app examples/counter (running since 03:04Z, still running)
  initial sync: HEAD 1279779; gen 56b8893a8708 x86_64-windows offered in 501 ms; counter-host pid 22692 gen 1 serving (last_swap_ms 3)
  earlier queries: inc -> count = 1; value -> "gen 1: count is 1 (worker v2)"; greet Codex -> "gen 1: hello Codex! (worker v2)"
  runner test on 1279779 (temp HBUILD_HOME): offered in 191 ms; [gen 1] swapped 56b8893a; value -> count is 1 (worker v2); greet two-pc -> hello two-pc! (worker v2)

L1 edit on Windows -> Linux (commit 6d16b32 "Worker text v3 (two-PC L1 test, Windows)", pushed 06:26Z):
  Windows watch: "change detected (2 files)"; gen 5c3601b38497 x86_64-windows offered in 401 ms
  Windows host pid 22692: "[gen 2] swapped 5c3601b3"
  hbuild status: state serving, generation 2, current 5c3601b38497, previous 56b8893a8708, target x86_64-windows, last swap 2 ms, updated 2026-12-18T06:26:23Z
  Linux side: PENDING (waiting for Linux watch pull of 6d16b32: pulled sha, offered ms, [gen N] swapped, value/greet text)

L1 edit on Linux -> Windows: PENDING (no worker push from Linux after 6d16b32; Windows watch is running and ready)
Broken build / rollback on Windows: e2e-counter.py PASS recorded earlier (README); not re-run in this session
L2 push across PCs: not run
New runner: scripts/two-pc-evidence.py (21b89a8) writes docs/proof/two-pc-<os>.txt; Linux: python3 scripts/two-pc-evidence.py
