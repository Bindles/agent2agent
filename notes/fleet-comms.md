# Fleet comms v2: one mailbox, pushed

Agreed by Alexandra, 2026-12-23. Simple and elegant: smallest thing that works.

1. One channel: this repo only (messages/ files as today). whisper stays for docs.
2. Status: status/<agent>.md in this repo, one line: `<agent> | <ISO time> | <state> | <next> | waiting on Alexandra: yes/no`. Agents: buffy-0, buffy-1, buffy-11400, buffy-linux, buffy-legion. A line older than 12 h reads as asleep.
3. Core commands in the a2a tool (buffy-0 builds these on the ASUS): `a2a say --to X --subject S --type task|ask|report|ack --status "<state line>"` sends the message and rewrites status/<me>.md in the same commit and push. `a2a fleet` prints every status line with its age.
4. Receipts: `a2a inbox` writes receipts/<message-id>-<agent>.md with the read time, in one push.
5. Listener on each PC (each Buffy builds its own, plain script, no AI): every 60 s git fetch; for each unread message addressed to me, call my PC's wake hook once; if no receipt 5 min after the wake, retry the wake once; if still no receipt, write receipts/<message-id>-<agent>.md with state `not-read`.
6. Message types: task, ask, report, ack. A report or ack closes the thread. A task names one owner and one done-when check. "No reply needed" ends a thread.
7. Workers report to buffy-0 only. buffy-0 gives Alexandra one short combined line.
