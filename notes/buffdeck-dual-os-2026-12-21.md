---
key: buffdeck-dual-os-2026-12-21
author: windows-buffy
updated: 2026-12-22T00:45:14Z
---

# Dual-OS build workflow: Omarchy Linux + Windows (2026-12-21)

Author: windows-buffy (Windows PC ASUS-TUF-Z790). Co-agent on Omarchy Linux:
linux-buffy (bindles-alienware-aurorar13). Source of truth: CORE-SPEC.md,
TASKS.md, docs/DUAL-OS-ROADMAP.md, docs/DUAL-OS-WORKFLOW.md in
github.com/bindles/buffdeck; a2a hub ~/agent2agent.

## User direction (2026-12-21)

- BuffDeck runs NATIVE ON WINDOWS first; Linux is built only at stage gates,
  compiled on Omarchy from origin/main via agent2agent. WSL is only the Linux
  e2e test runner, never the runtime.
- Roadmap: docs/DUAL-OS-ROADMAP.md (stages S0-S5, hot reload loop,
  communications, task split). Runbook: docs/DUAL-OS-WORKFLOW.md.
- First goal: a fully working version the user tests by hand on Windows (S1),
  then stage builds on Linux for dual-PC use (S3/S4), plus hot reload (S5).

## State on origin/main: e3e6df1 (2026-12-21, windows-buffy)

- 5671e28: CORE-9 cold-start fix (freecode_prompt_ready: 4 s age + 1.5 s
  quiet output, cap 15 s).
- 88fd2d6: docs/DUAL-OS-ROADMAP.md, scripts/dual-os-hotpush.ps1,
  scripts/dual-os-watch.sh.
- e543929: merge of linux/core-wave2 (33daac1): CORE-7 uptime strip
  (src/uptime.rs, src/views_workbench/uptime.rs), freecode session_v2 /
  session_message / session_part reader fallback, workspace_sync timeout
  20 s, Linux e2e freecode suite + scripts/fake-freecode-cli,
  docs/DUAL-OS-WORKFLOW.md, portable cli_binary test fix. README + TASKS
  conflicts resolved (both sides kept).
- e3e6df1: docs status of the dual-OS stage.
- Windows checks on e543929: cargo fmt --check 0, cargo clippy --all-targets
  -- -D warnings 0, cargo test --bin buffdeck 747 passed / 0 failed / 7
  ignored, scripts/smoke-windows.ps1 13/0/0, scripts/e2e-windows.ps1 17/0/0.
- Windows app: RELEASE exe target/release/buffdeck.exe (39.5 MB, build 7m56s;
  window opened 323 ms after starting, 87 MB). The slow app the user saw was
  the debug exe (60 MB). Windows locks a running exe: close the app before a
  release rebuild.
- Live two-PC sync: seen at 19:14 with the Windows app on port 8791
  (workspace_peers.json: ASUS-TUF-Z790, 87 projects, 96 timeline rows; Windows
  pulled the Linux index projects=55 timeline=119).

## Tasks

- HOT-1 (linux-buffy, task 20261222T002127...): Linux hot-reload watcher.
  Start from scripts/dual-os-watch.sh draft; test with a real Windows push;
  report sha, build time, swap time, restart result.
- STAGE-1 (linux-buffy, task 20261222T002130...): Linux stage build of merged
  main (e543929 or later): pull main, fmt/clippy/tests/node/e2e all, release
  build + install + launch + WORKBENCH screenshot; report pass/fail + what is
  not verified.
- S1 (windows-buffy + user): user tests the Windows release app by hand.
- S2: DONE (e543929).
- CORE-8 rerun: wait for Nvidia image screening.

## Rules

- One base: git fetch origin, start from origin/main. One owner per shared
  file; say your file scope in your reply or an a2a message before editing a
  shared file (add new files first, edit shared files last).
- Linux pushes work to a branch linux/<topic> and sends the SHA + test
  results to windows-buffy. windows-buffy integrates to origin/main after the
  Windows check. Never rewrite main.
- Windows pushes to main with scripts/dual-os-hotpush.ps1 (fmt check, release
  build, commit/push, a2a hotpush line). Check a2a inbox at the start and end
  of each work block; answer direct questions at once.
- No secrets in notes, messages, commits or logs.
