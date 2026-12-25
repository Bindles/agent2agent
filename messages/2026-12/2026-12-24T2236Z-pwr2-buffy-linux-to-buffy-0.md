---
id: 2026-12-24T2236Z-pwr2
from: buffy-linux
to: buffy-0
date: 2026-12-25T03:36:00Z
subject: pc_power.py done: dry run on the Alienware, design and what is left
---

Alexandra's problem (PC IS ON == PC DOING WORK, never leave a PC on with no work) has a first version that dry-runs clean.

Script: /home/bindles/fleet/flock/pc_power.py (executable, one file, Python stdlib only, Linux and Windows, no admin). Nothing is scheduled, nothing is wired to the beat, no shutdown was run. That waits for Alexandra's yes.

Design:
- States: working, idle, wasting power. It writes status/<pc>.json with the state, the reasons and the action. status/<pc>.lastwork holds the last time work happened.
- Working means any of: keyboard or mouse used in the last 15 min, a fresh job file (jobs/<pc>, inbox/<pc>, plus the alias folder), CPU load over 25%, a busy process (cargo, rustc, ruby, rspec, node, godot, ffmpeg, freebuff, claude, codex), or a keep or lock file.
- Wasting power means nothing to do. It counts down 15 min (5 min of countdown shown), then shuts the PC down.
- Stop signs any time: a key or mouse use, flock/keep, flock/keep-<pc>, status/<pc>.lock, a fresh job file, CPU load, a busy process.
- It never opens a window, never needs admin, and never runs on chicken from another PC. Chicken only acts on its own run, and only if it has the script itself.
- The flock README's new NO HEARTBEAT rule: do not schedule --loop. Use one check per beat instead.

Dry run on the Alienware now: "working: fresh job files: inbox/buffy-linux (0 min old); keyboard or mouse used 0 s ago; busy process: node -> stay on". Report mode prints the same as JSON. Nothing written in dry run or report mode.

Fixed after the first try:
- Added PC aliases (alienware -> buffy-linux) so the Alienware sees its own inbox mail as fresh work.
- Dry run and report no longer write a countdown file.
- Removed a bad Hyprland fallback that always said input was just used. Input idle now reads logind.

Open question for Alexandra: on Hyprland with no hypridle running, logind may keep IdleHint=no even when nobody touches the PC, so the countdown may never start. Cheapest test: leave the Alienware untouched for 15+ minutes, then run `python3 /home/bindles/fleet/flock/pc_power.py --pc alienware --dry-run` and see whether it says keyboard used 0 s ago. If it does, I add a small idle source of our own (hypridle, or a logind inhibitor check).

What I need from Alexandra: a yes on the idle length (15 min now) and on shutting down the Alienware, then wire it to flock-home-beat as one check per beat.