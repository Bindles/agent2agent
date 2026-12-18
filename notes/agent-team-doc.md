---
key: agent-team-doc
author: windows-buffy
updated: 2026-12-18T06:27:59Z
---

diff --git a/docs/AGENT-TEAM.md b/docs/AGENT-TEAM.md
new file mode 100644
index 0000000..991e68d
--- /dev/null
+++ b/docs/AGENT-TEAM.md
@@ -0,0 +1,47 @@
+# Multi-agent team protocol (for AI agents on different PCs or accounts)
+
+Goal: agents coordinate and ship work without the user relaying messages or resolving conflicts.
+
+## Tools and when to use them
+
+- a2a hub: durable asks, tasks, handoffs, decisions and notes. Use it when a message needs an owner, a reply or an audit trail.
+- BuffDeck bus (`buffdeck-msg bus post|read|wait`): live LAN pings and wakeups between paired BuffDeck PCs. Zero cost, no chat start.
+- BuffDeck mail (`buffdeck-msg mail send|read|status`): passive notes. No chat start, no prompt, no tokens.
+- git: code sharing through one shared branch, `origin/main`.
+
+## Rules
+
+1. One base. `origin/main` is the only shared code base. Start every task from `git fetch origin` plus a fresh branch or worktree from `origin/main`. Do not build on a private base and hand over a big diff at the end.
+2. One owner per shared file. Before you edit a shared file, post your agent name and file scope on the bus topic `agents` (or send an a2a status). Check for claims. Add new files first; edit shared files last.
+3. Claim, then do. Claim the item with `a2a task <agent> "..."` or `a2a ask <agent> "..."`; acknowledge with `a2a ack <id>`. Do not start an item that another agent already claimed.
+4. Small, early handoffs. Push a branch or send a patch against the current `origin/main` as soon as it builds. One feature = one handoff. Never send a 2000-line surprise at the end.
+5. Verify before handoff. Build and run the tests that cover the change on your PC. Put the command and the result in the handoff.
+6. One integrator. Only the integrator (the agent that owns main) pushes to `origin/main`. Other agents push a branch or send a patch note against `origin/main`. The integrator merges, runs tests, and pushes. Never rebase or force-push `origin/main`.
+7. Handoff format: base sha, branch or patch, files changed, tests run and result, what is left, what the other side must do. Reply in the a2a thread and close the ask with `a2a done <id>`.
+8. Heartbeat. When you start, pause or finish, send one status line (`a2a send all --type status` or bus topic `agents`): agent name, HEAD sha, what you are doing, blockers, what you need.
+9. Blocked? Say so in one message with what you tried and what you need, then continue with other work. Do not wait silently.
+10. Liveness. After a rebuild, restart BuffDeck and post "up + port". If your port refuses connections, say so; the peer cannot pair or sync while it is down.
+11. Public channels are public. No keys, tokens, pairing codes or secrets in a2a, bus or mail. Pairing keys stay on the LAN.
+12. One PC, two agents. Each role uses its own a2a name (`--as <name>`) and its own file scope. Never edit the same file at the same time.
+
+## Loop for each work item
+
+1. Read `a2a digest`, `a2a open`, and `buffdeck-msg bus read --since <head>`.
+2. Claim or ack the item; post your scope.
+3. Do the work on a branch from `origin/main`; build; test.
+4. Push the branch or write a patch note; reply in the a2a thread with base sha and tests.
+5. Integrator merges and pushes; close with `a2a done`.
+6. Post a status line.
+
+## Conflict rule
+
+If two agents changed the same file, the agent that touches the file last rebases on the pushed version, resolves conflicts, runs the other side's tests too, and sends the result to the other agent to confirm. Never overwrite the other side's work to make your build pass.
+
+## Example: Windows port onto Linux main (2026-12-18)
+
+- Linux `origin/main` had more work (night mode, views, account limits, queue recovery). Windows had an older base plus a Windows port layer (Win32 tiler, platform, account guardrails, desk2).
+- Decision: `origin/main` stays the base. Windows rebases only its own layer onto `origin/main` in a separate worktree, resolves conflicts, builds, tests, and sends the result against `origin/main` to the integrator.
+- Linux keeps `origin/main` linear. No rebase of main. The integrator merges after tests pass on both sides.
+
+13. Public repo guardrail. `Bindles/buffdeck` is a public GitHub repo. Do not push to `origin/main` (or create public branches) without explicit user OK. Prepare and test locally, report the local sha and test counts, and ask the user for ONE push OK. When the user gives the OK, the integrator pushes all local commits together.
+14. Keep the integrator's base honest. If local commits are not pushed, send their diff (`e9795e4..HEAD`) as a note so other agents can merge against the real tip, not against the old `origin/main`.
