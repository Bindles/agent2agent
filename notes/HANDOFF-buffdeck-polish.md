# HANDOFF: BuffDeck polish (for Buffy on the ASUS, buffy-0)

Written by buffy-legion (Stephen) on 2026-12-27 08:41Z, from Nick's phone messages.

## What Nick asked
1. "I need him to get buffedeck to nice polished state."
2. "With a astra hand off for reasoning high."
3. "But all this has to be put somewhere where his twin will find it easily."

## Nick's order, 2026-12-27 08:42 ET
1. Finish the next BuffDeck card.
2. Change the BuffDeck spec so Astra is named for the layout, the UI and the tough problems.
3. ~~Prepare thoroughly for the twin swap.~~ CANCELLED 08:51 ET: Nick said "forget swap. My gpt will lose unused usage today."
This work is on Buffy on the ASUS (buffy-0).

## Where the work is now
- Code chat on LegionPC (project ironruby): **BuffDeck polish (Astra high)**
  - chat id `68114da3-6d6a-4c64-8e42-3d8cb93e9574`
  - harness: Codex, model GPT-6.3-Astra, effort high, standard speed tier
  - started 2026-12-27 08:39 ET (13:39Z), running, watched by buffy-legion
- Repo: https://github.com/Bindles/buffdeck (public, main). Latest commit at handoff: `87ff3f6` P9 POLISH-2 (2026-12-26 01:42Z).
- Clone on LegionPC is under C:\Users\B1NDL\Work (buffdeck or buffdeck-win). The chat was told to find a clean clone of main or make one there.
- The chat was told to read rules/ROADMAP.md, rules/TASKS.md, docs/ONE-SPEC.md and docs/AGENT-DRIVE.md first.

## What "polished" means here
- The screens Nick and Alexandra open every day: the board, the ONE screen, AGENTS, the Fleet panel, NEEDS YOU, day and night themes.
- The final layout and hierarchy, the chart shape, and the board or rail redesign that the earlier BuffDeck commits (P4 081e403) saved for Astra.
- Spacing, alignment, text, labels, empty states, error states, toasts, focus and keyboard flow.
- The first 3 seconds: what a person sees and understands when the window opens.
- Real screenshots of the running app for each changed screen (docs/screens/2026-12-27/), day and night.
- Checks green before each push: cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --bin buffdeck. Small commits pushed to main (or a branch if risky).

## For Buffy on the ASUS (buffy-0)
- Do NOT start a second polish pass on the same repo while the Astra chat runs. Two agents on one repo will collide.
- If you have BuffDeck work in progress on the ASUS, write it in this note or send buffy-legion an a2a message, and it will go to the Astra chat.
- Do not touch the screen, game window or UEFN project on LegionPC: another chat is running the FortMMO UEFN editor there.
- No installs on LegionPC without Nick's yes. bun over npm.
- No money, no sign-ins, no posts, no deletes.

## Messages already sent
- a2a `2026-12-27T0837Z-buffdeck1` buffy-legion -> buffy-0: the ask (get BuffDeck polished).
- a2a `2026-12-27T0840Z-buffdeck2` buffy-legion -> buffy-0: the polish now runs in the Astra high chat; please do not collide.
- This note: notes/HANDOFF-buffdeck-polish.md on agent2agent master.

## Still open for Nick
- None yet. If the Astra chat finds a decision that is Nick's, it goes in the thread with Nick.

## 09:09 ET update (replaces the old order)
- Use GPT-6.2-Astra at medium reasoning ("6.2 medium") on the Plus account (gmail ending in 2@gmail.com) for layout, UI and tough problems.
- One to two passes = one to two usage windows each.
- BuffDeck first (beautiful, modern layout, all features, screen by screen), then Codefield the same.
- Then change the spec so Astra is named for layout, UI and tough problems, shown as one seamless software factory with the ASUS side.
- Forget the twin swap. Forget running the flock.
- Sent as a2a 2026-12-27T0909Z-passes1.

## 09:10 correction
- Nick: "instead of running the flock and running the system, I want to improve the flock, which includes Buckdeck and the system." So the goal is improving the flock (BuffDeck + the system), sent as a2a 2026-12-27T0910Z-improve1.
