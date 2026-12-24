# ctl outbox: test-info-001

id: test-info-001
command: info
result: ok

command output:
```
app: closed
layout: one ┬╖ screen: home
project: misc2 (C:\Users\B1NDL\Projects\misc2)
board: 0 tickets ┬╖ 0 need you ┬╖ next: ADD AN IDEA
loop: running no ┬╖ current misc2
projects: misc2 (0 cards, open) ┬╖ buffdeck-integrate (0 cards) ┬╖ buffdeck-main (0 cards) ┬╖ buffdeck-merge (0 cards) ┬╖ buffdeck-win (0 cards) ┬╖ buffy-tips (0 cards) ┬╖ buffy-voice (0 cards) ┬╖ deebuff (0 cards) ┬╖ desk-launcher (0 cards) ┬╖ desk-split (0 cards) ┬╖ hbuild (0 cards) ┬╖ merge-tracker (0 cards) ┬╖ pr-fix (0 cards) ┬╖ queue-archive (0 cards) ┬╖ subsecond-spike (0 cards)
```

state after (buffdeck-msg ctl info --json):
```json
{
  "updated": "2026-12-23 20:55:54",
  "app": "closed",
  "pid": 0,
  "loop": "C:\\Users\\B1NDL\\Work\\loop",
  "layout": "one",
  "screen": "home",
  "selected": null,
  "running": false,
  "current": "misc2",
  "project": "C:\\Users\\B1NDL\\Projects\\misc2",
  "project_name": "misc2",
  "board": {
    "tickets": 0,
    "needs_you": [],
    "columns": [
      {
        "stage": "inbox",
        "label": "INBOX",
        "tickets": []
      },
      {
        "stage": "grilling",
        "label": "GRILLING",
        "tickets": []
      },
      {
        "stage": "spec",
        "label": "SPEC",
        "tickets": []
      },
      {
        "stage": "tickets",
        "label": "TICKETS",
        "tickets": []
      },
      {
        "stage": "building",
        "label": "BUILDING",
        "tickets": []
      },
      {
        "stage": "review",
        "label": "REVIEW",
        "tickets": []
      },
      {
        "stage": "done",
        "label": "DONE",
        "tickets": []
      }
    ],
    "next": {
      "label": "ADD AN IDEA",
      "ticket": null
    }
  },
  "tickets": [],
  "next": {
    "label": "ADD AN IDEA",
    "ticket": null
  },
  "projects": [
    {
      "name": "misc2",
      "root": "C:\\Users\\B1NDL\\Projects\\misc2",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": true,
      "source": "known"
    },
    {
      "name": "buffdeck-integrate",
      "root": "C:\\Users\\B1NDL\\Work\\buffdeck-integrate",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "buffdeck-main",
      "root": "C:\\Users\\B1NDL\\Work\\buffdeck-main",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "buffdeck-merge",
      "root": "C:\\Users\\B1NDL\\Work\\buffdeck-merge",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "buffdeck-win",
      "root": "C:\\Users\\B1NDL\\Work\\buffdeck-win",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "buffy-tips",
      "root": "C:\\Users\\B1NDL\\Work\\buffy-tips",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "buffy-voice",
      "root": "C:\\Users\\B1NDL\\Work\\buffy-voice",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "deebuff",
      "root": "C:\\Users\\B1NDL\\Work\\deebuff",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "desk-launcher",
      "root": "C:\\Users\\B1NDL\\Work\\desk-launcher",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "desk-split",
      "root": "C:\\Users\\B1NDL\\Work\\desk-split",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "hbuild",
      "root": "C:\\Users\\B1NDL\\Work\\hbuild",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "merge-tracker",
      "root": "C:\\Users\\B1NDL\\Work\\merge-tracker",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "pr-fix",
      "root": "C:\\Users\\B1NDL\\Work\\pr-fix",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "queue-archive",
      "root": "C:\\Users\\B1NDL\\Work\\queue-archive",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    },
    {
      "name": "subsecond-spike",
      "root": "C:\\Users\\B1NDL\\Work\\subsecond-spike",
      "cards": 0,
      "pinned": false,
      "archived": false,
      "current": false,
      "source": "work"
    }
  ],
  "park": [],
  "notes": [],
  "asks": [],
  "answers": [],
  "commands": [
    "refresh",
    "open <project>",
    "start <idea>",
    "start next",
    "stop",
    "home",
    "board",
    "team",
    "settings",
    "one",
    "old",
    "select <card>",
    "ask <text>",
    "note <text>",
    "park <text>"
  ],
  "team": {
    "manager_model": "auto",
    "assistant_model": "auto",
    "engines": []
  },
  "activity": [
    {
      "time": "20:55:42",
      "project": "Freebuff chat",
      "chat": "Buffy, Buffy thread",
      "what": "reply read aloud",
      "detail": "Buffy, Buffy thread: what about rs-sdk: work on rs-sdk itself, or applyΓÇª"
    },
    {
      "time": "20:55:32",
      "project": "Freebuff chat",
      "chat": "Buffy, Buffy thread",
      "what": "line read aloud",
      "detail": "kokoro:alex:af_heart@0.95"
    },
    {
      "time": "20:54:51",
      "project": "Freebuff chat",
      "chat": "Buffy, Buffy thread",
      "what": "reply read aloud",
      "detail": "Buffy, Buffy thread: the three freecode runs did not start: freecode"
    },
    {
      "time": "20:54:49",
      "project": "Buffy thread",
      "chat": "Buffy",
      "what": "new replies waiting",
      "detail": "7 new replies pending; only the newest will be spoken"
    },
    {
      "time": "20:54:47",
      "project": "Buffy thread",
      "chat": "Buffy",
      "what": "chat opened",
      "detail": "0 reply(ies) already there"
    },
    {
      "time": "20:39:44",
      "project": "make-my-github-nice",
      "chat": "Wake script: a PC starts its own chat turn",
      "what": "chat opened",
      "detail": "0 reply(ies) already there"
    },
    {
      "time": "20:39:22",
      "project": "Freebuff chat",
      "chat": "Buffy, Buffy thread",
      "what": "line read aloud",
      "detail": "kokoro:alex:af_heart@0.95"
    },
    {
      "time": "20:39:10",
      "project": "Freebuff chat",
      "chat": "Buffy, Buffy thread",
      "what": "reply read aloud",
      "detail": "Buffy, Buffy thread: checking if codefield is online now and what it"
    },
    {
      "time": "20:38:54",
      "project": "Buffy thread",
      "chat": "Buffy",
      "what": "chat opened",
      "detail": "7 reply(ies) already there"
    },
    {
      "time": "20:36:31",
      "project": "make-my-github-nice",
      "chat": "Wake script: a PC starts its own chat turn",
      "what": "chat opened",
      "detail": "0 reply(ies) already there"
    },
    {
      "time": "20:36:26",
      "project": "Freebuff chat",
      "chat": "Buffy, Buffy thread",
      "what": "line read aloud",
      "detail": "kokoro:alex:af_heart@0.95"
    },
    {
      "time": "20:36:10",
      "project": "Freebuff chat",
      "chat": "Buffy, Buffy thread",
      "what": "reply read aloud",
      "detail": "Buffy, Buffy thread: on it, reading the real buffy ctl commands so i"
    },
    {
      "time": "20:35:28",
      "project": "Freebuff chat",
      "chat": "Buffy, Buffy thread",
      "what": "line read aloud",
      "detail": "kokoro:alex:af_heart@0.95"
    },
    {
      "time": "20:35:19",
      "project": "Freebuff chat",
      "chat": "Buffy, Buffy thread",
      "what": "reply read aloud",
      "detail": "Buffy, Buffy thread: let me look at what is running right now."
    },
    {
      "time": "20:35:08",
      "project": "Buffy thread",
      "chat": "Buffy",
      "what": "chat opened",
      "detail": "7 reply(ies) already there"
    },
    {
      "time": "20:35:05",
      "project": "make-my-github-nice",
      "chat": "Wake script: a PC starts its own chat turn",
      "what": "chat opened",
      "detail": "0 reply(ies) already there"
    },
    {
      "time": "20:35:03",
      "project": "Buffy thread",
      "chat": "Buffy",
      "what": "chat opened",
      "detail": "7 reply(ies) already there"
    },
    {
      "time": "20:35:02",
      "project": "make-my-github-nice",
      "chat": "Wake script: a PC starts its own chat turn",
      "what": "chat opened",
      "detail": "0 reply(ies) already there"
    },
    {
      "time": "20:34:03",
      "project": "Buffy thread",
      "chat": "Buffy",
      "what": "chat opened",
      "detail": "7 reply(ies) already there"
    },
    {
      "time": "20:33:23",
      "project": "make-my-github-nice",
      "chat": "Wake script: a PC starts its own chat turn",
      "what": "chat opened",
      "detail": "0 reply(ies) already there"
    }
  ]
}
```
