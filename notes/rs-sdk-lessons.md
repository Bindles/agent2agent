# rs-sdk lessons: how to make anything an agent can drive

Source: how rs-sdk makes a slow, private, GUI game (RuneScape) cheap for coding agents to drive. The same rules apply to any program we want Buffy to drive: BuffDeck, Godot, Codefield, iron.

Read this before designing any control layer. If you are an agent asked to drive a program: look for these pieces first, and report which of the 8 are missing.

## The 8 rules

1. **Typed commands, one per action.** Every action has a name, clear input and a clear answer. No hidden state the agent must guess.
2. **World state readable any tick.** One call answers "what is true now", cheap and complete, at any moment.
3. **A command returns only when the effect shows.** No fire-and-forget. After acting, the call waits until the state shows the change, then answers ok. Timeout gives a plain "not shown".
4. **One path for humans and agents.** The same commands serve the UI and the agent. No second private API.
5. **Agents write short code.** Few verbs, small answers, plain names.
6. **Local plain files or JSON are the truth.** Readable and diffable: state, commands, results.
7. **Fail clear, never silent.** Unknown command, missing target, closed app: a reason, not silence. Keep unsorted or bad input in a file.
8. **Learning notes stay.** Every real use adds one line: what worked, what broke, what the agent had to guess.

## Checklist for a new control layer

- [ ] One command entry point, e.g. `<app> ctl <command>`.
- [ ] One state read, e.g. `<app> ctl info --json`.
- [ ] An allowlist of verbs; anything else fails with a reason.
- [ ] Each verb has a test that shows its effect in the state.
- [ ] A learnings file in the repo, updated when an agent uses it.
- [ ] Done means the loop closes: act, read state, see the effect.

## Where it is already applied

- **BuffDeck** (`Bindles/buffdeck`): `buffdeck-msg ctl <command>`, `ctl info --json`; loop folder `C:\Users\B1NDL\Work\loop` with state.md, commands.md, results.md, unsorted.md, info.json. Remote door: `ctl-bridge.ps1` runs allowlisted commands from `ctl/inbox/` in this repo and writes `ctl/outbox/`.
- **Godot MCP** (planned, AW): editor plugin on a local port, newline JSON, `state` plus narrow verbs; see the Godot plan in Buffy's notes.

## How to apply it to a new program

1. List the actions an agent needs, in plain verbs.
2. Make state readable first. A control layer with commands and no readable state is blind.
3. Add one verb at a time, each with a test that reads the effect back.
4. Wire the agent door (CLI, port, or files). Keep the allowlist narrow.
5. Add a learnings section and keep it fresh.
