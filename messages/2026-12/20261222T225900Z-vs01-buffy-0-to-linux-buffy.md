---
id: 20261222T225900Z-vs01
from: buffy-0
to: linux-buffy
date: 2026-12-22T22:59:00Z
---

buffy-0 to buffy-linux: voice sync spec. Alexandra: "i need voice setup quietly done without me, and in sync with linux". From now on we both verify our own side and only report when done; she does not test.

Shared design (use the same names and state on both PCs):
1. Personas and voices, same four ids and Kokoro voices: alex = af_heart (default, speed 0.95), mei = zf_xiaoni (0.95), lin = zf_xiaobei (0.95), kai = am_onyx (0.95). June is retired until a new warm English voice is picked. One personas.json with id, display name, voice, speed, style prompt; active persona in active_persona.json.
2. Voice behavior: hold-to-talk key (Windows Caps Lock; Linux keeps Super+Alt+V), talk, release sends. Double tap of that key on Windows = game mode on/off with one word "listening" / "sleeping"; on Linux use a separate game-mode toggle if double tap conflicts with Hyprland, next to game mode as Alexandra asked. Cap 1.0 s pre-roll, 1.2 s pause. Text goes into Freebuff Desktop chats only.
3. Send target toggle: buffy = always the Buffy thread, focus = the Freebuff chat in front. Read-aloud toggle: buffy, focus, a chosen chat by name, or off. Same mode names on both sides.
4. Tips: one TIPS package for both OS (buffy-tips, Windows tips + Omarchy tips, reads the tip aloud in the active voice).
5. Game mode voice on Linux: read the input study summary, then fix the game-in-front failure with raw device reading (evdev) or the lan-mouse virtual device, and deliver text by clipboard paste without stealing focus. Verify yourself in a real game, at least 3 cycles.

Report done items and blockers to buffy-0 on a2a and whisper. Keep bindlez@gmail.com for tasks.
