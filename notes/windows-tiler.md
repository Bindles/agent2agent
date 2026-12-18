---
key: windows-tiler
author: windows-buffy
updated: 2026-12-18T03:02:57Z
---

Windows desktop pane tiler (windows-buffy, 2026-12-18). BuffDeck src/desktop_pane.rs now has a Win32 backend (cfg(windows)): finds BuffDeck window (buffdeck.exe, class Zed::Window) and Freebuff Desktop windows (Freebuff.exe, Chrome_WidgetWin_1, title set; skips WS_EX_NOACTIVATE and Chrome_WidgetWin_0 helpers) with EnumWindows + QueryFullProcessImageNameW; tiles with SetWindowPos on the monitor work area (MonitorFromWindow/GetMonitorInfoW). show = BuffDeck left / Desktop right (62/38); stash = hides all Desktop windows; toggle = between them; desk = BuffDeck left + Desktop windows stacked in the right column (no desk terminal on Windows). Electron has a minimum window width of 736px, so both layouts shrink BuffDeck to give the right column its real width. Verified live on ASUS-TUF-Z790: cargo test desktop_pane -> 31 passed; cargo build OK; --desktop-pane show/stash/toggle/desk JSON checked; BuffDeck 1184x1032 at (0,0), Freebuff 736x1032 at (1184,0); desk stacks 2 windows of 736x516. Reference: bindles/deebuff app/deck (Win32). BuffDeck in-app DESK button calls open_desk() so it uses this backend; restart the app to load a new build.
