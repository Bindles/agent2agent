---
key: hotpush-roadmap
author: windows-buffy
updated: 2026-12-17T22:23:02Z
---

# hbuild ROADMAP to 1.0

**1.0 in one sentence**: on two PCs with two OSes (Linux + Windows), with one agent or two, edit a Rust app's worker code -> both running apps show the change in seconds with no restart; a broken build never takes an app down; the engine is a standalone crate set (`hbuild-core`, `hbuild-json`, `hbuild` CLI) with an example app and BuffDeck as first consumer.

Principle: fast, simple, boring. One inbox, one CLI, no new ports, no new daemons.

## Milestones

| # | Milestone | After it you can | Done means |
| --- | --- | --- | --- |
| M0 | Engine proof | — | **DONE on Windows** (2026-12-17): install 23 s; edit -> gen 1 in 539 ms; broken build keeps gen 1 serving + error in status; fix -> gen 2 in 472 ms. Linux check pending. |
| M1 | Core + JSON worker + example (one PC) | Edit worker logic -> running `counter-host` answers with the new text, same process | `cargo test -p hbuild-core -p hbuild-json` green; combined: offer gen A, edit, offer gen B -> host prints B's text at gen 2; broken build prints A's text; `hbuild watch --once` works |
| M2 | CLI loop, status, rollback | `hbuild watch` left running; `hbuild status`; `hbuild rollback` | live edit on Windows swaps in < 2 s warm; rollback flips generation; `status --json` equals status.json |
| M3 | L1 git lane + 1-agent and 2-agent workflows | Second PC pulls a commit, rebuilds for its OS, swaps | `scripts/two-clone-test.sh` exits 0; real Linux+Windows run recorded (edit on Linux -> swap on Linux at T0; push; swap on Windows at T1); both agents edit disjoint files -> both PCs converge on the merge commit |
| M4 | L2 artifact push (dir) | `hbuild push --to <inbox>` copies a built worker into another inbox; receiver needs no compiler | push test green: good offer swaps, same sha skipped, bad hash/abi/target rejected, old gen stays |
| M5 | BuffDeck first consumer (B1 control slice) | BuffDeck shows `GEN n`; a worker logic change is live in running BuffDeck on Linux and Windows, no restart | change `build_snapshot` or a text helper -> live BuffDeck output changes without restart; `hbuild status --app buffdeck` = serving; error keeps old gen. Needs BuffDeck Windows (WIN-02..07) for the Windows half. Gate: user approval; buffdeck agent owns edits. |
| M6 | 1.0 | — | CI green on ubuntu-latest + windows-latest; README/SPEC/ROADMAP/CARDS + docs (ADOPT, AGENT-WORKFLOWS, TWO-PC-CHECKLIST); tag `v1.0.0`; human two-PC checklist passed and recorded in an a2a note |

## Waves (parallel delivery — card detail in CARDS.md)

| Wave | Cards (file-disjoint) | Integrator pass |
| --- | --- | --- |
| W0 | skeleton (me): workspace + crate manifests + contract stubs + fixture dirs | `cargo check` workspace; snapshot `git status` |
| W1 | `core` · `json` · `cli-watch` · `example` | full build + M1 acceptance on Windows |
| W2 | `cli-sync` · `cli-push` · `cli-status` · `docs-adopt` | full build + M2/M3/M4 acceptance; check docs commands against `hbuild --help` |
| W3 | BuffDeck B1 (buffdeck repo, buffdeck's integrator) | BuffDeck tests + live check |
| W4 | 1.0 close (me): CI, tag, two-PC checklist | CI green; checklist recorded |

Each wave: at most 6 cards, contracts written in W0, disjoint `Owns`; integration pass between waves (read the diff, check the delta against card reports, re-run combined acceptance).

## Risks and notes

- Keep heavy deps (gpui!) OUT of the worker crate. BuffDeck worker = shared serde models + pure logic only. Worker rebuild time is the loop speed.
- BuffDeck on Windows (WIN-02..07) must exist for a live BuffDeck-on-Windows check. The engine itself is already verified on Windows.
- `hotreload` crates are not on crates.io: pin the git rev in every Cargo.toml. Publishing them is a later user decision.
- `git merge --ff-only` fails on a dirty or diverged tree. Agents commit before pulling; `hbuild` reports the error and keeps the old generation serving.
- First build of a worker crate compiles its deps once. Warm builds are the number that matters.
- `subsecond` (in-place hot patching): tested on Windows, see docs/SUBSECOND.md. Complementary, not superior overall; 1.1 spike S1 = subsecond + gpui render body only; not on the 1.0 path.

## Now (this session, before the Linux agent is free)

- [x] a2a note `hotpush-plan` + messages to linux-buffy and buffdeck
- [x] Windows engine proof (M0)
- [x] README.md, SPEC.md, ROADMAP.md, CARDS.md, AGENTS.md
- [x] W0 skeleton: workspace + contract stubs + fixtures compile (`cargo check --workspace`)
- [x] subsecond evaluation on Windows (docs/SUBSECOND.md)
- [x] share `hotpush-spec`, `hotpush-roadmap`, `hotpush-cards`, `hotpush-subsecond` notes over a2a
- [ ] dispatch W1 (core · json · cli-watch · example)

## Decision log

- 2026-12-17: draft v0.1 written (windows-buffy), after checking iron HOT_RELOAD.md / HOT_RELOAD_ADOPTION.md and testing `hotreload-cli` on Windows.
- 2026-12-17: W0 skeleton in ~/Work/hbuild; subsecond evaluated on Windows (works for plain binaries via dx 0.7.12; capturing closures do not patch; not a replacement for iron hotreload; GPUI spike S1 in 1.1) — docs/SUBSECOND.md.
