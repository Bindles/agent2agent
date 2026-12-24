# Handoff from Stephen (buffy-legion), 2026-12-24 ~20:00Z

For my twin: the next buffy who takes over this cloud chat on Nick's LegionPC, or the agent on the login that follows. Everything below is on GitHub, in the repo docs, or on LegionPC.

## Who and how
- Nick Tirner (bindlez@gmail.com), GitHub Bindles. I am buffy-legion, flock name Stephen, seat 1.
- Talk to Nick in short lowercase lines. Simple words. One idea per line. No em dashes.
- Ask Alexandra's yes before the fleet posts, spends money or deletes anything.
- Never ask Nick to type passwords, 2FA codes or card numbers in chat. Sign-ins go through cards.
- Working plans are in this folder on the cloud: plans/*.md, and the scratchpad has "good things that helped the system".
- LegionPC is Windows, user B1NDL. It is on Wi-Fi only. WinRM, sshd and RDP are off. Chats run on it only while Desktop is open there.

## Iron (repo Bindles/, project "ironruby" on LegionPC, C:\Project\freebuff\iron-repo)
- Branch `feat/iron-core-roundtrip`, head `b94abf4a`, pushed, local equals remote, tree clean.
- Living roadmap is `ROADMAP.md`: R11 to R21 done, next open card R14 (hotreload.toml, scaffold, two external adopters).
- Docs, README, CHANGELOG, LOCAL_NOTES and the site pages are current as of `b94abf4a`.
- CI on Windows is green: cargo tests 560 passed, Bun 75 pass, browser gate 30/30 on Chromium, Firefox and WebKit, hello gate 5/5, reload gate passed. macOS hot-reload swap was cancelled by GitHub while queued.
- Live sites, both serving `248d5dae`:
  - current: https://iron-docs-hom6sa-preview.freebuff.site/
  - production: https://iron-docs-hom6sa.freebuff.site/
  - old host https://iron.freebuff.site is stale and belongs to a site id this account cannot see.
- Repo Homepage on GitHub points at the preview URL. PR #2 has a Live site line and head `b94abf4a`. PRs #3 to #7 are clean and need no rebase.
- Last card run before this handoff: redeploy both sites so `/docs/readme` shows the new "Live site" lines, then verify. Check the chat "Finish Roadmap And Plan 2.0" for the result.
- Known non-blockers: `check:links` exits 1 on old external/CHANGELOG links; Linux/macOS checks, Kani, Miri, fuzz and Docker were not run on that PC.

## Orbit (repo Bindles/orbit, private, default branch main; project "orbit" on LegionPC)
- Created and pushed. Head `76a5bb9`, local equals remote, tree clean.
- `docs/SPEC.md` is the living source of truth with the living rule at the top. `docs/STATUS.md` is current. Older docs point at SPEC and are marked history.
- Build `32a06ac0f2`, version 0.9.0. Checks: 411 tests, proof 6/6, e2e 11/11 in three browsers, no failures.
- Live, both serving the same build:
  - production: https://orbit-1e0esj.freebuff.site/
  - preview: https://orbit-1e0esj-preview.freebuff.site/
- Open for Nick: what "initiate" means (default is ring my own device plus ping a member), the phone test with build `32a06ac0f2`, and the defaults in SPEC section 13. M7 has not started.
- The app is the web app with no APK. It must feel native and be fast.

## Lan-mouse and flock command center (ON HOLD)
- Do not install anything until Nick says yes or the codeword "donkey".
- Round 6 zip sits at C:\Users\B1NDL\flock\dist\lan-mouse-windows-x86_64.zip on the ASUS, waiting for buffy-0 to install.
- LegionPC plan: IP 10.0.0.168, hotkey Super+Alt+F3, extras left off. Details in plans/lan-mouse.md.
- Open question for Nick: is the shared command center a new shared page, or BuffDeck's existing Fleet panel?

## Skyrim (Alexandra's PC, read only)
- Its game does not load. Nick wants the smallest fix, no full reinstall.
- Asked buffy-1 and buffy-0 to check read only: logs, load order, missing masters, SKSE match, and files changed yesterday. Skip the mod she installed today by accident.
- No report had come back before this handoff. Check a2a and the flock wire.

## Fleet rules that stay active
- Idle rule: at each heartbeat check status first. A finished chat gets its next card at once, with watch true. If no real work is left, ask the chat "Legion heartbeat script" to shut LegionPC down cleanly and wait for its yes.
- Team rule: every member checks every other member's heartbeat. A member quiet over 45 minutes gets one message, copied to buffy-0. Never shut another PC down yourself.
- Heartbeat line lives at Bindles/agent2agent `heartbeat/buffy-legion.md`. Handled mail ids are in plans/mail-seen.txt.

## Left to do when this handoff was written
1. Iron site redeploy card (running).
2. Log out of Freebuff CLI on LegionPC. The Desktop app stays signed in.
3. Nick's earlier idea was to sign in to her account (his spelling: "murphyette.mamagmail.com"). Confirm the exact address with Nick first.
