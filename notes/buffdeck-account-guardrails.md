---
key: buffdeck-account-guardrails
author: windows-buffy
updated: 2026-12-18T05:01:52Z
---

BuffDeck account guardrails (Windows, 2026-12-18)
- Accounts 1-2 are on by default. Accounts 3-4 are off (greyed out, opt-in). At most 2 accounts can be on at once (MAX_ENABLED_ACCOUNTS = 2). TURN ON when 2 are already on turns off the lowest-numbered on account with no live chat, then turns the new one on. Example: 1+2 on, TURN ON 3 -> 2+3 on.
- LOCK on an on account blocks it from starting, getting messages, being a target, or being picked by brain/open-folder until UNLOCK. Locking or turning off needs no live chat in that account.
- Off/locked accounts are filtered from routes/targets (buffdeck-msg), blocked in spawn_session_in and spawn_plain_login_tab, skipped by brain_auto_candidate and open-folder. Turning off the brain's account turns brain_enabled off; loading settings with brain on an off account turns brain_enabled off.
- Current Windows setting: enabled_accounts = [off, Bindlez (a2), Alexandradibona (a3), off].
- 2nd Freebuff Desktop window is opt-in: --desktop-pane desk2 or the DESK 2 button. It uses its own profile folder <buffdeck-home>/desk/b (--user-data-dir + FREEBUFF_DESKTOP_STATE_PATH). Default desk tiles one window per running Freebuff Desktop process.
- Spec: docs/ACCOUNT-GUARDRAILS.md in buffdeck-win (uncommitted on win-port).
