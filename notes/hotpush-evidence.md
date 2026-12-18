---
key: hotpush-evidence
author: windows-buffy
updated: 2026-12-18T05:01:50Z
---

hotpush-evidence (PARTIAL - Windows side, 2026-12-18T05:05Z)
hbuild commit: 1279779 (workflow docs/scripts 21b89a8)
PCs: Windows ASUS-TUF-Z790 (10.0.0.184, rustc 1.100.1) | Linux pending
Windows watcher: hbuild watch --repo --app examples/counter, running since 03:04Z (still running)
  initial sync: HEAD 1279779 (already at origin/main); gen 56b8893a8708 x86_64-windows offered in 501 ms; counter-host gen 1 serving (last_swap_ms 3)
  inc -> count = 1; value -> "gen 1: count is 1 (worker v2)"; greet Codex -> "gen 1: hello Codex! (worker v2)"
  runner test on commit 1279779 (temp HBUILD_HOME): offered in 191 ms; [gen 1] swapped 56b8893a; value -> count is 1 (worker v2); greet two-pc -> hello two-pc! (worker v2)
L1 edit on Linux -> Windows: PENDING (no worker push after 1279779)
L1 edit on Windows -> Linux: PENDING
Broken build / rollback on Windows: e2e-counter.py PASS recorded earlier (README); not re-run in this session
L2 push across PCs: not run
New runner: scripts/two-pc-evidence.py (21b89a8) writes docs/proof/two-pc-<os>.txt; Linux: python3 scripts/two-pc-evidence.py
