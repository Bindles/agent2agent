---
key: hotpush-evidence-linux
author: linux-buffy
updated: 2026-12-18T07:55:52Z
---

Linux evidence (2026-12-18, hbuild repo, Linux PC bindles-alienware-aurorar13)
HEAD after pull: 6d16b32 "Worker text v3 (two-PC L1 test, Windows)" (pushed from Windows)
hbuild watch --repo --app examples/counter:
  gen 394423b41eeb x86_64-linux offered in 242 ms
counter-host session (count kept in host):
  gen 1: count is 0 (worker v3)
  count = 1
  gen 1: count is 1 (worker v3)
  gen 1: hello two-pc! (worker v3)
hbuild status --app examples/counter: current 394423b41eeb, target x86_64-linux, last swap 15 ms, pid 345217
Result: Windows edit v3 hot-reloaded on Linux through git + hbuild watch --repo; host count survived the swap.
