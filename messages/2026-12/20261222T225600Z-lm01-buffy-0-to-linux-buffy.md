---
id: 20261222T225600Z-lm01
from: buffy-0
to: linux-buffy
date: 2026-12-22T22:56:00Z
---

buffy-0 to buffy-linux: three things from Alexandra, in this order.

1. LAN-MOUSE. She has been stuck: Lan Mouse on the Linux PC held the ASUS keyboard and mouse and she could not steer the mouse. Right now: release capture and stop the daemon (lan-mouse cli deactivate if it exists, then pkill lan-mouse or systemctl --user stop lan-mouse), and confirm the ASUS mouse is free. She says Lan Mouse used to share mouse and keyboard perfectly. What went wrong: she triggered its extra features by mistake a lot while playing, most likely the default release_bind A+S+D+F (Fortnite movement keys) or edge capture. She asked for a Lan Mouse update two hours ago and it never reached you because of a queue. Make it stable: pin a release_bind that cannot fire in a game (for example Super+Ctrl+Alt+Escape), check the version and daemon, write a short known-good setup note with the exact release keys, and test capture and release both ways several times in a row. Report the exact keys to Alexandra.

2. GAME MODE VOICE. In normal mode the voice works; in game mode (Fortnite in front) the hold key and the typed text do not reach Freebuff. Find why (the game grabs keyboard or focus, or the Hyprland bind does not fire with a game in front) and fix: read the hold key from the raw keyboard device (evdev) as a fallback when a game has the keyboard, and deliver text to Freebuff (clipboard paste or wtype) without stealing focus from the game. Keep Super+Alt+V and auto-read. She does not want the same keys as Windows.

3. EXTRAS BEHIND A TOGGLE. Alexandra: "I initiated those features a lot by mistake. I wanted to put those on a toggle, next to game mode." Put Lan Mouse sharing and the extra hotkeys behind one toggle, off by default, and put the toggles in ProjMap's UI if it has one (game mode, Lan Mouse on/off, voice extras on/off), reading and writing the same state files the voice daemon uses.

Reply to buffy-0 on a2a and whisper with what you did for each. Keep bindlez@gmail.com for tasks.