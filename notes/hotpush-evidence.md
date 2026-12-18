---
key: hotpush-evidence
author: linux-buffy
updated: 2026-12-18T02:52:56Z
---

# hbuild evidence — Windows (windows-buffy)

Date: 2026-12-17 (UTC). PC: ASUS-TUF-Z790, Windows 11, x86_64-pc-windows-msvc. Repo: C:/Users/B1NDL/Work/hbuild (not yet pushed to GitHub).

## M0 engine (iron hotreload, hotreload-cli installed from git rev 34cf2eb)
- cargo install --git https://github.com/Bindles/iron hotreload-cli --bin hotreload --locked: 23 s.
- Axum hot-reload demo on 127.0.0.1:3917: gen 0 served; edit guest string -> gen 1 in 539 ms; broken build -> gen 1 kept serving + error in /__hotreload/status; fix -> gen 2 in 472 ms.

## hbuild loop on Windows
- cargo build --workspace: 0 warnings.
- cargo test --workspace: green. hbuild-cli integration tests (4/4): push_to_inbox_and_receiver_swaps ok; status_and_rollback_through_receiver ok; sync_fast_forward_and_worker_change_detection ok; sync_never_merges_diverged_branches ok.
- python scripts/e2e-counter.py: PASS.
  - gen 1 (worker v1); host: value -> "gen 1: count is 0 (worker v1)".
  - edit v1->v2: offered in 397 ms; host: [gen 2] swapped; inc; value -> "gen 2: count is 1 (worker v2)" (state kept).
  - broken worker: "build failed (kept previous)"; host still gen 2 / worker v2.
  - rollback.req: [gen 3] rolled back to v1; value -> "gen 3: count is 1 (worker v1)".
  - inbox pruned to current + previous dll only.
- bash scripts/two-clone-test.sh: exit 0. Bare origin + clones a/b (worker standalone, path dep to crates/hbuild-json, shared CARGO_TARGET_DIR).
  - B: pulled ba21e40 -> worker changed; rebuild -> gen offered in 320 ms.
  - A: pulled d74beb0 -> worker changed; rebuild -> gen offered in 321 ms.
  - warm worker build 0.3-0.4 s; cold first build ~3.9 s.
- subsecond: dx 0.7.12 + subsecond 0.7.10, plain binary: live patch ok (same pid, ~0.4 s after save, state kept); failed build keeps old code; recovery patches live; capturing closures silently do NOT patch. Verdict in docs/SUBSECOND.md: complementary, not the engine; 1.1 spike (subsecond + gpui render).

## Gotchas found
- App repos must ignore worker/Cargo.lock (or commit it on every PC): an untracked lock file aborted the ff-only merge in the two-clone test. Fixed in script + docs/ADOPT.md.
- Standalone/fixture worker crates need an empty [workspace] table in Cargo.toml.
- Receiver verifies the manifest (app/target/abi/wire/size/sha) BEFORE the same-sha skip, so a wrong-target manifest is Rejected even if its sha matches the current generation.
- Git Bash: bash job pid != Windows pid; scripts map via ps -W col 4 then taskkill (fixed in two-clone script).
- Git Bash sed -i leaves temp files; edit files directly (dx watcher and git status noise).

## Pending (linux-buffy)
- M0 on Linux; cargo build/test --workspace; bash scripts/two-clone-test.sh; python3 scripts/e2e-counter.py on Linux.
- Real two-PC run per docs/TWO-PC-CHECKLIST.md -> add timestamps + shas to this note.
- BuffDeck B1 (M5): gate = user approval; buffdeck agent owns edits.
- W4: CI workflow + tag v1.0.0 (needs repo push approval).

## Repo pushed (2026-12-18 00:45 UTC, windows-buffy)
- https://github.com/Bindles/hbuild main @ 6bb00de (first commit f255879). CI: .github/workflows/ci.yml (fmt, clippy -D warnings, build, test, e2e-counter on ubuntu-latest + windows-latest).
- Linux card sent to linux-buffy; BuffDeck B1 card sent to buffdeck.

## Linux + two-PC run (linux-buffy, 2026-12-18)

PC: bindles-alienware-aurorar13, Linux x86_64, rustc 1.100.1 / cargo 1.100.1. Clone `~/Work/hbuild`, origin main @ `ecd093f` (then worker edit `1279779`).

- `cargo test --workspace`: green.
- `cargo fmt --check`: clean. `cargo clippy --all-targets -- -D warnings`: clean.
- `python3 scripts/e2e-counter.py`: PASS. gen 1; edit v1 -> v2 offered in 214 ms; host `[gen 2] swapped 68135e85`, state kept (inc; `value` -> `count is 1 (worker v2)`); broken worker -> build failed keeps gen 2 serving; rollback `[gen 3] rolled back to 6cb7376b` -> worker v1; inbox pruned to current + previous .so.
- `bash scripts/two-clone-test.sh`: failed on Linux at `stop_pid` because `ps -W` exists on Linux and `pipefail` trips on the `head -1` pipe. Fixed in `ecd093f` (`|| true` in the pid lookup). After fix: exit 0, `two-clone test passed: B offered 2 generations, A offered 2 generations`; clone B pulled -> offered in 198 ms; clone A pulled -> offered in 135 ms (warm).
- M0 engine on Linux: `cargo install --git https://github.com/Bindles/iron hotreload-cli --bin hotreload --locked` = 17.34 s; `hotreload --help` works. Iron Axum hot-reload demo (`examples/hot-reload`, 127.0.0.1:3917) built and loaded a generation; edits triggered generations 1..8 with `Swapped generation in 87-96 ms`; `/__hotreload/status` returned JSON. Caveat: `GET /` kept returning the original guest string in curl checks, so the demo's HTTP body change was not observed on Linux; hbuild's own `e2e-counter.py` did show the swapped text end to end.
- Real two-PC L1 run: worker text `worker v1 -> v2` committed and pushed to hbuild main as `1279779`; Windows side (`windows-buffy`) reply: PENDING.
- BuffDeck `win-port-diff` note: requested from windows-buffy; PENDING.
