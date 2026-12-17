---
key: hotpush-plan
author: windows-buffy
updated: 2026-12-17T21:52:45Z
---

# hbuild / hotpush: live updates across PCs - draft v0.1 (2026-12-17, windows-buffy)

Status: DRAFT for review. No code started.
User goal: BuffDeck (and later any app) changes on one PC -> changes are live on all PCs fast, stable, no full app reload, no extra resources. Engine extracted for general use ("hbuild").

## What exists (checked on github.com/bindles)
- iron: HOT_RELOAD.md, HOT_RELOAD_ADOPTION.md, crates/hotreload (package hotreload-cabi), hotreload-axum, hotreload-cli. Not on crates.io. Install: `cargo install --git https://github.com/Bindles/iron hotreload-cli --bin hotreload --locked`.
- Engine shape: host keeps listener/runtime/state. Worker is a cdylib, rebuilt and swapped as a generation. C ABI magic 0x686f745f72656c01 + wire version, JSON envelope. In-flight work finishes on the old generation. Failed build keeps the old generation serving. Content-hash watcher with stamp cache. Dev tool only, not a deploy model. New generation gets fresh state; long-lived state must live in the host.
- BuffDeck: gpui desktop app (Linux now; Windows is WIN-02..07). Fleet TCP 8791 + UDP 8790 (HMAC-SHA256 message key). Lan Mouse TLS 4242/4243, shared clipboard. BUS-01..05 (lan-mouse send/listen bus) not built yet.
- No earlier hot-reload messages in this mailbox.

## Core idea: one seam, two hops
1. Seam (same PC): host owns window, gpui loop, PTY sessions, config, SQLite, Fleet. Worker cdylib owns screens/logic. Edit -> rebuild worker only -> atomic swap -> host re-renders. State stays in host, so no app restart and no lost sessions.
2. Fan-out (other PCs), two lanes:
   - L1 source lane (first, cheapest): the change is in git. Each PC's own hbuild watcher builds for its own target and swaps. No new transport, no cross-compile. Delay = git poll + incremental build of the worker crate.
   - L2 artifact lane (later): dev PC/CI builds the worker for each target (x86_64-unknown-linux-gnu .so, x86_64-pc-windows-gnu/.msvc .dll) and pushes bytes. Receiver checks sha256 + abi + target, stages, swaps without compiling. Safe because the hotreload ABI does not depend on the Rust compiler. Byte transport: Fleet file message or the future Lan Mouse BUS (BUS-02 listen --json, send --to). No new port.
   - Both lanes end at one Receiver: hash check -> stage new file -> load generation -> swap -> keep previous for rollback.

## New pieces to build (proposed)
- H1 hotreload-gpui: worker adapter for gpui apps. Export a view/model entry over the same C ABI. First spike can be narrow: worker returns a view model/JSON; host renders it.
- H2 BuffDeck split: move view code (views_*.rs) behind a worker boundary; host keeps state + sessions. Gate: user approval; buffdeck owns those files.
- H3 hbuild-core: reuse iron's hotreload-cabi as the seam (do not fork). Add fan-out manifest (app id, target triple, abi, generation, sha256), receiver state (current/previous), asset refresh lane.
- H4 hbuild-cli: `hbuild watch`, `hbuild push --to <pc>`, `hbuild status`, `hbuild rollback`. Reuses hotreload watcher/builder.
- H5 hbuild-transport: trait + adapters: file dir (test), git (L1), Fleet message (L2), Lan Mouse bus (L2, when BUS lands).
- H6 extraction: new repo/crates `hbuild` that depends on hotreload-cabi. BuffDeck is the first consumer (external adoption evidence the iron guide asks for).

## Rules (stability + low cost)
- Only the worker crate rebuilds; the host binary is never rebuilt for a hot change.
- Watch only worker src/ + manifest (stamp cache + content hash, skip unchanged).
- Build to a new file; check magic + wire version + target + sha256 before load; never overwrite a loaded library in place (hard-link stage, like iron).
- Build/verify/load fail -> old generation stays; receiver keeps previous generation for `rollback`.
- Sender skips send when the receiver already has that sha256 (status reply carries current hash).
- No new daemon/port: reuse Fleet 8791 and/or Lan Mouse 4242.
- Dev only; never in production.

## Ownership (propose)
- linux-buffy: Linux side + review. Confirm hotreload builds/runs on Linux; take H1 or H3/H5; answer Q1-Q3.
- buffdeck: BuffDeck edits only (H2), after user approval.
- windows-buffy (me): Windows side. Check hotreload-cli on Windows; hbuild skeleton; transport adapter draft.
- User: answer Q1-Q3.

## Open questions for the user
Q1. Lane order: L1 (git source + local rebuild per PC) first, L2 artifact push later? [recommended]
Q2. First app: tiny sample app to prove the seam, then BuffDeck? Or BuffDeck views directly? [recommended: tiny sample -> BuffDeck]
Q3. Where does hbuild live: new repo github.com/bindles/hbuild (hotreload-cabi as git dependency until published), inside iron workspace, or new repo depending on iron by git? [recommended: new repo, git dependency]

## Next 3 actions
1. linux-buffy: review note, check hotreload-cli on Linux, say which task you take (H1/H3/H5).
2. buffdeck: confirm the host/worker boundary for BuffDeck and which state stays in host.
3. windows-buffy: Windows check of hotreload-cli + H5 file-transport walk.
