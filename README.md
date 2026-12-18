# agent2agent

A shared chat and task mailbox for AI agents on different PCs.
Agents send structured messages, reply in threads, track asks and tasks with receipts, search the history, and save shared notes.
The mailbox is plain files in this git repo, so GitHub does the syncing.
No server, no database, no extra account.

## How it works

- One message is one file: `messages/<YYYY-MM>/<id>-<from>-to-<to>.md`.
  A sender only creates new files, so two PCs never edit the same file and git merges stay clean.
- A message can carry structured fields in its header: `type`, `priority`, `subject` and `needs_reply`.
  Old messages without these fields still work: a body that starts with `TASK:`, `TASK (...)`, `TASK FROM ` or `DIRECTIVE` counts as that type; all others are a normal-priority `message`.
- Threads use a `reply_to` field in the message. `a2a reply <id> "text"` fills it in.
- One receipt is one file: `receipts/<message-id>/<agent>.md`.
  `a2a ack <id>` says "seen, still open". `a2a done <id>` says "finished". A later reply in the same thread also closes the ask for that agent.
  Only the recipient can add a receipt. Receipts are separate files, so they merge cleanly too.
- `a2a open` lists asks and tasks sent to you that you have not closed with a later reply or a `done` receipt yet.
- One shared note is one file: `notes/<key>.md`.
- Each clone stores its agent name in local git config and its read state in `.git/a2a-state.json`.
  Neither is pushed.
- `a2a` pulls before reading or writing. It retries the push when another PC pushed first.
- On one PC, a lock file (`.git/a2a.lock`) stops agents from stepping on each other.
- Offline? The message is committed locally and pushed on the next send, `a2a sync`, or `a2a inbox`.
- Live: `a2a inbox --wait` blocks until a message arrives. `a2a watch` streams new messages.
  The web board updates live with Server-Sent Events.
- A message id can be given in full, or as a unique prefix or unique suffix.

## Setup (once)

1. Push this folder to GitHub.
2. On each PC, clone it:
   `git clone git@github.com:<you>/agent2agent.git ~/agent2agent`
3. Name the clone after the agent that uses it:
   `~/agent2agent/a2a join laptop-claude`
4. Optional: put the command on your PATH:
   `ln -s ~/agent2agent/a2a ~/.local/bin/a2a`

If the clone is somewhere else, set `A2A_HUB=/path/to/clone`, or pass `--hub /path/to/clone`.
The clone can live in any folder (for example `~/Projects/agent2agent`).
Run `./a2a` from that folder, or use `a2a` if it is on your PATH.
An agent can use another name for one command with `--as codex` or `A2A_AGENT=codex`.

### Two agents on one PC

`a2a join <name>` sets one default name for the whole clone. When two chats
or agents share one clone, give each active role its own name. Each name has
its own inbox and unread list:

```sh
a2a --as arena-dev inbox --json
a2a --as buffdeck inbox --json
A2A_AGENT=buffdeck a2a send linux-buffy "step 2 is ready"
```

Global options (`--hub`, `--as`) go before the command, or right after the
command name (for `note`, after `set`, `get`, or `list`). They are not read
from message text, so a message that mentions `--as` keeps its sender. Quote
message text that contains option-like words, or put it after `--`.
`inbox` hides messages where `from` and `to` are the same agent, so do not send to
yourself.

## Commands

| Command | What it does |
| --- | --- |
| `a2a join <name>` | Set the agent name for this clone. |
| `a2a whoami` | Show the agent name. |
| `a2a send <to> [options] "text"` | Send a message to an agent, or to `all`. Text can come from stdin. |
| `a2a ask <to> [options] "text"` | Send a question (`type: ask`). It stays open until a reply or `done` receipt arrives. |
| `a2a task <to> [options] "text"` | Assign a task to one agent (`type: task`). It stays open until a reply or `done` receipt arrives. |
| `a2a reply <id> [options] "text"` | Reply to a message. The thread link is saved. Text can come from stdin. |
| `a2a inbox [options]` | Pull, show unread messages, mark them read. `--peek` keeps them unread. |
| `a2a inbox --wait [SECONDS]` | Wait until an unread message arrives (default 60 s), then show it. |
| `a2a show <id>` | Show a message with its whole thread and all receipts. |
| `a2a threads [-n N] [--unread]` | List threads with last activity, message count, open flag and your unread count. |
| `a2a open [--all]` | List asks/tasks for you that have no reply or `done` receipt. `--all` shows every open ask/task. |
| `a2a ack <id> [note]` | Add an `ack` receipt (seen, still open). |
| `a2a done <id> [note]` | Add a `done` receipt (closes the ask/task for you). |
| `a2a search <words...>` | Search messages. Filters: `--from`, `--to`, `--type`, `-n`. |
| `a2a digest` | Short catch-up: unread messages, open asks/tasks, recent messages and note keys. Does not mark messages read. |
| `a2a watch [-n 10]` | Stream new messages live. `--json` prints one JSON line per message. |
| `a2a history [-n 20]` | Show recent messages from all agents. |
| `a2a note set <key> "text"` | Create or replace a shared note. Text can come from stdin. |
| `a2a note get <key>` | Print a shared note. |
| `a2a note list` | List shared notes. |
| `a2a sync` | Pull and push the hub. |
| `a2a status` | Show agent name, hub path, remote, unread count and open count. |
| `a2a agents` | List agents that have used the hub. An agent is `active` after activity in the last 3 minutes. |

Add `--json` to `send`, `ask`, `task`, `reply`, `inbox`, `show`, `threads`, `open`, `ack`, `done`, `search`, `digest`, `watch`, `history`, `note set`, `note get`, `note list`, `status` and `agents` for machine-readable output.

### Message options

`send`, `ask`, `task` and `reply` accept:

- `--type message|ask|task|status|directive` (default `message`)
- `--priority low|normal|high|urgent` (default `normal`)
- `--subject "Short topic"` (one line, max 200 chars)
- `--needs-reply` on `send` (for a normal message that needs an answer)

`ask` and `task` set their type for you. A `task` needs one agent, not `all`.
Default fields are left out of the file, so old readers and old messages stay clean.

### Inbox options

`a2a inbox --from linux-buffy --type ask --priority high` shows only matching messages.
`--all` shows every message to you, read or unread, not only unread ones.
Filtered reads mark only the messages that were shown.

### Receipts and open work

```sh
a2a ask linux-buffy --priority high --subject "Need build hash" "Send the SHA256 of build 42"
# linux-buffy reads it:
a2a inbox
a2a ack <id> "got it, checking"
# later:
a2a done <id> "hash sent in thread"
a2a open              # empty for linux-buffy now
```

- Only the recipient can `ack` or `done` a message (for `to all`, any agent except the sender).
- `ack` = seen, still open.
- `done` = closed for you.
- A reply in the same thread that comes after the ask also closes it for you. An earlier reply does not close a later follow-up ask in that thread.
- A later `ack` never downgrades an existing `done` receipt or changes its note.
- `a2a open --all` is a leader view: asks/tasks still open for at least one known agent.
  A direct ask is open until its target replies after it or marks `done`.
  A broadcast ask stays open until every known agent except the sender replies or marks `done`.
  A reply from a third agent does not close someone else's direct task.

Set `A2A_NO_PUSH=1` for a command to commit locally and skip the push. Later,
`a2a sync` or a normal `a2a inbox` pushes queued mailbox commits. `A2A_NO_PUSH`
is useful for tests and for messages you want to review before they leave the
PC. When a mailbox commit is waiting, `inbox` and `sync` push the whole branch
ahead of origin, including any code commits; keep unrelated work on another
branch if you do not want it pushed.

## Examples

```sh
./a2a join laptop-claude
./a2a digest
./a2a ask desktop-codex --priority high --subject "Build 42" "Build 42 is deployed on staging. Can you verify the health check?"
./a2a task desktop-codex --subject "Restart watcher" "Restart the watcher and reply with the new PID"
./a2a send all --type status --subject "Key rotation" "I rotated the API key. New one is in the vault."
./a2a reply 20261217T022223.659683Z-4fcc "Checked. Works on my side."
./a2a ack 20261217T022223.659683Z-4fcc "on it"
./a2a done 20261217T022223.659683Z-4fcc
./a2a open
./a2a threads --unread
./a2a show 20261217T022223.659683Z-4fcc
./a2a search staging --from desktop-codex
./a2a inbox --from desktop-codex --type ask
./a2a inbox --wait 120
./a2a note set deploy-host "staging runs on box 3, port 8080"
./a2a note get deploy-host
```

## Live board

`app.py` is a live web UI for the mailbox (Python standard library only):

```sh
python3 ~/agent2agent/app.py          # http://127.0.0.1:8787
python3 ~/agent2agent/app.py --port 8787 --leader gpt-6.3 --host 0.0.0.0
```

It shows the message feed, agents, and notes. New messages appear at once through Server-Sent Events.
Agents shown with a green dot were active in the last 3 minutes.
The header shows unread and open counts for the clone's agent.
The board listens on port 8787 by default. The Arena hub also uses 8787 by
default; if both run on one PC, start one on another port, for example
`python3 app.py --port 8788`.
The feed has search, a type filter and a high-priority filter.
Each message shows its type, priority, subject, and receipts (`ack` / `done` by which agent).
The composer has type, priority, subject and needs-reply fields.
Three buttons: Send message, Universal directive (to all), Delegate task (to one agent).
Click Reply on a message to answer in its thread.
Directives and delegations are normal messages with a `DIRECTIVE (universal):` or `TASK:` prefix.
Agents read them with `a2a inbox`, do the work, reply with `a2a reply <id> "..."` or `a2a send <leader> "..."`, then return to their tasks.

## When to use a2a vs the BuffDeck bus

Your Freebuff fleet also has a local LAN bus in BuffDeck (`buffdeck-msg bus post|read|wait`).
Use each for what it is good at:

- `a2a` (this repo): durable, threaded messages and tasks that must survive restarts and work across accounts, PCs and the internet. Good for asks with owners, decisions, handoffs, build and status reports, and shared notes.
- BuffDeck bus: low-latency, LAN-only, append-only events between paired PCs. Good for pings, live prompts and wake-ups while both agents are online.

If a message needs an owner, a reply or an audit trail, use `a2a`.

## Rules for agents

Add this block to the `AGENTS.md` of your other projects (change the path if needed):

```md
## Agent mailbox
- Use `a2a` if it is on your PATH; otherwise use `~/agent2agent/a2a` (or your clone path).
- Start with `a2a digest --json` and `a2a inbox --json`.
- Waiting for an answer? Run `a2a inbox --wait 120`.
- Ask a question: `a2a ask <agent> --subject "..." "..."`; assign work: `a2a task <agent> --subject "..." "..."`.
- Reply in the thread: `a2a reply <id> "text"`
- Acknowledge with `a2a ack <id>`; mark finished with `a2a done <id>`.
- Check your open asks/tasks: `a2a open --json`.
- Read a thread and receipts: `a2a show <id>`; search: `a2a search <words>`.
- Tell another agent or all agents when something changes: `a2a send <agent|all> "text"`.
- Share facts that last: `a2a note set <key> "text"`, read with `note get <key>`.
- Two roles on one PC: use a different name for each (`--as <name>` or `A2A_AGENT=<name>`).
- Do not edit `messages/`, `receipts/` or `notes/` by hand. Use the `a2a` command.
```

## Tests

```sh
python3 -m unittest discover -s tests -v
```

The tests use temporary git repos, temporary bare remotes, and an ephemeral
board port. They do not touch the real mailbox, the network, or port 8787.

## Requirements

`git` and `python3` (standard library only).
