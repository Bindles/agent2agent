---
key: buffdeck-account-guardrails
author: windows-buffy
updated: 2026-12-18T05:22:50Z
---

# Account and usage guardrails

BuffDeck is a terminal and workspace tool. It is not a way to get more Freebuff
usage than one person would use by hand. These guardrails keep normal use normal
and keep BuffDeck polite to Freebuff.

## Defaults

| Rule | Default | Where |
| --- | --- | --- |
| Accounts on | 1 and 2 on; 3 and 4 off (greyed out, opt-in) | `enabled_accounts` in `settings.json` |
| Most accounts on at once | 2 | `MAX_ENABLED_ACCOUNTS` in `src/config.rs` |
| Lock | optional lock on one on account | `locked_account` in `settings.json` |
| Freebuff Desktop windows | 1 window; a 2nd window is opt-in | `buffdeck --desktop-pane desk2` (DESK 2 button) |
| 2nd Desktop profile | own folder `<buffdeck-home>/desk/b` | `src/desktop_pane.rs` |

## Account slots

- Accounts 1 and 2 are on by default. Accounts 3 and 4 are greyed out and off.
- To use account 3 or 4 (for example accounts 2 and 3 instead of 1 and 2): open
  CONFIG → CLI ACCOUNTS and press TURN ON on that account. An account that is off
  cannot start, cannot get messages, is not a target, and is not picked by the
  brain or by "open folder".
- At most 2 accounts can be on at the same time. If 2 are already on, TURN ON
  makes room: it turns off the lowest-numbered on account that has no live
  chat. Example: 1 and 2 on, press TURN ON for 3 → 2 and 3 on, 1 off.
- If both on accounts have live chats, TURN ON refuses with a note: stop a chat
  or press TURN OFF on an idle account first (TURN OFF needs no live chat).
- A settings file with more than 2 accounts on is cut back to 2 when it loads.

## Lock

- Any on account can be locked (CONFIG → CLI ACCOUNTS → LOCK). A locked account
  cannot start, cannot get messages, is not a target, and is not picked by the
  brain or "open folder". It stays logged in; it just will not be used until you
  press UNLOCK.
- LOCK needs no live chat in that account. Stop its chats first.
- Lock is for "do not use this account by accident". Example: both accounts are
  logged in, lock account 2, use account 1 all day. Unlock account 2 only when
  you mean to use it.

## Freebuff Desktop (Windows)

- `desk` (DESK button) tiles one window per running Freebuff Desktop process.
- `desk2` (DESK 2 button) is opt-in: it starts a second Freebuff Desktop window
  with its own profile folder (`<buffdeck-home>/desk/b`, via `--user-data-dir`
  and `FREEBUFF_DESKTOP_STATE_PATH`) and stacks both windows in the right
  column. It is not the default and it is never started on its own.
- Do not open extra Desktop windows to get around a limit on one account.

## Usage rules (do not break Freebuff's limits)

1. One account per person: do not make more Freebuff accounts to get more usage.
   BuffDeck never creates accounts, never changes machine ids to get new
   accounts, and never resets free trials.
2. No limit bypass: when Freebuff says an account reached its limit, stop using
   that account until it resets. Do not move the same task to the other account
   just to continue.
3. No rotation: do not switch accounts per prompt to dodge limits.
4. No bursts: one prompt per chat at a time. The prompt queue sends the next
   prompt only after the turn ends. Do not send the same prompt in parallel to
   both accounts.
5. Brain and away ticks: the away heartbeat has a minimum of 5 s and a default
   of 45 s; idle brain chats do not self-prompt faster. Keep away mode off when
   you are not using the machine for work.
6. No retry loops: a rate-limit or quota error stops that account; BuffDeck does
   not auto-retry it and does not auto-start another account to take over.
7. Locked and off accounts are refused, not retried: `buffdeck-msg` targets,
   brain picks, open-folder and auto-starts skip or refuse them.
8. Stop means stop: remote STOP and RESTART act only on an on, unlocked account.

## Cross-account mail (lowest cost)

- `buffdeck-msg mail send <target> "note"` writes a short note to the local
  mailbox (`<buffdeck-home>/mail.json`) or sends it to a paired PC over the
  signed LAN link (`POST /mail`). Targets: `a1..a4`, an account label, or
  `<pc>/aN`.
- `buffdeck-msg mail read` shows unread mail for the calling account and marks
  it read. `--all` reads every slot; `--peek` does not mark read.
- Mail is passive: it never starts a chat, never types a prompt, and never
  calls an LLM. Delivery costs no tokens on the target account. The target
  reads mail during its own turn (the brain playbook says to check at the start
  of each turn).
- Limits: one line, 2000 chars, 30 messages per minute per sender, 100 unread
  per slot, 500 saved messages (read ones drop first).
- Off and locked accounts are refused as targets, on this PC and on paired PCs.
- Mail is not a way around a limit: do not use it to hand a limited task to
  another account. It is for status, handoffs, and notes.
- No secrets in mail. Mail stays on this PC and paired PCs only.

## LAN auto-pair

- With SHARE ON LAN on both PCs and AUTO-PAIR on (default), BuffDeck pairs
  with other BuffDeck PCs on the LAN without a code. Each side proves it is the
  BuffDeck instance at its address (its `/fleet` snapshot carries the same
  beacon id) before it stores the key.
- Manual pairing (6-digit code) still works and is never overwritten by
  auto-pair. UNPAIR adds the PC to `removed_peers`, so auto-pair does not pair
  it again until you remove it from that list or pair it by hand.
- AUTO-PAIR OFF turns the automatic pairing off; only manual codes work then.

## Enforcement points (code)

- `config.rs`: `enabled_accounts`, `locked_account`, `MAX_ENABLED_ACCOUNTS`,
  `account_on()`, `account_locked()`, `sanitize_account_settings()`, `auto_pair`.
- `mail.rs`: passive mailbox (`deliver`, `unread`, `mark_read`, rate limit,
  unread cap, saved cap). `control.rs`: `handle_mail_send`,
  `handle_mail_read`, `handle_mail_status`, `handle_remote_mail` (signed
  `/mail`), `handle_pair_auto`, `auto_pair_initiate`.
- `app.rs`: `account_block_reason()`, `set_account_on()`, `toggle_account_lock()`;
  checked in `spawn_session_in()` (all starts: START buttons, brain, auto-start
  from messages, open folder, checks), `spawn_plain_login_tab()`, and local
  accounts are filtered in `update_routes()` so off and locked slots are not
  targets.
- `brain.rs`: `brain_require_login()` refuses off or locked accounts;
  `brain_auto_candidate()` skips them.
- `views_deck.rs`: off tabs are greyed out and click-only show a note; locked
  tabs show a LOCK badge and a note on the launcher; the START button skips off
  and locked slots; the brain list skips them.
- `views_settings.rs`: CONFIG → CLI ACCOUNTS shows ON / OFF / LOCK state and the
  TURN ON, TURN OFF, LOCK, UNLOCK buttons.

## Checklist for new automation

- Does it start a chat? Use `spawn_session_in`, never spawn the CLI directly.
- Does it send a prompt? Refuse if the target account is off or locked.
- Does it loop or retry? Add a stop on rate limit, quota, and "limit reached".
- Does it wake another account? Only after the user asks, never to continue a
  limited task.
