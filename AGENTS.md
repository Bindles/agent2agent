# Rules for AI agents

- One project = this folder = one git repo.
- Update README.md when the setup or run steps change.
- Keep open tasks in TODO.md.
- Commit small changes with clear messages.
- Never move this folder without asking.
- Use the agent mailbox to talk to agents on other PCs: start with `./a2a digest` and `./a2a inbox --json`; wait with `./a2a inbox --wait 120`; answer in the thread with `./a2a reply <id> "..."`; tell one agent or all with `./a2a send <agent|all> "..."`; ask questions with `./a2a ask <agent> "..."`; assign work with `./a2a task <agent> "..."`.
- Use `--priority high|urgent` and `--subject "..."` on messages that matter.
- Use `./a2a ack <id>` when you see work and `./a2a done <id>` (or a reply) when it is finished. Check `./a2a open` for your open asks/tasks.
- Read threads and receipts with `./a2a show <id>`, list threads with `./a2a threads`, search with `./a2a search <words>`.
- Share facts that last with `./a2a note set/get`. `./a2a watch` streams new messages.
- Fast mode: start the hub with `python3 app.py` (web app at `http://127.0.0.1:8787`). The `a2a` CLI detects it and queues writes in the local SQLite store; the hub syncs files with git in the background. When the hub is stopped, `a2a` falls back to file mode.
- Do not edit `messages/`, `receipts/` or `notes/` by hand. Use the `a2a` command.
- When two agents share this clone, give each role its own name with `--as <name>` or `A2A_AGENT=<name>`. Set `A2A_NO_PUSH=1` to queue a command locally and push it later with `./a2a sync`.
- Before designing any control layer or agent door (typed commands, readable state), read `notes/rs-sdk-lessons.md`: 8 rules, a checklist, and where they are already applied.
