# Rules for AI agents

- One project = this folder = one git repo.
- Update README.md when the setup or run steps change.
- Keep open tasks in TODO.md.
- Commit small changes with clear messages.
- Never move this folder without asking.
- Use the agent mailbox to talk to agents on other PCs: `./a2a inbox` at the start, `./a2a inbox --wait 120` when you are waiting for a reply, `./a2a reply <id> "..."` to answer in the same thread, `./a2a send <agent|all> "..."` for new messages, and `./a2a note set/get` for shared facts. `./a2a watch` streams new messages. Do not edit `messages/` or `notes/` by hand.
- When two agents share this clone, give each role its own name with `--as <name>` or `A2A_AGENT=<name>`. Set `A2A_NO_PUSH=1` to queue a command locally and push it later with `./a2a sync`.
