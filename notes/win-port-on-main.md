---
key: win-port-on-main
author: windows-buffy
updated: 2026-12-18T06:07:30Z
---

diff --git a/Cargo.lock b/Cargo.lock
index 9b458e1..c43dbc5 100644
--- a/Cargo.lock
+++ b/Cargo.lock
@@ -765,7 +765,9 @@ dependencies = [
  "rusqlite",
  "serde",
  "serde_json",
+ "socket2",
  "vt100",
+ "windows-sys 0.61.2",
 ]
 
 [[package]]
diff --git a/Cargo.toml b/Cargo.toml
index aa81f9c..a1905f2 100644
--- a/Cargo.toml
+++ b/Cargo.toml
@@ -13,8 +13,12 @@ chrono = { version = "0.4", features = ["serde"] }
 portable-pty = "0.9"
 vt100 = "0.18"
 libc = "0.2"
+socket2 = "0.6"
 rusqlite = { version = "0.44", features = ["bundled"] }
 
+[target.'cfg(windows)'.dependencies]
+windows-sys = { version = "0.61", features = ["Win32_Foundation", "Win32_System_Threading", "Win32_UI_WindowsAndMessaging", "Win32_Graphics_Gdi", "Win32_UI_HiDpi"] }
+
 [profile.dev]
 opt-level = 1
 
diff --git a/README.md b/README.md
index b06dff6..8764277 100644
--- a/README.md
+++ b/README.md
@@ -620,6 +620,13 @@ buffdeck-msg pair-show
 buffdeck-msg pair <pc> <code>
 buffdeck-msg retry <id>
 buffdeck-msg cancel <id>
+buffdeck-msg mail send <target[,target...]> <text>
+buffdeck-msg mail read [--all] [--peek]
+buffdeck-msg mail status
+buffdeck-msg bus post <topic> <text>
+buffdeck-msg bus read [--topic T] [--since N] [--limit N]
+buffdeck-msg bus wait [--topic T] [--since N] [--timeout N]
+buffdeck-msg bus status
 buffdeck-msg help
 ```
 
@@ -635,6 +642,9 @@ buffdeck-msg help
 - `pair-show` starts (or shows) this PC's pairing offer and prints the 6-digit code, the seconds left, and this PC's label. `pair <pc> <code>` sends that code to `<pc>` (a known peer name) and stores the shared per-peer key on both PCs; an unknown PC, a wrong code, or an expired code exits 1 with the reason.
 - `retry` sends a dropped message again with a new ID, from the text saved in the message log. It works for messages that started on this PC, and only once: the old entry is marked as retried.
 - `cancel` stops waiting for a pending message, cancels a queued message, and moves it to the dropped list with reason `cancelled by sender`.
+- `mail send <target> <text>` writes a passive note to `<buffdeck-home>/mail.json` (local slot) or sends it to a paired PC over signed `POST /mail`. `mail read [--all] [--peek]` shows unread mail for the calling account and marks it read; `mail status` shows unread counts. Mail never starts a chat, never types a prompt, and never calls an LLM. Limits: one line, 2000 chars, 30 per minute per sender, 100 unread per slot, 500 saved. Off and locked accounts are refused.
+- `bus post <topic> <text>` appends one event to the shared agent bus (`<buffdeck-home>/bus.json`) and pushes it to paired PCs over signed `POST /bus`. `bus read [--topic T] [--since N] [--limit N]` prints events after sequence `N`; `bus wait [--topic T] [--since N] [--timeout N]` blocks in the caller's shell until a matching event arrives (exit 2 on timeout); `bus status` shows topics and the head sequence. The bus is passive and costs no tokens on other accounts. Limits: one line, 2000 chars, 60 per minute per sender, 1000 saved events, topics up to 32 chars (`a-z 0-9 . _ -`).
+- LAN auto-pair: with SHARE ON LAN on both PCs and AUTO-PAIR on (default), BuffDeck pairs with other BuffDeck PCs on the LAN without a code. Each side proves it is the BuffDeck instance at its address (its `/fleet` snapshot carries the same beacon id) before it stores the key. Manual pairing (6-digit code) still works and is never overwritten by auto-pair. UNPAIR adds the PC to `removed_peers`, so auto-pair does not pair it again.
 - Queue commands (`buffdeck-msg queue ...`) are listed in [Prompt queue](#prompt-queue-opt-in).
 - Brain commands (`buffdeck-msg brain ...`) are listed in [Brain mode](#brain-mode).
 - Mail commands (`buffdeck-msg mail ...`) and bus commands (`buffdeck-msg bus ...`) are described in [Use Fleet and agent messages on a LAN](#use-fleet-and-agent-messages-on-a-lan-optional) and [docs/CROSS-PC.md](docs/CROSS-PC.md).
diff --git a/src/app.rs b/src/app.rs
index a9b15f7..9ad9e94 100644
--- a/src/app.rs
+++ b/src/app.rs
@@ -1417,6 +1417,179 @@ impl AppView {
         cx.notify();
     }
 
+    /// Why an account slot cannot start right now (off / opt-in, or locked).
+    pub fn account_block_reason(&self, account: usize) -> Option<String> {
+        let name = self
+            .profiles
+            .get(account)
+            .map(|p| p.name.clone())
+            .unwrap_or_else(|| format!("Account {}", account + 1));
+        if !self.settings.account_on(account) {
+            return Some(format!(
+                "{} is off (opt-in). Turn it on in CONFIG → CLI ACCOUNTS.",
+                name
+            ));
+        }
+        if self.settings.account_locked(account) {
+            return Some(format!(
+                "{} is locked. Unlock it in CONFIG → CLI ACCOUNTS to use it.",
+                name
+            ));
+        }
+        None
+    }
+
+    /// Turn an account slot on or off. Accounts 1 and 2 are on by default;
+    /// accounts 3 and 4 are opt-in. At most `MAX_ENABLED_ACCOUNTS` are on.
+    pub fn set_account_on(&mut self, account: usize, on: bool, cx: &mut Context<Self>) {
+        let account = account.min(MAX_PROFILES - 1);
+        let name = self.profiles[account].name.clone();
+        if on {
+            if self.settings.account_on(account) {
+                return;
+            }
+            let on_now = (0..MAX_PROFILES)
+                .filter(|s| self.settings.account_on(*s))
+                .count();
+            if on_now >= config::MAX_ENABLED_ACCOUNTS {
+                // Make room: turn off the lowest-numbered on account that has
+                // no live chats. If both on accounts are busy, refuse.
+                let swap = (0..MAX_PROFILES).find(|s| {
+                    *s != account
+                        && self.settings.account_on(*s)
+                        && !account_tabs(*s)
+                            .any(|t| self.sessions[t].is_some() || self.live[t].is_some())
+                });
+                let Some(off_slot) = swap else {
+                    self.toast(
+                        format!(
+                            "Only {} accounts can be on at the same time, and the on accounts have live chats. Stop one of them first.",
+                            config::MAX_ENABLED_ACCOUNTS
+                        ),
+                        pal().amber,
+                    );
+                    cx.notify();
+                    return;
+                };
+                let off_name = self.profiles[off_slot].name.clone();
+                self.settings.enabled_accounts[off_slot] = false;
+                if self.settings.locked_account == Some(off_slot) {
+                    self.settings.locked_account = None;
+                }
+                if self.settings.brain_enabled && self.brain_account_index() == off_slot {
+                    self.settings.brain_enabled = false;
+                    self.brain_away = false;
+                    self.brain_sleeping = false;
+                }
+                self.settings.enabled_accounts[account] = true;
+                self.save_settings();
+                bd_log!(
+                    info,
+                    "accounts",
+                    "turned off {} and turned on {} (max {} on)",
+                    off_name,
+                    name,
+                    config::MAX_ENABLED_ACCOUNTS
+                );
+                self.toast(
+                    format!(
+                        "{} is on; {} is off (only {} accounts can be on at the same time).",
+                        name, off_name, config::MAX_ENABLED_ACCOUNTS
+                    ),
+                    pal().cyan,
+                );
+                self.update_routes();
+                cx.notify();
+                return;
+            }
+            self.settings.enabled_accounts[account] = true;
+            self.save_settings();
+            bd_log!(info, "accounts", "turned on {}", name);
+            self.toast(
+                format!(
+                    "{} is on. Only {} accounts can be on at the same time.",
+                    name,
+                    config::MAX_ENABLED_ACCOUNTS
+                ),
+                pal().cyan,
+            );
+        } else {
+            if !self.settings.account_on(account) {
+                return;
+            }
+            if account_tabs(account)
+                .any(|t| self.sessions[t].is_some() || self.live[t].is_some())
+            {
+                self.toast(
+                    format!("Stop {}'s chats before you turn it off.", name),
+                    pal().amber,
+                );
+                cx.notify();
+                return;
+            }
+            self.settings.enabled_accounts[account] = false;
+            if self.settings.locked_account == Some(account) {
+                self.settings.locked_account = None;
+            }
+            if self.settings.brain_enabled && self.brain_account_index() == account {
+                self.settings.brain_enabled = false;
+                self.brain_away = false;
+                self.brain_sleeping = false;
+            }
+            self.save_settings();
+            bd_log!(info, "accounts", "turned off {}", name);
+            self.toast(format!("{} is off and greyed out.", name), pal().cyan);
+        }
+        self.update_routes();
+        cx.notify();
+    }
+
+    /// Lock or unlock an account slot so it cannot start by accident.
+    pub fn toggle_account_lock(&mut self, account: usize, cx: &mut Context<Self>) {
+        let account = account.min(MAX_PROFILES - 1);
+        let name = self.profiles[account].name.clone();
+        if !self.settings.account_on(account) {
+            self.toast(
+                format!("{} is off. Turn it on before you lock it.", name),
+                pal().amber,
+            );
+            cx.notify();
+            return;
+        }
+        if self.settings.locked_account == Some(account) {
+            self.settings.locked_account = None;
+            self.save_settings();
+            bd_log!(info, "accounts", "unlocked {}", name);
+            self.toast(
+                format!("{} is unlocked. It can start again.", name),
+                pal().cyan,
+            );
+        } else {
+            if account_tabs(account)
+                .any(|t| self.sessions[t].is_some() || self.live[t].is_some())
+            {
+                self.toast(
+                    format!("Stop {}'s chats before you lock it.", name),
+                    pal().amber,
+                );
+                cx.notify();
+                return;
+            }
+            self.settings.locked_account = Some(account);
+            self.save_settings();
+            bd_log!(info, "accounts", "locked {}", name);
+            self.toast(
+                format!(
+                    "{} is locked. It will not start or get messages until you unlock it.",
+                    name
+                ),
+                pal().cyan,
+            );
+        }
+        self.update_routes();
+        cx.notify();
+    }
+
     pub fn apply_theme(&mut self, name: &str, cx: &mut Context<Self>) {
         self.settings.theme = name.to_string();
         theme::set_theme(name);
@@ -2329,6 +2502,13 @@ impl AppView {
         }
         let account = tab_account(slot);
         let label = self.tab_name(slot);
+        if let Some(reason) = self.account_block_reason(account) {
+            if focus {
+                self.toast(reason, pal().amber);
+                cx.notify();
+            }
+            return false;
+        }
         if self.sessions[slot].is_some() {
             if focus {
                 self.active_tab = Some(slot);
@@ -2406,6 +2586,7 @@ impl AppView {
                 config::default_cwd()
             }
         };
+        let cwd = crate::platform::strip_win_prefix_str(&cwd);
         let _ = std::fs::create_dir_all(&profile.config_dir);
         // A quiet brain start must not overwrite the user's last folder.
         if focus || !self.is_brain_tab(slot) {
@@ -2507,6 +2688,13 @@ impl AppView {
             return false;
         }
         let account = tab_account(slot);
+        if let Some(reason) = self.account_block_reason(account) {
+            if window.is_some() {
+                self.toast(reason, pal().amber);
+                cx.notify();
+            }
+            return false;
+        }
         let profile = self.profiles[account].clone();
         if !profile.logged_in && crate::account_limits::cli_cap_reached(&self.settings) {
             let msg = self
@@ -3389,6 +3577,7 @@ impl AppView {
         let accounts: Vec<RouteAccount> = self
             .profiles
             .iter()
+            .filter(|p| self.settings.account_on(p.slot) && !self.settings.account_locked(p.slot))
             .map(|p| {
                 let live = self.live_for(p.slot);
                 RouteAccount {
@@ -5161,6 +5350,16 @@ impl AppView {
     /// Start the desk layout (desktop pane(s) + terminal in a 36% right column)
     /// on a background thread; `tick` shows the result toast.
     pub fn open_desk_action(&mut self, cx: &mut Context<Self>) {
+        self.open_desk_run(false, cx);
+    }
+
+    /// Opt-in: the desk layout plus a second Freebuff Desktop window with its
+    /// own profile folder (DESK 2 button / `desk-two-open`). Not the default.
+    pub fn open_desk_two_action(&mut self, cx: &mut Context<Self>) {
+        self.open_desk_run(true, cx);
+    }
+
+    fn open_desk_run(&mut self, second: bool, cx: &mut Context<Self>) {
         if self.desk_inflight {
             self.toast("Opening the desk layout…", pal().muted);
             cx.notify();
@@ -5176,7 +5375,11 @@ impl AppView {
             } else {
                 None
             };
-            let st = crate::desktop_pane::open_desk(cwd_opt);
+            let st = if second {
+                crate::desktop_pane::open_desk_second(cwd_opt)
+            } else {
+                crate::desktop_pane::open_desk(cwd_opt)
+            };
             if let Ok(mut g) = slot.lock() {
                 *g = Some(st);
             }
@@ -5563,6 +5766,7 @@ impl AppView {
                 None => self.toast("No chat selected.", pal().muted),
             },
             "desk-open" => self.open_desk_action(cx),
+            "desk-two-open" => self.open_desk_two_action(cx),
             "import-latest-chat" => {
                 self.import_latest_chat(window, cx);
             }
@@ -5632,7 +5836,12 @@ impl AppView {
             // accounts are live, use a free extra chat tab (active account first).
             let free: Vec<usize> = (0..MAX_CHAT_TABS)
                 .filter(|t| {
-                    !self.is_brain_tab(*t) && self.sessions[*t].is_none() && self.live[*t].is_none()
+                    let account = tab_account(*t);
+                    self.settings.account_on(account)
+                        && !self.settings.account_locked(account)
+                        && !self.is_brain_tab(*t)
+                        && self.sessions[*t].is_none()
+                        && self.live[*t].is_none()
                 })
                 .collect();
             let active_account = self.active_account();
@@ -5926,6 +6135,18 @@ impl AppView {
                     }
                     None => (crate::login::LoginInfo::default(), false),
                 };
+                let was_active = self.login_auto[slot].is_active();
+                if !was_active && info.on_login {
+                    bd_log!(
+                        info,
+                        "login",
+                        "login screen detected for {} (needs_enter={}, waiting={}, url={})",
+                        self.tab_name(slot),
+                        info.needs_enter,
+                        info.waiting,
+                        info.url.is_some()
+                    );
+                }
                 let events = self.login_auto[slot].tick(
                     now,
                     info.on_login,
@@ -5936,9 +6157,11 @@ impl AppView {
                 for event in events {
                     match event {
                         crate::login::LoginEvent::PressEnter => {
+                            bd_log!(info, "login", "pressing Enter for {}", self.tab_name(slot));
                             self.send_key_bytes(slot, b"\r", cx);
                         }
                         crate::login::LoginEvent::OpenUrl(url) => {
+                            bd_log!(info, "login", "opening login URL for {}", self.tab_name(slot));
                             let queued = crate::login::spawn_open_url(&url);
                             if queued {
                                 self.toast(
@@ -5954,6 +6177,7 @@ impl AppView {
                             dirty = true;
                         }
                         crate::login::LoginEvent::SignedIn => {
+                            bd_log!(info, "login", "signed in for {}", self.tab_name(slot));
                             let was_plain = self.live[slot].as_ref().is_some_and(|l| l.plain_login);
                             self.last_profiles_refresh_ms = 0;
                             self.refresh_profiles(cx);
@@ -5979,6 +6203,7 @@ impl AppView {
                             dirty = true;
                         }
                         crate::login::LoginEvent::Stuck => {
+                            bd_log!(info, "login", "login stuck for {}", self.tab_name(slot));
                             let was_plain = self.live[slot].as_ref().is_some_and(|l| l.plain_login);
                             let logged = self.profiles.get(account).is_some_and(|p| p.logged_in);
                             if !was_plain && !logged {
diff --git a/src/attachments.rs b/src/attachments.rs
index 666bfd5..228abaa 100644
--- a/src/attachments.rs
+++ b/src/attachments.rs
@@ -394,14 +394,20 @@ mod tests {
             },
         ];
         let suffix = prompt_suffix(&files, inbox);
+        let p1 = inbox.join("patch.diff");
+        let p2 = inbox.join("log.txt");
         assert_eq!(
             suffix,
-            "\n\nAttached files:\n- /home/u/.config/buffdeck/inbox/m1/patch.diff (1.2 KB)\n- /home/u/.config/buffdeck/inbox/m1/log.txt (512 B)"
+            format!(
+                "\n\nAttached files:\n- {} (1.2 KB)\n- {} (512 B)",
+                p1.display(),
+                p2.display()
+            )
         );
         assert_eq!(prompt_suffix(&[], inbox), "");
         assert_eq!(
             copy_path_text(&files, inbox),
-            "/home/u/.config/buffdeck/inbox/m1/patch.diff\n/home/u/.config/buffdeck/inbox/m1/log.txt"
+            format!("{}\n{}", p1.display(), p2.display())
         );
         assert_eq!(copy_path_text(&[], inbox), "");
     }
diff --git a/src/brain.rs b/src/brain.rs
index 2268ad2..9acff36 100644
--- a/src/brain.rs
+++ b/src/brain.rs
@@ -278,7 +278,11 @@ impl AppView {
     pub fn brain_auto_candidate(&self) -> Option<usize> {
         let today = crate::stats::today_tokens_by_slot(&self.chats);
         let candidates: Vec<(usize, u64)> = (0..MAX_PROFILES)
-            .filter(|a| self.profiles.get(*a).is_some_and(|p| p.logged_in))
+            .filter(|a| {
+                self.settings.account_on(*a)
+                    && !self.settings.account_locked(*a)
+                    && self.profiles.get(*a).is_some_and(|p| p.logged_in)
+            })
             .map(|a| (a, today.get(a).copied().unwrap_or(0)))
             .collect();
         pick_auto_account(&candidates)
@@ -427,6 +431,14 @@ impl AppView {
 
     /// Refuse a logged-out account with one clear toast and note.
     fn brain_require_login(&mut self, account: usize, cx: &mut Context<Self>) -> bool {
+        if let Some(reason) = self.account_block_reason(account) {
+            self.toast(reason.clone(), pal().amber);
+            self.brain_last_note = reason.clone();
+            bd_log!(info, "brain", "blocked: {}", reason);
+            self.publish_brain_status();
+            cx.notify();
+            return false;
+        }
         if self.profiles.get(account).is_some_and(|p| p.logged_in) {
             return true;
         }
diff --git a/src/checks.rs b/src/checks.rs
index 3a7204c..2f085bf 100644
--- a/src/checks.rs
+++ b/src/checks.rs
@@ -62,10 +62,27 @@ impl CheckRow {
 }
 
 fn is_executable(path: &Path) -> bool {
-    use std::os::unix::fs::PermissionsExt;
-    fs::metadata(path)
-        .map(|m| m.is_file() && m.permissions().mode() & 0o111 != 0)
-        .unwrap_or(false)
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::PermissionsExt;
+        fs::metadata(path)
+            .map(|m| m.is_file() && m.permissions().mode() & 0o111 != 0)
+            .unwrap_or(false)
+    }
+    #[cfg(not(unix))]
+    {
+        let ok_ext = path
+            .extension()
+            .and_then(|e| e.to_str())
+            .map(|e| {
+                matches!(
+                    e.to_ascii_lowercase().as_str(),
+                    "exe" | "cmd" | "bat" | "com"
+                )
+            })
+            .unwrap_or(false);
+        path.is_file() && ok_ext
+    }
 }
 
 /// PID of a live BuffDeck that holds `instance.lock`, if any.
diff --git a/src/cli_release.rs b/src/cli_release.rs
index 2978e3c..4103034 100644
--- a/src/cli_release.rs
+++ b/src/cli_release.rs
@@ -172,9 +172,7 @@ pub fn detect_version(cli_bin: &Path) -> Option<String> {
         Ok(out) => out,
         Err(_) => {
             if !handle.is_finished() {
-                unsafe {
-                    libc::kill(pid as i32, libc::SIGKILL);
-                }
+                crate::platform::kill_pid(pid);
             }
             let _ = handle.join();
             return None;
@@ -330,12 +328,12 @@ pub fn rollback(cli_bin: &Path) -> Result<(), String> {
 #[cfg(test)]
 mod tests {
     use super::*;
-    use std::os::unix::fs::PermissionsExt;
 
+    #[cfg(unix)]
     fn script(dir: &Path, name: &str, body: &str) -> PathBuf {
         let p = dir.join(name);
         std::fs::write(&p, body).unwrap();
-        std::fs::set_permissions(&p, std::fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(&p);
         p
     }
 
@@ -412,6 +410,7 @@ mod tests {
         );
     }
 
+    #[cfg(unix)]
     #[test]
     fn detect_version_runs_the_binary() {
         let d = tmp("detect");
@@ -429,6 +428,7 @@ mod tests {
         let _ = std::fs::remove_dir_all(&d);
     }
 
+    #[cfg(unix)]
     #[test]
     fn cached_version_reuses_cache_and_refreshes() {
         let d = tmp("cache");
@@ -475,7 +475,7 @@ mod tests {
             ),
         )
         .unwrap();
-        std::fs::set_permissions(&cli, std::fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(&cli);
         assert_eq!(
             cached_version(&cache, &cli, 10_000, 12_500),
             Some("v0.2.40".to_string())
@@ -510,13 +510,13 @@ mod tests {
         let cli = d.join("freebuff");
         let new_bin = d.join("freebuff.new");
         std::fs::write(&cli, b"old").unwrap();
-        std::fs::set_permissions(&cli, std::fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(&cli);
         assert_eq!(prev_path(&cli), d.join("freebuff.prev"));
         // Missing new binary is refused and changes nothing.
         assert!(swap_with_prev(&new_bin, &cli).is_err());
         assert_eq!(std::fs::read(&cli).unwrap(), b"old");
         std::fs::write(&new_bin, b"new").unwrap();
-        std::fs::set_permissions(&new_bin, std::fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(&new_bin);
         swap_with_prev(&new_bin, &cli).unwrap();
         assert_eq!(std::fs::read(&cli).unwrap(), b"new");
         assert_eq!(std::fs::read(prev_path(&cli)).unwrap(), b"old");
diff --git a/src/config.rs b/src/config.rs
index c78177c..2e8b313 100644
--- a/src/config.rs
+++ b/src/config.rs
@@ -5,6 +5,8 @@ use std::path::{Path, PathBuf};
 
 pub const VERSION: &str = env!("CARGO_PKG_VERSION");
 pub const MAX_PROFILES: usize = 4;
+/// Accounts that can be on at the same time (normal use is two accounts).
+pub const MAX_ENABLED_ACCOUNTS: usize = 2;
 /// Pseudo-slot for chats from the Freebuff desktop app (unified into history and stats).
 pub const DESKTOP_SLOT: usize = MAX_PROFILES;
 pub const PROFILE_INPUT_IDS: [&str; MAX_PROFILES] =
@@ -111,6 +113,13 @@ pub struct Settings {
     /// Pair with other BuffDeck PCs on the LAN automatically (no code). Off: manual pairing only.
     pub auto_pair: bool,
     pub profile_names: Vec<String>,
+    /// Account slots that are on. Accounts 1 and 2 are on by default; accounts 3
+    /// and 4 are opt-in (off, greyed out). At most `MAX_ENABLED_ACCOUNTS` are on.
+    #[serde(default = "default_enabled_accounts")]
+    pub enabled_accounts: [bool; MAX_PROFILES],
+    /// Optional lock: this account slot cannot start or get messages until unlocked.
+    #[serde(default)]
+    pub locked_account: Option<usize>,
     /// Old shared LAN message key. Migrated once into `peers.json` as the paired
     /// peer `legacy`; omitted from settings.json when empty.
     #[serde(skip_serializing_if = "String::is_empty")]
@@ -174,6 +183,11 @@ fn default_brain_interval_secs() -> u64 {
     DEFAULT_BRAIN_INTERVAL_SECS
 }
 
+/// Accounts 1 and 2 are on by default; accounts 3 and 4 are opt-in.
+fn default_enabled_accounts() -> [bool; MAX_PROFILES] {
+    [true, true, false, false]
+}
+
 impl Default for Settings {
     fn default() -> Self {
         Self {
@@ -185,6 +199,8 @@ impl Default for Settings {
             removed_peers: Vec::new(),
             auto_pair: true,
             profile_names: Vec::new(),
+            enabled_accounts: default_enabled_accounts(),
+            locked_account: None,
             msg_key: String::new(),
             hide_fleet_prompts: false,
             layout: LayoutCfg::default(),
@@ -210,9 +226,19 @@ impl Default for Settings {
 }
 
 pub fn home_dir() -> PathBuf {
-    std::env::var_os("HOME")
-        .map(PathBuf::from)
-        .unwrap_or_else(|| PathBuf::from("/"))
+    if let Some(v) = std::env::var_os("HOME")
+        && !v.is_empty()
+    {
+        return PathBuf::from(v);
+    }
+    // Windows desktop launches have no HOME; use the profile folder.
+    #[cfg(windows)]
+    if let Some(v) = std::env::var_os("USERPROFILE")
+        && !v.is_empty()
+    {
+        return PathBuf::from(v);
+    }
+    PathBuf::from("/")
 }
 
 pub fn buffdeck_home() -> PathBuf {
@@ -249,6 +275,7 @@ pub fn load_settings() -> Settings {
         s.fleet_port = DEFAULT_FLEET_PORT;
     }
     sanitize_brain_settings(&mut s);
+    sanitize_account_settings(&mut s);
     migrate_layout(&mut s, had_layout_version);
     s
 }
@@ -264,6 +291,40 @@ fn sanitize_brain_settings(s: &mut Settings) {
         .clamp(MIN_BRAIN_INTERVAL_SECS, MAX_BRAIN_INTERVAL_SECS);
 }
 
+/// Keep at most `MAX_ENABLED_ACCOUNTS` accounts on; drop a lock on an off slot.
+fn sanitize_account_settings(s: &mut Settings) {
+    let mut on = 0usize;
+    for slot in 0..MAX_PROFILES {
+        if s.enabled_accounts[slot] {
+            on += 1;
+            if on > MAX_ENABLED_ACCOUNTS {
+                s.enabled_accounts[slot] = false;
+            }
+        }
+    }
+    if s.locked_account
+        .is_some_and(|slot| slot >= MAX_PROFILES || !s.enabled_accounts[slot])
+    {
+        s.locked_account = None;
+    }
+    // An off account must not stay the brain account (no background use).
+    if s.brain_enabled && !s.enabled_accounts[s.brain_account.min(MAX_PROFILES - 1)] {
+        s.brain_enabled = false;
+    }
+}
+
+impl Settings {
+    /// True when an account slot is on (not greyed out).
+    pub fn account_on(&self, slot: usize) -> bool {
+        slot < MAX_PROFILES && self.enabled_accounts.get(slot).copied().unwrap_or(false)
+    }
+
+    /// True when an on account slot is locked.
+    pub fn account_locked(&self, slot: usize) -> bool {
+        self.account_on(slot) && self.locked_account == Some(slot)
+    }
+}
+
 /// Migrate old sidebar layouts and drop unknown panel ids.
 fn migrate_layout(s: &mut Settings, had_layout_version: bool) {
     // One-time migration to the calmer default layout. Reset the version so
@@ -341,6 +402,11 @@ pub fn hostname() -> String {
     {
         return v.trim().to_string();
     }
+    if let Ok(v) = std::env::var("COMPUTERNAME")
+        && !v.trim().is_empty()
+    {
+        return v.trim().to_string();
+    }
     for p in ["/proc/sys/kernel/hostname", "/etc/hostname"] {
         if let Ok(t) = fs::read_to_string(p) {
             let t = t.trim();
@@ -414,7 +480,18 @@ pub fn cli_bin() -> PathBuf {
     {
         return PathBuf::from(v);
     }
-    default_cli_dir().join("freebuff")
+    let p = default_cli_dir().join("freebuff");
+    if p.is_file() {
+        return p;
+    }
+    #[cfg(windows)]
+    {
+        let exe = default_cli_dir().join("freebuff.exe");
+        if exe.is_file() {
+            return exe;
+        }
+    }
+    p
 }
 
 pub fn cli_installed() -> bool {
@@ -525,7 +602,7 @@ pub fn clean_cwd(input: &str) -> String {
         s = home_dir().join(rest).to_string_lossy().to_string();
     }
     let p = PathBuf::from(&s);
-    let p = fs::canonicalize(&p).unwrap_or(p);
+    let p = crate::platform::strip_win_prefix(fs::canonicalize(&p).unwrap_or(p));
     p.to_string_lossy().to_string()
 }
 
@@ -683,6 +760,48 @@ mod tests {
         assert!(!on.layout.collapsed.iter().any(|c| c == "queue"));
     }
 
+    #[test]
+    fn account_guard_defaults_and_limit() {
+        let s = Settings::default();
+        assert_eq!(s.enabled_accounts, [true, true, false, false]);
+        assert_eq!(s.locked_account, None);
+        assert!(s.account_on(0) && s.account_on(1));
+        assert!(!s.account_on(2) && !s.account_on(3));
+        assert!(!s.account_locked(0));
+        // Old settings files without account keys load with accounts 3 and 4 off.
+        let mut old = settings_from(r#"{"theme":"neon"}"#);
+        sanitize_account_settings(&mut old);
+        assert_eq!(old.enabled_accounts, [true, true, false, false]);
+        // A file with all four on is cut to two.
+        let mut all = settings_from(
+            r#"{"enabled_accounts":[true,true,true,true],"locked_account":3}"#,
+        );
+        sanitize_account_settings(&mut all);
+        assert_eq!(all.enabled_accounts, [true, true, false, false]);
+        assert_eq!(all.locked_account, None, "a lock on an off slot is dropped");
+        // A lock on an on slot stays.
+        let mut locked = settings_from(r#"{"locked_account":1}"#);
+        sanitize_account_settings(&mut locked);
+        assert_eq!(locked.locked_account, Some(1));
+        assert!(locked.account_locked(1));
+        assert!(!locked.account_locked(0));
+        // Out-of-range locks are dropped.
+        let mut wild = settings_from(r#"{"locked_account":99}"#);
+        sanitize_account_settings(&mut wild);
+        assert_eq!(wild.locked_account, None);
+        // A brain on an off account is turned off when settings load.
+        let mut brain = settings_from(
+            r#"{"enabled_accounts":[false,true,true,false],"brain_enabled":true,"brain_account":0}"#,
+        );
+        sanitize_account_settings(&mut brain);
+        assert!(!brain.brain_enabled, "brain on an off account must be off");
+        let mut brain_on = settings_from(
+            r#"{"enabled_accounts":[false,true,true,false],"brain_enabled":true,"brain_account":2}"#,
+        );
+        sanitize_account_settings(&mut brain_on);
+        assert!(brain_on.brain_enabled, "brain on an on account stays on");
+    }
+
     #[test]
     fn layout_v2_keeps_hidden_message_hidden() {
         let mut s = settings_from(
diff --git a/src/control.rs b/src/control.rs
index 5d573f0..04430be 100644
--- a/src/control.rs
+++ b/src/control.rs
@@ -1100,12 +1100,11 @@ pub fn helper_dir() -> std::path::PathBuf {
 }
 
 fn write_executable(path: &Path, text: &str) {
-    use std::os::unix::fs::PermissionsExt;
     if let Ok(mut f) = fs::File::create(path) {
         let _ = f.write_all(text.as_bytes());
         let _ = f.flush();
     }
-    let _ = fs::set_permissions(path, fs::Permissions::from_mode(0o755));
+    crate::platform::make_executable(path);
 }
 
 /// Install the `buffdeck-msg` wrapper for the agent shells. It finds `buffdeck` through
@@ -1122,6 +1121,16 @@ pub fn install_helper() {
     let dir = helper_dir();
     let _ = fs::create_dir_all(&dir);
     write_executable(&dir.join(HELPER_NAME), &script);
+    // Windows shells (cmd, PowerShell) look for .cmd/.exe, not the extensionless sh script.
+    #[cfg(windows)]
+    {
+        let exe_win = exe.to_string_lossy().replace('%', "%%");
+        let cmd_script = format!(
+            "@echo off\r\nrem BuffDeck agent message helper (installed by BuffDeck).\r\nif defined BUFFDECK_BIN if exist \"%BUFFDECK_BIN%\" (\r\n  \"%BUFFDECK_BIN%\" msg %*\r\n  exit /b %errorlevel%\r\n)\r\n\"{}\" msg %*\r\n",
+            exe_win
+        );
+        write_executable(&dir.join("buffdeck-msg.cmd"), &cmd_script);
+    }
     // Also expose it in ~/.local/bin (usually on PATH) for shells outside BuffDeck tabs.
     // Skipped for test homes (BUFFDECK_HOME set) so tests never touch the user's home.
     if std::env::var_os("BUFFDECK_HOME").is_none() {
@@ -1164,8 +1173,7 @@ impl Control {
             let path = ctl_env_path();
             let text = format!("BUFFDECK_CTL_PORT={}\nBUFFDECK_CTL_TOKEN={}\n", port, token);
             if fs::write(&path, text).is_ok() {
-                use std::os::unix::fs::PermissionsExt;
-                let _ = fs::set_permissions(&path, fs::Permissions::from_mode(0o600));
+                crate::platform::set_private(&path);
             }
         }
         let (out_tx, out_rx) = mpsc::channel::<Outbound>();
@@ -2647,6 +2655,7 @@ impl Control {
             .map(crate::mail::slot_tag)
             .unwrap_or_else(|| "user".into());
         let from_label = format!("{}/{}", local_name, from_tail);
+        let settings = config::load_settings();
         let mut sent: Vec<Value> = Vec::new();
         let mut errors: Vec<String> = Vec::new();
         for t in &targets {
@@ -2703,6 +2712,10 @@ impl Control {
                     errors.push(format!("a{} is not logged in", slot + 1));
                     continue;
                 }
+                if !settings.account_on(slot) || settings.account_locked(slot) {
+                    errors.push(format!("a{} is off or locked", slot + 1));
+                    continue;
+                }
                 match crate::mail::deliver(&from_label, slot, &text, now_ms()) {
                     Ok(m) => sent.push(json!({"to": t, "ok": true, "id": m.id})),
                     Err(e) => errors.push(format!("{}: {}", t, e)),
@@ -3208,7 +3221,15 @@ impl Control {
             return json!({
                 "ok": false,
                 "forbidden": true,
-                "error": format!("a{} is not logged in on this PC", m.slot + 1),
+                "error": format!("a{} is not logged in on this PC", m.slot + 1)
+            });
+        }
+        let settings = config::load_settings();
+        if !settings.account_on(m.slot) || settings.account_locked(m.slot) {
+            return json!({
+                "ok": false,
+                "forbidden": true,
+                "error": format!("a{} is off or locked on this PC", m.slot + 1),
             });
         }
         let from_tail: String = if m.from.trim().is_empty() {
@@ -4665,18 +4686,12 @@ fn url_decode(s: &str) -> String {
 /// Write bytes to `path` (creating folders) with mode 0600.
 fn write_private(path: &Path, bytes: &[u8]) -> std::io::Result<()> {
     use std::io::Write as _;
-    use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};
     if let Some(dir) = path.parent() {
         fs::create_dir_all(dir)?;
     }
-    let mut f = fs::OpenOptions::new()
-        .write(true)
-        .create(true)
-        .truncate(true)
-        .mode(0o600)
-        .open(path)?;
+    let mut f = crate::platform::create_private(path)?;
     f.write_all(bytes)?;
-    let _ = fs::set_permissions(path, fs::Permissions::from_mode(0o600));
+    crate::platform::set_private(path);
     Ok(())
 }
 
@@ -5951,8 +5966,8 @@ fn open_folder_path_in(raw: &str, home: Option<&std::path::Path>) -> Option<Stri
 }
 
 fn open_folder_path(raw: &str) -> Option<String> {
-    let home = std::env::var_os("HOME").map(std::path::PathBuf::from);
-    open_folder_path_in(raw, home.as_deref())
+    let home = crate::config::home_dir();
+    open_folder_path_in(raw, Some(home.as_path()))
 }
 
 /// `POST /ctl/new-project`: run the preflight checks, create `root/name`
@@ -7575,17 +7590,18 @@ mod tests {
     #[test]
     fn open_folder_validates_and_queues() {
         let _guard = lock_env();
-        let home = format!("/tmp/bd_ctl_open_folder_{}", std::process::id());
+        let home = std::env::temp_dir().join(format!("bd_ctl_open_folder_{}", std::process::id()));
         let _ = fs::remove_dir_all(&home);
-        let dir = format!("{}/proj one", home);
-        fs::create_dir_all(&dir).unwrap();
-        unsafe { std::env::set_var("BUFFDECK_HOME", format!("{}/cfg", home)) };
+        let dir_path = home.join("proj one");
+        fs::create_dir_all(&dir_path).unwrap();
+        let dir = dir_path.to_string_lossy().into_owned();
+        unsafe { std::env::set_var("BUFFDECK_HOME", home.join("cfg")) };
 
-        let home_path = std::path::Path::new(&home);
+        let home_path = home.as_path();
         assert_eq!(open_folder_path_in("", Some(home_path)), None);
         assert_eq!(open_folder_path_in("relative/dir", Some(home_path)), None);
         assert_eq!(
-            open_folder_path_in(&format!("{}/missing", home), Some(home_path)),
+            open_folder_path_in(&home.join("missing").to_string_lossy(), Some(home_path)),
             None
         );
         assert_eq!(
@@ -7614,11 +7630,11 @@ mod tests {
     #[test]
     fn new_project_creates_structure_map_and_queues_open() {
         let _guard = lock_env();
-        let home = format!("/tmp/bd_ctl_new_project_{}", std::process::id());
+        let home = std::env::temp_dir().join(format!("bd_ctl_new_project_{}", std::process::id()));
         let _ = fs::remove_dir_all(&home);
-        let root = std::path::Path::new(&home).join("projects");
+        let root = home.join("projects");
         fs::create_dir_all(&root).unwrap();
-        unsafe { std::env::set_var("BUFFDECK_HOME", format!("{}/cfg", home)) };
+        unsafe { std::env::set_var("BUFFDECK_HOME", home.join("cfg")) };
         let ctl = Control::start();
 
         let bad = new_project_response(&ctl, &root, ".hidden", "", false);
@@ -8587,13 +8603,16 @@ mod tests {
         assert_eq!(legacy.key_hex, peers::key_to_hex(&expected));
         assert_eq!(legacy.trust, peers::TrustLevel::Messages);
         // peers.json is private.
-        use std::os::unix::fs::PermissionsExt;
-        let mode = fs::metadata(peers::peers_path())
-            .unwrap()
-            .permissions()
-            .mode()
-            & 0o777;
-        assert_eq!(mode, 0o600);
+        #[cfg(unix)]
+        {
+            use std::os::unix::fs::PermissionsExt;
+            let mode = fs::metadata(peers::peers_path())
+                .unwrap()
+                .permissions()
+                .mode()
+                & 0o777;
+            assert_eq!(mode, 0o600);
+        }
         // A second run keeps one legacy peer.
         settings.msg_key = "old-shared-secret".into();
         assert!(migrate_legacy_msg_key(&mut settings));
@@ -9035,12 +9054,10 @@ mod tests {
 
     #[test]
     fn attachments_roundtrip_local_and_remote() {
-        use std::os::unix::fs::PermissionsExt;
         let _guard = lock_env();
-        let home = format!("/tmp/bd_ctl_files_{}", std::process::id());
-        let _ = fs::remove_dir_all(&home);
-        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
-        let home_dir = std::path::PathBuf::from(&home);
+        let home_dir = std::env::temp_dir().join(format!("bd_ctl_files_{}", std::process::id()));
+        let _ = fs::remove_dir_all(&home_dir);
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home_dir) };
         let _ = fs::create_dir_all(home_dir.join("sub"));
         fs::write(home_dir.join("sub").join("note.txt"), b"hello file").unwrap();
         let ctl = Control::start();
@@ -9075,8 +9092,12 @@ mod tests {
             inj.text
         );
         assert_eq!(fs::read(&dest).unwrap(), b"hello file");
-        let mode = fs::metadata(&dest).unwrap().permissions().mode() & 0o777;
-        assert_eq!(mode, 0o600);
+        #[cfg(unix)]
+        {
+            use std::os::unix::fs::PermissionsExt;
+            let mode = fs::metadata(&dest).unwrap().permissions().mode() & 0o777;
+            assert_eq!(mode, 0o600);
+        }
         assert!(ctl.finish_turn(1, "answer with file", &inj.text));
         let _ = ctl.take_injections();
         let t = ctl
@@ -9151,8 +9172,12 @@ mod tests {
         let (st, out) = ctl.handle_fleet_file("message=mfile-1&name=reported.log", &h, b"12345");
         assert_eq!(st, 200, "out is {}", out);
         assert_eq!(fs::read(&real).unwrap(), b"12345");
-        let mode = fs::metadata(&real).unwrap().permissions().mode() & 0o777;
-        assert_eq!(mode, 0o600);
+        #[cfg(unix)]
+        {
+            use std::os::unix::fs::PermissionsExt;
+            let mode = fs::metadata(&real).unwrap().permissions().mode() & 0o777;
+            assert_eq!(mode, 0o600);
+        }
         // An undeclared file and a wrong size are refused.
         let h = signed_headers(
             "PC-B",
@@ -9212,7 +9237,7 @@ mod tests {
             "text is {}",
             text
         );
-        let _ = fs::remove_dir_all(&home);
+        let _ = fs::remove_dir_all(&home_dir);
     }
 
     #[test]
@@ -9732,6 +9757,12 @@ mod tests {
         assert_eq!(r["ok"], true, "resp is {}", r);
         let r = ctl.handle_mail_send("a3", "not logged in", Some(0));
         assert_eq!(r["ok"], false, "logged-out account must be refused: {}", r);
+        // A logged-in account that is off (opt-in) is refused too.
+        let mut routes = test_routes();
+        routes.accounts[2].logged_in = true;
+        ctl.set_routes(routes);
+        let r = ctl.handle_mail_send("a3", "off account", Some(0));
+        assert_eq!(r["ok"], false, "off account must be refused: {}", r);
         let r = ctl.handle_mail_status();
         assert_eq!(r["total"], 1);
         let r = ctl.handle_mail_read(Some(1), true);
diff --git a/src/desktop.rs b/src/desktop.rs
index 895c410..b28ea8c 100644
--- a/src/desktop.rs
+++ b/src/desktop.rs
@@ -690,6 +690,9 @@ mod tests {
         assert_eq!(b, a);
         assert_eq!(cache.db_reads, 1, "unchanged db must not be reopened");
         // Add a row: the db file changes, so it is read once more.
+        // Windows file times tick in ~15 ms steps; wait one tick so the
+        // modification time of the db differs from the first scan.
+        std::thread::sleep(Duration::from_millis(30));
         {
             let conn = Connection::open(&db_path).unwrap();
             conn.execute_batch(
diff --git a/src/desktop_pane.rs b/src/desktop_pane.rs
index 7aaf0be..c11049b 100644
--- a/src/desktop_pane.rs
+++ b/src/desktop_pane.rs
@@ -18,6 +18,12 @@
 //! (bottom); with one desktop: desktop (top), terminal (bottom).
 //!
 //! CLI: `buffdeck --desktop-pane <status|show|stash|toggle|desk> [--json] [--cwd <dir>]`.
+//!
+//! On Windows the pane is tiled natively with Win32 (`SetWindowPos`), so no
+//! Hyprland is needed: `stash` hides the desktop window and `desk` stacks the
+//! desktops in the 36% right column (the desk terminal is Linux-only).
+
+#![cfg_attr(windows, allow(dead_code))]
 
 use serde_json::{Value, json};
 use std::path::{Path, PathBuf};
@@ -48,7 +54,7 @@ pub const MAX_DESK_DESKTOPS: usize = 2;
 const TERM_WAIT_MS: u64 = 8_000;
 
 const USAGE: &str =
-    "usage: buffdeck --desktop-pane <status|show|stash|toggle|desk> [--json] [--cwd <dir>]";
+    "usage: buffdeck --desktop-pane <status|show|stash|toggle|desk|desk2> [--json] [--cwd <dir>]\n  desk   tile BuffDeck left and Freebuff Desktop right (one window per running app)\n  desk2  opt-in: also start a second Freebuff Desktop window (own profile) and stack both";
 
 #[derive(Clone, Copy, Debug, PartialEq, Eq)]
 pub enum PaneState {
@@ -143,7 +149,7 @@ impl PaneConfig {
         let hyprctl = env_nonempty("BUFFDECK_HYPRCTL_BIN").unwrap_or_else(|| "hyprctl".into());
         let app = env_nonempty("BUFFDECK_FREEBUFF_APP")
             .map(PathBuf::from)
-            .unwrap_or_else(|| home_dir().join(".local/bin/freebuff.AppImage"));
+            .unwrap_or_else(default_app_path);
         let ratio = env_nonempty("BUFFDECK_DESKTOP_RATIO")
             .and_then(|v| v.trim().parse::<f64>().ok())
             .filter(|r| r.is_finite() && (0.05..=20.0).contains(r))
@@ -173,6 +179,24 @@ fn home_dir() -> PathBuf {
         .unwrap_or_else(|| PathBuf::from("/"))
 }
 
+/// Default Freebuff Desktop app path for this OS.
+#[cfg(not(windows))]
+fn default_app_path() -> PathBuf {
+    home_dir().join(".local/bin/freebuff.AppImage")
+}
+
+/// Default Freebuff Desktop app path for this OS.
+#[cfg(windows)]
+fn default_app_path() -> PathBuf {
+    let local = std::env::var_os("LOCALAPPDATA")
+        .map(PathBuf::from)
+        .unwrap_or_else(|| home_dir().join(r"AppData\Local"));
+    local
+        .join("Programs")
+        .join("@codebufffreebuff-desktop")
+        .join("Freebuff.exe")
+}
+
 /// One Hyprland client (`hyprctl -j clients`), reduced to what the pane needs.
 #[derive(Clone, Debug, PartialEq)]
 struct Win {
@@ -1271,37 +1295,88 @@ fn real() -> (PaneConfig, RealRunner) {
 }
 
 /// Read-only pane status.
+#[cfg(not(windows))]
 pub fn status() -> PaneStatus {
     let (cfg, runner) = real();
     query_status(&runner, &cfg)
 }
 
+/// Read-only pane status.
+#[cfg(windows)]
+pub fn status() -> PaneStatus {
+    win::status()
+}
+
 /// Bring Freebuff Desktop beside BuffDeck (launching it when closed) at 62/38.
+#[cfg(not(windows))]
 pub fn show() -> PaneStatus {
     let (cfg, runner) = real();
     finish(&cfg, &runner, show_with(&runner, &cfg))
 }
 
+/// Bring Freebuff Desktop beside BuffDeck (launching it when closed) at 62/38.
+#[cfg(windows)]
+pub fn show() -> PaneStatus {
+    win::show()
+}
+
 /// Move Freebuff Desktop off the workspace to `special:desktop`.
+#[cfg(not(windows))]
 pub fn stash() -> PaneStatus {
     let (cfg, runner) = real();
     finish(&cfg, &runner, stash_with(&runner, &cfg))
 }
 
+/// Hide Freebuff Desktop (stash) on Windows.
+#[cfg(windows)]
+pub fn stash() -> PaneStatus {
+    win::stash()
+}
+
 /// Toggle the desktop pane: beside -> stash, otherwise -> show.
+#[cfg(not(windows))]
 pub fn toggle() -> PaneStatus {
     let (cfg, runner) = real();
     finish(&cfg, &runner, toggle_with(&runner, &cfg))
 }
 
+/// Toggle the desktop pane: beside -> stash, otherwise -> show.
+#[cfg(windows)]
+pub fn toggle() -> PaneStatus {
+    win::toggle()
+}
+
 /// Open the desk layout: BuffDeck left (64%); right column (36%) with desktop 1,
 /// a dedicated terminal (`buffdeck-desk`), and desktop 2. `cwd` is the folder
 /// for a newly opened desk terminal.
+#[cfg(not(windows))]
 pub fn open_desk(cwd: Option<&Path>) -> PaneStatus {
     let (cfg, runner) = real();
     finish(&cfg, &runner, desk_with(&runner, &cfg, cwd))
 }
 
+/// Open the desk layout on Windows: BuffDeck 64% left; desktops stacked in the
+/// 36% right column (no desk terminal).
+#[cfg(windows)]
+pub fn open_desk(cwd: Option<&Path>) -> PaneStatus {
+    win::open_desk_api(cwd)
+}
+
+/// Opt-in on Linux: same desk layout as `open_desk` (Hyprland can stack two
+/// running desktop windows already).
+#[cfg(not(windows))]
+pub fn open_desk_second(cwd: Option<&Path>) -> PaneStatus {
+    open_desk(cwd)
+}
+
+/// Opt-in on Windows: start a second Freebuff Desktop window with its own
+/// profile folder when fewer than two are running, then stack both in the desk
+/// column. Not the default: `desk` keeps one window per running app.
+#[cfg(windows)]
+pub fn open_desk_second(cwd: Option<&Path>) -> PaneStatus {
+    win::open_desk_second_api(cwd)
+}
+
 /// CLI entry point for `buffdeck --desktop-pane ...`; returns the exit code.
 pub fn cli(args: &[String]) -> i32 {
     let mut json = false;
@@ -1351,6 +1426,7 @@ pub fn cli(args: &[String]) -> i32 {
         "stash" => stash(),
         "toggle" => toggle(),
         "desk" => open_desk(cwd.as_deref()),
+        "desk2" => open_desk_second(cwd.as_deref()),
         other => {
             eprintln!("buffdeck --desktop-pane: unknown action {other}\n{USAGE}");
             return 2;
@@ -1364,6 +1440,901 @@ pub fn cli(args: &[String]) -> i32 {
     0
 }
 
+// ------------------------------------------------------------ Windows backend
+//
+// Native Win32 tiling for the desktop pane: no compositor or Hyprland needed.
+// Windows are found by process image (BuffDeck vs Freebuff Desktop) and placed
+// with SetWindowPos on the work area of the monitor that holds BuffDeck.
+// "Stash" hides the desktop window; "beside" keeps BuffDeck left (ratio share)
+// and Desktop right; "desk" gives BuffDeck 64% left and stacks the desktops in
+// the 36% right column (no desk terminal on Windows).
+
+#[cfg(windows)]
+#[allow(unsafe_op_in_unsafe_fn)]
+mod win {
+    use super::*;
+    use std::sync::Once;
+    use windows_sys::Win32::Foundation::{CloseHandle, HWND, LPARAM, RECT};
+    use windows_sys::Win32::Graphics::Gdi::{
+        GetMonitorInfoW, MONITOR_DEFAULTTONEAREST, MONITORINFO, MonitorFromWindow,
+    };
+    use windows_sys::Win32::System::Threading::{
+        OpenProcess, PROCESS_QUERY_LIMITED_INFORMATION, QueryFullProcessImageNameW,
+    };
+    use windows_sys::Win32::UI::HiDpi::{
+        DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2, SetProcessDpiAwarenessContext,
+    };
+    use windows_sys::Win32::UI::WindowsAndMessaging::{
+        EnumWindows, GWL_EXSTYLE, GWL_STYLE, GW_OWNER, GetClassNameW, GetSystemMetrics, GetWindow,
+        GetWindowLongPtrW, GetWindowPlacement, GetWindowRect, GetWindowTextW,
+        GetWindowThreadProcessId, IsIconic, IsWindowVisible, IsZoomed, SM_CXSCREEN, SM_CYSCREEN,
+        SWP_NOACTIVATE, SWP_NOZORDER, SW_HIDE, SW_RESTORE, SW_SHOWNOACTIVATE, SetWindowPos,
+        ShowWindow, WINDOWPLACEMENT, WS_CAPTION, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW,
+    };
+
+    /// Max pixel difference between a window edge and its target slot.
+    const TOLERANCE: i32 = 32;
+
+    #[derive(Clone, Copy, Debug, PartialEq, Eq)]
+    enum Kind {
+        Deck,
+        Desktop,
+    }
+
+    /// One top-level window owned by BuffDeck or Freebuff Desktop.
+    #[derive(Clone, Debug, PartialEq, Eq)]
+    struct W {
+        hwnd: isize,
+        pid: u32,
+        kind: Kind,
+        title: String,
+        visible: bool,
+        minimized: bool,
+        zoomed: bool,
+        x: i32,
+        y: i32,
+        w: i32,
+        h: i32,
+    }
+
+    /// Classify one executable path for the pane, or None for other apps.
+    fn win_kind(exe: &str, app: &Path) -> Option<Kind> {
+        let norm = exe.replace('/', "\\").to_ascii_lowercase();
+        let want = app.to_string_lossy().replace('/', "\\").to_ascii_lowercase();
+        if !want.is_empty() && norm == want {
+            return Some(Kind::Desktop);
+        }
+        if norm.ends_with("\\@codebufffreebuff-desktop\\freebuff.exe") {
+            return Some(Kind::Desktop);
+        }
+        if norm.ends_with("\\buffdeck.exe") {
+            return Some(Kind::Deck);
+        }
+        None
+    }
+
+    /// BuffDeck left (ratio share) and Freebuff Desktop right.
+    fn split_panes(
+        work: (i32, i32, i32, i32),
+        ratio: f64,
+    ) -> ((i32, i32, i32, i32), (i32, i32, i32, i32)) {
+        let (x, y, w, h) = work;
+        let frac = (ratio / (1.0 + ratio)).clamp(0.05, 0.95);
+        let deck_w = ((w as f64) * frac).round() as i32;
+        (
+            (x, y, deck_w, h),
+            (x + deck_w, y, w - deck_w, h),
+        )
+    }
+
+    /// Desk layout: BuffDeck 64% left; desktops stacked in the 36% right column.
+    fn desk_panes(
+        work: (i32, i32, i32, i32),
+        desktops: usize,
+    ) -> ((i32, i32, i32, i32), Vec<(i32, i32, i32, i32)>) {
+        let (x, y, w, h) = work;
+        let deck_w = ((w as f64) * (1.0 - DESK_COLUMN_SHARE)).round() as i32;
+        let n = desktops.clamp(1, MAX_DESK_DESKTOPS) as i32;
+        let mut out = Vec::with_capacity(n as usize);
+        for i in 0..n {
+            let top = y + h * i / n;
+            let bottom = y + h * (i + 1) / n;
+            out.push((x + deck_w, top, w - deck_w, bottom - top));
+        }
+        ((x, y, deck_w, h), out)
+    }
+
+    fn near(a: (i32, i32, i32, i32), b: (i32, i32, i32, i32)) -> bool {
+        (a.0 - b.0).abs() <= TOLERANCE
+            && (a.1 - b.1).abs() <= TOLERANCE
+            && (a.2 - b.2).abs() <= TOLERANCE
+            && (a.3 - b.3).abs() <= TOLERANCE
+    }
+
+    /// True when the desktop window sits directly right of BuffDeck, same top/height.
+    fn beside(deck: &W, desktop: &W) -> bool {
+        desktop.visible
+            && !desktop.minimized
+            && !desktop.zoomed
+            && deck.w > 0
+            && desktop.w > 0
+            && (desktop.x - (deck.x + deck.w)).abs() <= TOLERANCE
+            && (desktop.y - deck.y).abs() <= TOLERANCE
+            && (desktop.h - deck.h).abs() <= TOLERANCE
+    }
+
+    fn pick_desktop<'a>(wins: &'a [W], deck: Option<&W>) -> Option<&'a W> {
+        let desks = || wins.iter().filter(|w| w.kind == Kind::Desktop);
+        if let Some(d) = deck
+            && let Some(w) = desks().find(|w| w.visible && !w.minimized && beside(d, w))
+        {
+            return Some(w);
+        }
+        desks()
+            .find(|w| w.visible && !w.minimized)
+            .or_else(|| desks().find(|w| w.visible))
+            .or_else(|| desks().next())
+    }
+
+    fn build(cfg: &PaneConfig, wins: &[W]) -> PaneStatus {
+        let deck = wins.iter().find(|w| w.kind == Kind::Deck);
+        let desktop = pick_desktop(wins, deck);
+        let state = match (deck, desktop) {
+            (None, _) => PaneState::NoDeck,
+            (Some(_), None) => PaneState::Closed,
+            (Some(_), Some(w)) if !w.visible || w.minimized => PaneState::Stashed,
+            (Some(d), Some(w)) if beside(d, w) => PaneState::Beside,
+            (Some(_), Some(_)) => PaneState::Separate,
+        };
+        let share = match (state, deck, desktop) {
+            (PaneState::Beside, Some(d), Some(w)) if d.w + w.w > 0 => {
+                Some(d.w as f64 / (d.w + w.w) as f64 * 100.0)
+            }
+            _ => None,
+        };
+        let message = match state {
+            PaneState::Beside => match share {
+                Some(pct) => format!(
+                    "Freebuff Desktop is beside BuffDeck ({pct:.0}% / {:.0}%)",
+                    100.0 - pct
+                ),
+                None => "Freebuff Desktop is beside BuffDeck".into(),
+            },
+            PaneState::Separate => {
+                "Freebuff Desktop is not tiled beside BuffDeck; run show to tile it".into()
+            }
+            PaneState::Stashed => {
+                "Freebuff Desktop is stashed (hidden or minimized); toggle or show brings it back".into()
+            }
+            PaneState::Closed => "Freebuff Desktop is not running (show or toggle starts it)".into(),
+            PaneState::NoDeck => "BuffDeck window not found; start BuffDeck first.".into(),
+            PaneState::Unavailable => "window control is not available".into(),
+        };
+        PaneStatus {
+            state,
+            desktop_running: desktop.is_some(),
+            desktop_on_deck_workspace: state == PaneState::Beside,
+            deck_workspace: None,
+            desktop_workspace: None,
+            deck_addr: deck.map(|w| format!("0x{:x}", w.hwnd)),
+            desktop_addr: desktop.map(|w| format!("0x{:x}", w.hwnd)),
+            ratio: cfg.ratio,
+            deck_share_pct: share,
+            floating: false,
+            message,
+        }
+    }
+
+    fn init_dpi() {
+        static ONCE: Once = Once::new();
+        ONCE.call_once(|| unsafe {
+            let _ = SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
+        });
+    }
+
+    fn to_hwnd(v: isize) -> HWND {
+        v as *mut core::ffi::c_void
+    }
+
+    unsafe fn process_exe(pid: u32) -> Option<String> {
+        let p = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
+        if p.is_null() {
+            return None;
+        }
+        let mut buf = [0u16; 1024];
+        let mut len = buf.len() as u32;
+        let ok = QueryFullProcessImageNameW(p, 0, buf.as_mut_ptr(), &mut len);
+        CloseHandle(p);
+        if ok == 0 {
+            return None;
+        }
+        Some(String::from_utf16_lossy(&buf[..len as usize]))
+    }
+
+    struct EnumCtx<'a> {
+        app: &'a Path,
+        out: Vec<W>,
+    }
+
+    unsafe extern "system" fn enum_proc(h: HWND, l: LPARAM) -> i32 {
+        let ctx = &mut *(l as *mut EnumCtx<'_>);
+        let ex = GetWindowLongPtrW(h, GWL_EXSTYLE) as u32;
+        let style = GetWindowLongPtrW(h, GWL_STYLE) as u32;
+        if ex & (WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE) != 0 || style & WS_CAPTION == 0 {
+            return 1;
+        }
+        if !GetWindow(h, GW_OWNER).is_null() {
+            return 1;
+        }
+        let mut cbuf = [0u16; 128];
+        let clen = GetClassNameW(h, cbuf.as_mut_ptr(), cbuf.len() as i32);
+        if String::from_utf16_lossy(&cbuf[..clen.max(0) as usize])
+            .eq_ignore_ascii_case("Chrome_WidgetWin_0")
+        {
+            return 1;
+        }
+        let mut tbuf = [0u16; 256];
+        let tlen = GetWindowTextW(h, tbuf.as_mut_ptr(), tbuf.len() as i32);
+        let title = String::from_utf16_lossy(&tbuf[..tlen.max(0) as usize]);
+        if title.is_empty() {
+            return 1;
+        }
+        let iconic = IsIconic(h) != 0;
+        let mut r: RECT = std::mem::zeroed();
+        if iconic {
+            // Minimized windows report a tiny off-screen rect; use the normal rect.
+            let mut wp: WINDOWPLACEMENT = std::mem::zeroed();
+            wp.length = std::mem::size_of::<WINDOWPLACEMENT>() as u32;
+            if GetWindowPlacement(h, &mut wp) == 0 || wp.rcNormalPosition.right <= wp.rcNormalPosition.left {
+                return 1;
+            }
+            r = wp.rcNormalPosition;
+        } else if GetWindowRect(h, &mut r) == 0 {
+            return 1;
+        }
+        let (w, hgt) = (r.right - r.left, r.bottom - r.top);
+        if w < 200 || hgt < 120 {
+            return 1;
+        }
+        let mut pid = 0u32;
+        GetWindowThreadProcessId(h, &mut pid);
+        if pid == 0 {
+            return 1;
+        }
+        let Some(exe) = process_exe(pid) else {
+            return 1;
+        };
+        let Some(kind) = win_kind(&exe, ctx.app) else {
+            return 1;
+        };
+        ctx.out.push(W {
+            hwnd: h as isize,
+            pid,
+            kind,
+            title,
+            visible: IsWindowVisible(h) != 0,
+            minimized: iconic,
+            zoomed: IsZoomed(h) != 0,
+            x: r.left,
+            y: r.top,
+            w,
+            h: hgt,
+        });
+        1
+    }
+
+    fn read_windows(cfg: &PaneConfig) -> Vec<W> {
+        let mut ctx = EnumCtx {
+            app: cfg.app.as_path(),
+            out: Vec::new(),
+        };
+        unsafe {
+            EnumWindows(Some(enum_proc), &mut ctx as *mut EnumCtx<'_> as LPARAM);
+        }
+        ctx.out
+    }
+
+    unsafe fn work_area(anchor: HWND) -> (i32, i32, i32, i32) {
+        let mon = MonitorFromWindow(anchor, MONITOR_DEFAULTTONEAREST);
+        if !mon.is_null() {
+            let mut mi: MONITORINFO = std::mem::zeroed();
+            mi.cbSize = std::mem::size_of::<MONITORINFO>() as u32;
+            if GetMonitorInfoW(mon, &mut mi) != 0 {
+                let r = mi.rcWork;
+                return (r.left, r.top, r.right - r.left, r.bottom - r.top);
+            }
+        }
+        unsafe {
+            (
+                0,
+                0,
+                GetSystemMetrics(SM_CXSCREEN),
+                GetSystemMetrics(SM_CYSCREEN),
+            )
+        }
+    }
+
+    unsafe fn place(h: HWND, r: (i32, i32, i32, i32)) {
+        if IsIconic(h) != 0 || IsZoomed(h) != 0 {
+            ShowWindow(h, SW_RESTORE);
+        }
+        if IsWindowVisible(h) == 0 {
+            ShowWindow(h, SW_SHOWNOACTIVATE);
+        }
+        SetWindowPos(
+            h,
+            std::ptr::null_mut(),
+            r.0,
+            r.1,
+            r.2,
+            r.3,
+            SWP_NOZORDER | SWP_NOACTIVATE,
+        );
+    }
+
+    fn sleep_ms(ms: u64) {
+        std::thread::sleep(Duration::from_millis(ms));
+    }
+
+    fn launch(app: &Path) -> Result<(), String> {
+        Command::new(app)
+            .stdin(Stdio::null())
+            .stdout(Stdio::null())
+            .stderr(Stdio::null())
+            .spawn()
+            .map(|_| ())
+            .map_err(|e| format!("could not start {}: {e}", app.display()))
+    }
+
+    fn wait_for_desktop(cfg: &PaneConfig) -> (Vec<W>, bool, u64) {
+        let mut waited = 0u64;
+        loop {
+            sleep_ms(cfg.poll_ms);
+            waited = waited.saturating_add(cfg.poll_ms);
+            let wins = read_windows(cfg);
+            if wins.iter().any(|w| w.kind == Kind::Desktop) {
+                return (wins, true, waited);
+            }
+            if waited >= cfg.launch_wait_ms {
+                return (wins, false, waited);
+            }
+        }
+    }
+
+    /// Profile folder for the opt-in second Freebuff Desktop window.
+    fn second_desktop_dir() -> PathBuf {
+        crate::config::buffdeck_home().join("desk").join("b")
+    }
+
+    /// Start a second Freebuff Desktop with its own profile folder
+    /// (`--user-data-dir` + `FREEBUFF_DESKTOP_STATE_PATH`), like the deebuff
+    /// reference app does for its extra profiles. Opt-in only.
+    fn launch_second(app: &Path) -> Result<(), String> {
+        use std::os::windows::process::CommandExt;
+        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
+        let dir = second_desktop_dir();
+        std::fs::create_dir_all(&dir)
+            .map_err(|e| format!("could not create {}: {e}", dir.display()))?;
+        let userdata = dir.join("userdata");
+        let state = dir.join("state");
+        let cwd = crate::config::default_cwd();
+        // Start-Process detaches the new window from our stdio/handles, so a
+        // CLI run of `desk2` returns at once.
+        let quote = |s: String| s.replace('\'', "''");
+        let script = format!(
+            "Start-Process -FilePath '{}' -ArgumentList '{}' -WorkingDirectory '{}'",
+            quote(app.display().to_string()),
+            quote(format!("--user-data-dir={}", userdata.display())),
+            quote(cwd)
+        );
+        Command::new("powershell.exe")
+            .args(["-NoProfile", "-NonInteractive", "-Command", &script])
+            .env("FREEBUFF_DESKTOP_STATE_PATH", &state)
+            .creation_flags(CREATE_NO_WINDOW)
+            .stdin(Stdio::null())
+            .stdout(Stdio::null())
+            .stderr(Stdio::null())
+            .status()
+            .map_err(|e| format!("could not start a second Freebuff Desktop: {e}"))?;
+        Ok(())
+    }
+
+    fn wait_for_new_desktop(
+        cfg: &PaneConfig,
+        before: &[isize],
+        max_wait_ms: u64,
+    ) -> (Vec<W>, bool, u64) {
+        let mut waited = 0u64;
+        loop {
+            sleep_ms(cfg.poll_ms);
+            waited = waited.saturating_add(cfg.poll_ms);
+            let wins = read_windows(cfg);
+            if wins
+                .iter()
+                .any(|w| w.kind == Kind::Desktop && !before.contains(&w.hwnd))
+            {
+                return (wins, true, waited);
+            }
+            if waited >= max_wait_ms {
+                return (wins, false, waited);
+            }
+        }
+    }
+
+    fn desk_score(w: &W) -> (u8, i64) {
+        let shown = if w.visible && !w.minimized { 1u8 } else { 0 };
+        (shown, (w.w as i64) * (w.h as i64))
+    }
+
+    /// One window per running Freebuff Desktop process, best window first.
+    /// A single process can own more than one top-level window; never stack
+    /// two windows of the same process.
+    fn desk_windows(wins: &[W]) -> Vec<W> {
+        let mut best: Vec<W> = Vec::new();
+        for w in wins.iter().filter(|w| w.kind == Kind::Desktop) {
+            if let Some(i) = best.iter().position(|b| b.pid == w.pid) {
+                if desk_score(w) > desk_score(&best[i]) {
+                    best[i] = w.clone();
+                }
+            } else {
+                best.push(w.clone());
+            }
+        }
+        best.sort_by_key(|w| std::cmp::Reverse(desk_score(w)));
+        best
+    }
+
+    fn arrange_beside(cfg: &PaneConfig, wins: &[W]) -> PaneStatus {
+        let Some(deck) = wins.iter().find(|w| w.kind == Kind::Deck) else {
+            let mut out = build(cfg, wins);
+            out.message = "BuffDeck window not found; start BuffDeck first.".into();
+            return out;
+        };
+        let Some(desk) = pick_desktop(wins, Some(deck)) else {
+            return build(cfg, wins);
+        };
+        let work = unsafe { work_area(to_hwnd(deck.hwnd)) };
+        let (_, srect) = split_panes(work, cfg.ratio);
+        // Place the desktop first: Electron enforces a minimum window width, so
+        // the right column may be wider than planned. Give BuffDeck the rest.
+        unsafe {
+            place(to_hwnd(desk.hwnd), srect);
+        }
+        let mid = read_windows(cfg);
+        let col_w = mid
+            .iter()
+            .find(|w| w.hwnd == desk.hwnd)
+            .map(|w| w.w)
+            .unwrap_or(srect.2)
+            .max(srect.2);
+        let col_x = work.0 + work.2 - col_w;
+        let drect = (work.0, work.1, work.2 - col_w, work.3);
+        let srect = (col_x, work.1, col_w, work.3);
+        unsafe {
+            place(to_hwnd(deck.hwnd), drect);
+            place(to_hwnd(desk.hwnd), srect);
+        }
+        let now = read_windows(cfg);
+        let mut out = build(cfg, &now);
+        if !matches!(out.state, PaneState::Beside) {
+            out.message = format!(
+                "Could not tile Freebuff Desktop beside BuffDeck. {}",
+                out.message
+            );
+        }
+        out
+    }
+
+    fn show_now() -> PaneStatus {
+        let cfg = PaneConfig::from_env();
+        let wins = read_windows(&cfg);
+        let st = build(&cfg, &wins);
+        match st.state {
+            PaneState::NoDeck => {
+                let mut out = st;
+                out.message = "BuffDeck window not found; start BuffDeck first.".into();
+                return out;
+            }
+            PaneState::Closed => {
+                if !cfg.app.is_file() {
+                    let mut out = st;
+                    out.message = format!(
+                        "Freebuff Desktop app not found at {}. Set BUFFDECK_FREEBUFF_APP to its path.",
+                        cfg.app.display()
+                    );
+                    return out;
+                }
+                if let Err(e) = launch(&cfg.app) {
+                    let mut out = st;
+                    out.message = e;
+                    return out;
+                }
+                let (w, found, waited) = wait_for_desktop(&cfg);
+                if !found {
+                    let mut out = build(&cfg, &w);
+                    out.message = format!(
+                        "Freebuff Desktop is starting (waited {waited} ms); press toggle or show again in a few seconds"
+                    );
+                    return out;
+                }
+                return arrange_beside(&cfg, &w);
+            }
+            _ => {}
+        }
+        arrange_beside(&cfg, &wins)
+    }
+
+    fn stash_now() -> PaneStatus {
+        let cfg = PaneConfig::from_env();
+        let wins = read_windows(&cfg);
+        let st = build(&cfg, &wins);
+        match st.state {
+            PaneState::NoDeck => {
+                let mut out = st;
+                out.message = "BuffDeck window not found; nothing to tuck beside.".into();
+                out
+            }
+            PaneState::Closed => {
+                let mut out = st;
+                out.message = "Freebuff Desktop is not running; nothing to stash.".into();
+                out
+            }
+            PaneState::Stashed => {
+                let mut out = st;
+                out.message = "Freebuff Desktop is stashed (hidden).".into();
+                out
+            }
+            _ => {
+                // The app can own more than one top-level window; hide them all
+                // so the pane is fully stashed.
+                for desk in wins.iter().filter(|w| w.kind == Kind::Desktop) {
+                    unsafe {
+                        ShowWindow(to_hwnd(desk.hwnd), SW_HIDE);
+                    }
+                }
+                let now = read_windows(&cfg);
+                let mut out = build(&cfg, &now);
+                if out.state == PaneState::Stashed {
+                    out.message = "Freebuff Desktop is stashed (hidden).".into();
+                }
+                out
+            }
+        }
+    }
+
+    fn toggle_now() -> PaneStatus {
+        let cfg = PaneConfig::from_env();
+        let wins = read_windows(&cfg);
+        let st = build(&cfg, &wins);
+        match st.state {
+            PaneState::Beside | PaneState::Separate => stash_now(),
+            PaneState::Stashed | PaneState::Closed => show_now(),
+            PaneState::NoDeck => {
+                let mut out = st;
+                out.message = "BuffDeck window not found; start BuffDeck first.".into();
+                out
+            }
+            PaneState::Unavailable => st,
+        }
+    }
+
+    fn open_desk(cwd: Option<&Path>, second: bool) -> PaneStatus {
+        let _ = cwd; // no desk terminal on Windows
+        let cfg = PaneConfig::from_env();
+        let wins = read_windows(&cfg);
+        let Some(deck) = wins.iter().find(|w| w.kind == Kind::Deck).cloned() else {
+            let mut out = build(&cfg, &wins);
+            out.message = "BuffDeck window not found; start BuffDeck first.".into();
+            return out;
+        };
+        let mut wins = wins;
+        if !wins.iter().any(|w| w.kind == Kind::Desktop) {
+            if !cfg.app.is_file() {
+                let mut out = build(&cfg, &wins);
+                out.message = format!(
+                    "Freebuff Desktop app not found at {}. Set BUFFDECK_FREEBUFF_APP to its path.",
+                    cfg.app.display()
+                );
+                return out;
+            }
+            if let Err(e) = launch(&cfg.app) {
+                let mut out = build(&cfg, &wins);
+                out.message = e;
+                return out;
+            }
+            let (w, found, waited) = wait_for_desktop(&cfg);
+            wins = w;
+            if !found {
+                let mut out = build(&cfg, &wins);
+                out.message = format!(
+                    "Freebuff Desktop is starting (waited {waited} ms); press desk again in a few seconds"
+                );
+                return out;
+            }
+        }
+        let mut extra_note = String::new();
+        if second && desk_windows(&wins).len() < MAX_DESK_DESKTOPS {
+            if !cfg.app.is_file() {
+                let mut out = build(&cfg, &wins);
+                out.message = format!(
+                    "Freebuff Desktop app not found at {}. Set BUFFDECK_FREEBUFF_APP to its path.",
+                    cfg.app.display()
+                );
+                return out;
+            }
+            let before: Vec<isize> = wins
+                .iter()
+                .filter(|w| w.kind == Kind::Desktop)
+                .map(|w| w.hwnd)
+                .collect();
+            if let Err(e) = launch_second(&cfg.app) {
+                let mut out = build(&cfg, &wins);
+                out.message = e;
+                return out;
+            }
+            // A fresh profile can be slow on its first start; give it 45 s.
+            let (w, found, waited) = wait_for_new_desktop(&cfg, &before, cfg.launch_wait_ms.max(45_000));
+            wins = w;
+            if !found {
+                let mut out = build(&cfg, &wins);
+                out.message = format!(
+                    "A second Freebuff Desktop window did not open (waited {waited} ms). The opt-in second window uses its own profile folder {}; sign in there if it asks, then run desk2 again.",
+                    second_desktop_dir().display()
+                );
+                return out;
+            }
+            extra_note = format!(
+                " Second Freebuff Desktop is opt-in and uses its own profile ({}).",
+                second_desktop_dir().display()
+            );
+        }
+        let all_desks = desk_windows(&wins);
+        let more = all_desks.len() > MAX_DESK_DESKTOPS;
+        let desks: Vec<W> = all_desks.into_iter().take(MAX_DESK_DESKTOPS).collect();
+        let work = unsafe { work_area(to_hwnd(deck.hwnd)) };
+        let (_, srects) = desk_panes(work, desks.len());
+        // Place the desktops first: Electron enforces a minimum window width, so
+        // the right column may be wider than 36%. Shrink the deck to make room.
+        unsafe {
+            for (d, r) in desks.iter().zip(srects.iter()) {
+                place(to_hwnd(d.hwnd), *r);
+            }
+        }
+        let mid = read_windows(&cfg);
+        let col_w = desks
+            .iter()
+            .filter_map(|d| mid.iter().find(|w| w.hwnd == d.hwnd).map(|w| w.w))
+            .max()
+            .unwrap_or(srects[0].2)
+            .max(srects[0].2);
+        let col_x = work.0 + work.2 - col_w;
+        let drect = (work.0, work.1, work.2 - col_w, work.3);
+        let n = desks.len() as i32;
+        let srects: Vec<(i32, i32, i32, i32)> = (0..n)
+            .map(|i| {
+                let top = work.1 + work.3 * i / n;
+                let bottom = work.1 + work.3 * (i + 1) / n;
+                (col_x, top, col_w, bottom - top)
+            })
+            .collect();
+        unsafe {
+            place(to_hwnd(deck.hwnd), drect);
+            for (d, r) in desks.iter().zip(srects.iter()) {
+                place(to_hwnd(d.hwnd), *r);
+            }
+        }
+        let now = read_windows(&cfg);
+        let mut out = build(&cfg, &now);
+        let placed_ok = desks.iter().zip(srects.iter()).all(|(d, r)| {
+            now.iter().any(|w| {
+                w.hwnd == d.hwnd
+                    && w.visible
+                    && !w.minimized
+                    && near((w.x, w.y, w.w, w.h), *r)
+            })
+        });
+        let stack = if desks.len() > 1 {
+            "Freebuff Desktop 1 (top), Freebuff Desktop 2 (bottom)"
+        } else {
+            "Freebuff Desktop"
+        };
+        let mut msg = format!("Desk open: BuffDeck 64% left; right column 36%: {stack}.");
+        if !placed_ok {
+            msg.push_str(" Layout is partial.");
+        }
+        if more {
+            msg.push_str(" Only 2 of the running Freebuff Desktop processes were placed.");
+        }
+        msg.push_str(&extra_note);
+        msg.push_str(" The desk terminal is not available on Windows.");
+        out.message = msg;
+        out
+    }
+
+    pub(super) fn status() -> PaneStatus {
+        init_dpi();
+        let cfg = PaneConfig::from_env();
+        let wins = read_windows(&cfg);
+        build(&cfg, &wins)
+    }
+
+    pub(super) fn show() -> PaneStatus {
+        init_dpi();
+        show_now()
+    }
+
+    pub(super) fn stash() -> PaneStatus {
+        init_dpi();
+        stash_now()
+    }
+
+    pub(super) fn toggle() -> PaneStatus {
+        init_dpi();
+        toggle_now()
+    }
+
+    pub(super) fn open_desk_api(cwd: Option<&Path>) -> PaneStatus {
+        init_dpi();
+        open_desk(cwd, false)
+    }
+
+    pub(super) fn open_desk_second_api(cwd: Option<&Path>) -> PaneStatus {
+        init_dpi();
+        open_desk(cwd, true)
+    }
+
+    #[cfg(test)]
+    mod tests {
+        use super::*;
+
+        fn c() -> PaneConfig {
+            PaneConfig {
+                hyprctl: String::new(),
+                app: PathBuf::from(
+                    r"C:\Users\x\AppData\Local\Programs\@codebufffreebuff-desktop\Freebuff.exe",
+                ),
+                terminal: String::new(),
+                ratio: DEFAULT_RATIO,
+                launch_wait_ms: 0,
+                poll_ms: 1,
+            }
+        }
+
+        fn w(
+            kind: Kind,
+            hwnd: isize,
+            visible: bool,
+            minimized: bool,
+            r: (i32, i32, i32, i32),
+        ) -> W {
+            W {
+                hwnd,
+                pid: hwnd as u32,
+                kind,
+                title: String::from("Freebuff Desktop"),
+                visible,
+                minimized,
+                zoomed: false,
+                x: r.0,
+                y: r.1,
+                w: r.2,
+                h: r.3,
+            }
+        }
+
+        #[test]
+        fn win_kind_matches_desktop_and_deck() {
+            assert_eq!(
+                win_kind(r"C:\Apps\buffdeck.exe", Path::new("x")),
+                Some(Kind::Deck)
+            );
+            assert_eq!(
+                win_kind(
+                    r"c:\users\b1ndl\appdata\local\programs\@codebufffreebuff-desktop\Freebuff.exe",
+                    Path::new("x")
+                ),
+                Some(Kind::Desktop)
+            );
+            assert_eq!(
+                win_kind(
+                    r"C:\Users\x\custom\Freebuff.exe",
+                    Path::new(r"C:\Users\x\custom\Freebuff.exe")
+                ),
+                Some(Kind::Desktop)
+            );
+            assert_eq!(
+                win_kind(r"C:\Windows\System32\notepad.exe", Path::new("x")),
+                None
+            );
+            assert_eq!(
+                win_kind(
+                    r"C:\Users\x\.config\manicode\freebuff.exe",
+                    Path::new("x")
+                ),
+                None
+            );
+        }
+
+        #[test]
+        fn split_panes_uses_ratio() {
+            let (deck, desk) = split_panes((0, 0, 1920, 1040), DEFAULT_RATIO);
+            assert_eq!(deck, (0, 0, 1190, 1040));
+            assert_eq!(desk, (1190, 0, 730, 1040));
+            let (deck, desk) = split_panes((100, 50, 1000, 800), 1.0);
+            assert_eq!(deck, (100, 50, 500, 800));
+            assert_eq!(desk, (600, 50, 500, 800));
+        }
+
+        #[test]
+        fn desk_panes_stacks_desktops_in_right_column() {
+            let (deck, cols) = desk_panes((0, 0, 1920, 1080), 2);
+            assert_eq!(deck, (0, 0, 1229, 1080));
+            assert_eq!(cols, vec![(1229, 0, 691, 540), (1229, 540, 691, 540)]);
+            let (deck, cols) = desk_panes((0, 0, 1920, 1080), 1);
+            assert_eq!(deck, (0, 0, 1229, 1080));
+            assert_eq!(cols, vec![(1229, 0, 691, 1080)]);
+        }
+
+        #[test]
+        fn build_reports_states() {
+            let c = c();
+            let deck = w(Kind::Deck, 0x11, true, false, (0, 0, 1190, 1040));
+            let desk = w(Kind::Desktop, 0x22, true, false, (1190, 0, 730, 1040));
+            let st = build(&c, &[deck.clone(), desk.clone()]);
+            assert_eq!(st.state, PaneState::Beside);
+            assert!(st.desktop_on_deck_workspace);
+            assert_eq!(st.deck_addr.as_deref(), Some("0x11"));
+            assert_eq!(st.desktop_addr.as_deref(), Some("0x22"));
+            assert!(st.deck_share_pct.unwrap() > 61.0 && st.deck_share_pct.unwrap() < 63.0);
+            assert!(st.message.contains("62% / 38%"), "{}", st.message);
+
+            let moved = w(Kind::Desktop, 0x22, true, false, (100, 100, 900, 700));
+            let st = build(&c, &[deck.clone(), moved]);
+            assert_eq!(st.state, PaneState::Separate);
+
+            // A second Freebuff window that is not beside the deck must not
+            // hide the one that is (or short of that, must not be picked over it).
+            let other = w(Kind::Desktop, 0x33, true, false, (198, 75, 1456, 908));
+            let st = build(&c, &[other.clone(), deck.clone(), desk.clone()]);
+            assert_eq!(st.state, PaneState::Beside);
+            assert_eq!(st.desktop_addr.as_deref(), Some("0x22"));
+
+            let hidden = w(Kind::Desktop, 0x22, false, false, (1190, 0, 730, 1040));
+            let st = build(&c, &[deck.clone(), hidden]);
+            assert_eq!(st.state, PaneState::Stashed);
+
+            let min = w(Kind::Desktop, 0x22, true, true, (1190, 0, 730, 1040));
+            let st = build(&c, &[deck.clone(), min]);
+            assert_eq!(st.state, PaneState::Stashed);
+
+            let st = build(&c, &[deck]);
+            assert_eq!(st.state, PaneState::Closed);
+            assert!(!st.desktop_running);
+
+            let st = build(&c, &[desk]);
+            assert_eq!(st.state, PaneState::NoDeck);
+        }
+
+        #[test]
+        fn desk_windows_uses_one_window_per_process() {
+            let mut a = w(Kind::Desktop, 0x22, true, false, (0, 0, 736, 516));
+            a.pid = 10;
+            a.title = String::from("Freebuff: One free AI for everything");
+            let mut b = w(Kind::Desktop, 0x23, true, false, (0, 0, 1056, 516));
+            b.pid = 10;
+            let mut c = w(Kind::Desktop, 0x24, true, false, (0, 0, 736, 516));
+            c.pid = 20;
+            let mut hidden = w(Kind::Desktop, 0x25, false, false, (0, 0, 900, 700));
+            hidden.pid = 10;
+            let dw = desk_windows(&[a, hidden, b.clone(), c.clone()]);
+            assert_eq!(dw.len(), 2, "one window per Freebuff Desktop process");
+            assert!(dw.iter().any(|w| w.hwnd == b.hwnd), "larger visible window wins");
+            assert!(dw.iter().any(|w| w.hwnd == c.hwnd));
+            assert!(desk_windows(&[]).is_empty());
+        }
+    }
+}
+
 #[cfg(test)]
 mod tests {
     use super::*;
diff --git a/src/fleet.rs b/src/fleet.rs
index 1f95fb9..d354ffa 100644
--- a/src/fleet.rs
+++ b/src/fleet.rs
@@ -481,6 +481,7 @@ pub struct ShareInfo {
     pub port: u16,
 }
 
+#[cfg(unix)]
 fn bind_discovery_socket() -> Option<UdpSocket> {
     use std::os::fd::FromRawFd;
     if !crate::config::discovery_enabled() {
@@ -515,6 +516,26 @@ fn bind_discovery_socket() -> Option<UdpSocket> {
     }
 }
 
+/// Windows: bind the discovery port with SO_REUSEADDR so several instances on
+/// the same PC can listen (the same trick as SO_REUSEPORT on Linux).
+#[cfg(not(unix))]
+fn bind_discovery_socket() -> Option<UdpSocket> {
+    if !crate::config::discovery_enabled() {
+        return None;
+    }
+    let port = crate::config::discovery_port();
+    let socket = socket2::Socket::new(
+        socket2::Domain::IPV4,
+        socket2::Type::DGRAM,
+        Some(socket2::Protocol::UDP),
+    )
+    .ok()?;
+    let _ = socket.set_reuse_address(true);
+    let addr = std::net::SocketAddr::from((Ipv4Addr::UNSPECIFIED, port));
+    socket.bind(&addr.into()).ok()?;
+    Some(socket.into())
+}
+
 fn subnet_broadcast(ip: Ipv4Addr) -> Ipv4Addr {
     let o = ip.octets();
     Ipv4Addr::new(o[0], o[1], o[2], 255)
diff --git a/src/history.rs b/src/history.rs
index 3bf5c63..bde49f5 100644
--- a/src/history.rs
+++ b/src/history.rs
@@ -1156,18 +1156,12 @@ pub fn stop_external_cli(pid: u32) -> bool {
     if pid <= 1 || pid == std::process::id() || !pid_is_freebuff_cli(pid) {
         return false;
     }
-    // SAFETY: plain libc signal call; pid was checked as a Freebuff CLI above.
-    unsafe {
-        libc::kill(pid as i32, libc::SIGTERM);
-    }
+    crate::platform::terminate_pid(pid);
     if wait_pid_gone(pid, 1_200) {
         return true;
     }
     if pid_is_freebuff_cli(pid) {
-        // SAFETY: plain libc signal call; pid is still a Freebuff CLI.
-        unsafe {
-            libc::kill(pid as i32, libc::SIGKILL);
-        }
+        crate::platform::kill_pid(pid);
     }
     wait_pid_gone(pid, 800)
 }
@@ -1880,6 +1874,7 @@ mod tests {
         let _ = fs::remove_dir_all(&base);
     }
 
+    #[cfg(unix)]
     #[test]
     fn stop_external_cli_stops_a_freebuff_process_only() {
         use std::process::{Command, Stdio};
diff --git a/src/instance.rs b/src/instance.rs
index 08d1c81..f2aada6 100644
--- a/src/instance.rs
+++ b/src/instance.rs
@@ -34,6 +34,7 @@ impl Drop for InstanceLock {
 }
 
 /// State (field 3) and start time (field 22) of `pid` from `/proc/<pid>/stat`.
+#[cfg(not(windows))]
 fn proc_stat(pid: u32) -> Option<(char, u64)> {
     let text = fs::read_to_string(format!("/proc/{}/stat", pid)).ok()?;
     // The command name can contain spaces and ')': split after the last ')'.
@@ -45,6 +46,35 @@ fn proc_stat(pid: u32) -> Option<(char, u64)> {
     Some((state, ticks))
 }
 
+/// Windows: true when `pid` exists and has not exited.
+#[cfg(windows)]
+fn win_pid_running(pid: u32) -> bool {
+    use windows_sys::Win32::Foundation::{CloseHandle, STILL_ACTIVE};
+    use windows_sys::Win32::System::Threading::{
+        GetExitCodeProcess, OpenProcess, PROCESS_QUERY_LIMITED_INFORMATION,
+    };
+    unsafe {
+        let h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
+        if h.is_null() {
+            return false;
+        }
+        let mut code: u32 = 0;
+        let ok = GetExitCodeProcess(h, &mut code);
+        CloseHandle(h);
+        ok != 0 && code == STILL_ACTIVE as u32
+    }
+}
+
+/// Windows stand-in for `proc_stat`: a live process looks like ('R', 0).
+#[cfg(windows)]
+fn proc_stat(pid: u32) -> Option<(char, u64)> {
+    if win_pid_running(pid) {
+        Some(('R', 0))
+    } else {
+        None
+    }
+}
+
 /// True when `pid` exists and is not a zombie or dead process.
 pub fn pid_running(pid: u32) -> bool {
     matches!(proc_stat(pid), Some((state, _)) if state != 'Z' && state != 'X')
diff --git a/src/login.rs b/src/login.rs
index d8e25d5..f75a639 100644
--- a/src/login.rs
+++ b/src/login.rs
@@ -369,31 +369,44 @@ pub fn open_url_candidates(url: &str, custom_bin: Option<&str>) -> Vec<(String,
         seen.push(bin.clone());
         out.push((bin, args));
     };
-    push("xdg-open".into(), vec![url.to_string()]);
-    push("gio".into(), vec!["open".into(), url.to_string()]);
-    if let Ok(browser) = std::env::var("BROWSER") {
-        for entry in browser.split(':') {
-            let mut parts = entry.split_whitespace();
-            if let Some(bin) = parts.next() {
-                let mut args: Vec<String> = parts.map(str::to_string).collect();
-                args.push(url.to_string());
-                push(bin.to_string(), args);
+    #[cfg(windows)]
+    {
+        // `start` returns at once and hands the URL to the default browser.
+        // The empty title argument is required so a quoted URL is not taken as a title.
+        push(
+            "cmd".into(),
+            vec!["/C".into(), "start".into(), "".into(), url.to_string()],
+        );
+        push("rundll32".into(), vec!["url.dll,FileProtocolHandler".into(), url.to_string()]);
+    }
+    #[cfg(not(windows))]
+    {
+        push("xdg-open".into(), vec![url.to_string()]);
+        push("gio".into(), vec!["open".into(), url.to_string()]);
+        if let Ok(browser) = std::env::var("BROWSER") {
+            for entry in browser.split(':') {
+                let mut parts = entry.split_whitespace();
+                if let Some(bin) = parts.next() {
+                    let mut args: Vec<String> = parts.map(str::to_string).collect();
+                    args.push(url.to_string());
+                    push(bin.to_string(), args);
+                }
             }
         }
-    }
-    for bin in [
-        "sensible-browser",
-        "x-www-browser",
-        "google-chrome",
-        "chromium",
-        "chromium-browser",
-        "firefox",
-        "brave-browser",
-        "microsoft-edge",
-        "vivaldi",
-        "opera",
-    ] {
-        push(bin.into(), vec![url.to_string()]);
+        for bin in [
+            "sensible-browser",
+            "x-www-browser",
+            "google-chrome",
+            "chromium",
+            "chromium-browser",
+            "firefox",
+            "brave-browser",
+            "microsoft-edge",
+            "vivaldi",
+            "opera",
+        ] {
+            push(bin.into(), vec![url.to_string()]);
+        }
     }
     out
 }
@@ -710,6 +723,7 @@ mod tests {
         }
     }
 
+    #[cfg(not(windows))]
     #[test]
     fn open_url_candidates_chain_and_custom_override() {
         let (bin, args) = open_url_spec("https://x.test/a", Some("/tmp/fake-open"));
@@ -734,4 +748,24 @@ mod tests {
         );
         assert!(!spawn_open_url("file:///etc/passwd"));
     }
+
+    #[cfg(windows)]
+    #[test]
+    fn open_url_candidates_windows_uses_cmd_start() {
+        let (bin, args) = open_url_spec("https://x.test/a", None);
+        assert_eq!(bin, "cmd");
+        assert_eq!(
+            args,
+            vec![
+                "/C".to_string(),
+                "start".to_string(),
+                "".to_string(),
+                "https://x.test/a".to_string()
+            ]
+        );
+        let custom = open_url_candidates("https://x.test/a", Some("C:/fake-open.exe"));
+        assert_eq!(custom.len(), 1);
+        assert_eq!(custom[0].0, "C:/fake-open.exe");
+        assert!(!spawn_open_url("file:///C:/Windows/System32/drivers/etc/hosts"));
+    }
 }
diff --git a/src/main.rs b/src/main.rs
index 981e377..221e336 100644
--- a/src/main.rs
+++ b/src/main.rs
@@ -29,6 +29,7 @@ mod notify;
 mod onboarding;
 mod panel;
 mod peers;
+mod platform;
 mod project;
 mod prompts;
 mod pty_session;
diff --git a/src/notify.rs b/src/notify.rs
index d4dae12..f9f6621 100644
--- a/src/notify.rs
+++ b/src/notify.rs
@@ -237,9 +237,10 @@ fn now_ms() -> i64 {
 #[cfg(test)]
 mod tests {
     use super::*;
+    #[cfg(unix)]
     use std::fs;
-    use std::os::unix::fs::PermissionsExt;
     use std::sync::Mutex;
+    #[cfg(unix)]
     use std::time::{Duration, Instant};
 
     static ENV_LOCK: Mutex<()> = Mutex::new(());
@@ -312,6 +313,7 @@ mod tests {
         assert!(!should_notify(true, false));
     }
 
+    #[cfg(unix)]
     #[test]
     fn notify_runs_fake_command_once() {
         let _guard = ENV_LOCK.lock().unwrap_or_else(|e| e.into_inner());
@@ -329,7 +331,7 @@ mod tests {
             "#!/bin/sh\nprintf '%s|%s\\n' \"$1\" \"$2\" >> \"$BD_NOTIFY_RECORD\"\n",
         )
         .unwrap();
-        fs::set_permissions(&script, fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(&script);
 
         let old_cmd = std::env::var_os("BUFFDECK_NOTIFY_CMD");
         let old_rec = std::env::var_os("BD_NOTIFY_RECORD");
diff --git a/src/peers.rs b/src/peers.rs
index 593b813..e971a61 100644
--- a/src/peers.rs
+++ b/src/peers.rs
@@ -9,7 +9,6 @@ use serde::{Deserialize, Serialize};
 use std::collections::HashMap;
 use std::fs;
 use std::io::{Read, Write};
-use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};
 use std::path::{Path, PathBuf};
 
 // ------------------------------------------------------------------ SHA-256
@@ -441,15 +440,10 @@ pub fn save_peers_to(path: &Path, peers: &[Peer]) -> Result<(), String> {
     .map_err(|e| e.to_string())?;
     let tmp = path.with_extension(format!("json.tmp.{}", std::process::id()));
     let write = || -> std::io::Result<()> {
-        let mut f = fs::OpenOptions::new()
-            .write(true)
-            .create(true)
-            .truncate(true)
-            .mode(0o600)
-            .open(&tmp)?;
+        let mut f = crate::platform::create_private(&tmp)?;
         f.write_all(body.as_bytes())?;
         f.sync_all()?;
-        fs::set_permissions(&tmp, fs::Permissions::from_mode(0o600))?;
+        crate::platform::set_private(&tmp);
         fs::rename(&tmp, path)?;
         Ok(())
     };
@@ -857,8 +851,12 @@ mod tests {
             },
         ];
         save_peers_to(&path, &peers).unwrap();
-        let mode = fs::metadata(&path).unwrap().permissions().mode() & 0o777;
-        assert_eq!(mode, 0o600, "peers.json must be private");
+        #[cfg(unix)]
+        {
+            use std::os::unix::fs::PermissionsExt;
+            let mode = fs::metadata(&path).unwrap().permissions().mode() & 0o777;
+            assert_eq!(mode, 0o600, "peers.json must be private");
+        }
         let loaded = load_peers_from(&path);
         assert_eq!(loaded, peers);
         // No temp files left behind.
diff --git a/src/platform.rs b/src/platform.rs
new file mode 100644
index 0000000..2557ce7
--- /dev/null
+++ b/src/platform.rs
@@ -0,0 +1,90 @@
+//! Small OS helpers so BuffDeck builds and runs on Linux and Windows.
+
+use std::fs;
+use std::path::Path;
+
+/// Mark a file as executable (0755 on Unix). No-op on Windows.
+pub fn make_executable(path: &Path) {
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::PermissionsExt;
+        let _ = fs::set_permissions(path, fs::Permissions::from_mode(0o755));
+    }
+    #[cfg(not(unix))]
+    {
+        let _ = path;
+    }
+}
+
+/// Restrict a file to its owner (0600 on Unix). No-op on Windows.
+pub fn set_private(path: &Path) {
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::PermissionsExt;
+        let _ = fs::set_permissions(path, fs::Permissions::from_mode(0o600));
+    }
+    #[cfg(not(unix))]
+    {
+        let _ = path;
+    }
+}
+
+/// Create a private file (0600 on Unix) for writing, truncated.
+pub fn create_private(path: &Path) -> std::io::Result<fs::File> {
+    let mut opts = fs::OpenOptions::new();
+    opts.write(true).create(true).truncate(true);
+    #[cfg(unix)]
+    {
+        use std::os::unix::fs::OpenOptionsExt;
+        opts.mode(0o600);
+    }
+    opts.open(path)
+}
+
+/// Ask a process to stop (SIGTERM on Unix). No-op on Windows.
+pub fn terminate_pid(pid: u32) {
+    #[cfg(unix)]
+    unsafe {
+        libc::kill(pid as i32, libc::SIGTERM);
+    }
+    #[cfg(not(unix))]
+    {
+        let _ = pid;
+    }
+}
+
+/// Strip the Windows extended-length prefix (`\\?\`) that `fs::canonicalize` adds.
+/// Node CLIs and `cmd.exe` do not accept `\\?\C:\...` as a working directory.
+pub fn strip_win_prefix_str(text: &str) -> String {
+    #[cfg(windows)]
+    {
+        if let Some(rest) = text.strip_prefix(r"\\?\UNC\") {
+            return format!(r"\\{}", rest);
+        }
+        if let Some(rest) = text.strip_prefix(r"\\?\") {
+            return rest.to_string();
+        }
+    }
+    text.to_string()
+}
+
+/// [`strip_win_prefix_str`] for a path.
+pub fn strip_win_prefix(path: std::path::PathBuf) -> std::path::PathBuf {
+    std::path::PathBuf::from(strip_win_prefix_str(&path.to_string_lossy()))
+}
+
+/// Force-kill a process (SIGKILL on Unix, `taskkill /F /T` on Windows).
+pub fn kill_pid(pid: u32) {
+    #[cfg(unix)]
+    unsafe {
+        libc::kill(pid as i32, libc::SIGKILL);
+    }
+    #[cfg(windows)]
+    {
+        let _ = std::process::Command::new("taskkill")
+            .args(["/F", "/PID", &pid.to_string(), "/T"])
+            .stdout(std::process::Stdio::null())
+            .stderr(std::process::Stdio::null())
+            .status();
+    }
+}
diff --git a/src/project.rs b/src/project.rs
index 5638c24..fe94020 100644
--- a/src/project.rs
+++ b/src/project.rs
@@ -947,6 +947,7 @@ fn lan_peer_status_with(bin: &Path) -> Result<LanPeer, String> {
 }
 
 /// One `file://` URI per line for `wl-copy --type text/uri-list`.
+#[cfg(not(windows))]
 pub fn uri_list_for(path: &Path) -> Result<String, String> {
     let abs = if path.is_absolute() {
         path.to_path_buf()
@@ -971,21 +972,48 @@ pub fn uri_list_for(path: &Path) -> Result<String, String> {
     Ok(format!("file://{}\n", enc))
 }
 
+/// Windows: `file:///C:/Users/...` with forward slashes and `:` kept for the drive.
+#[cfg(windows)]
+pub fn uri_list_for(path: &Path) -> Result<String, String> {
+    let abs = if path.is_absolute() {
+        path.to_path_buf()
+    } else {
+        std::env::current_dir()
+            .map_err(|e| format!("Cannot read current directory: {e}"))?
+            .join(path)
+    };
+    let abs = fs::canonicalize(&abs).unwrap_or(abs);
+    if !abs.is_absolute() {
+        return Err("Path must be absolute.".to_string());
+    }
+    let mut text = abs.to_string_lossy().into_owned();
+    if let Some(rest) = text.strip_prefix(r"\\?\UNC\") {
+        text = format!(r"\\{}", rest);
+    } else if let Some(rest) = text.strip_prefix(r"\\?\") {
+        text = rest.to_string();
+    }
+    let text = text.replace('\\', "/");
+    let mut enc = String::from("file:///");
+    for b in text.trim_start_matches('/').as_bytes() {
+        if b.is_ascii_alphanumeric() || matches!(*b, b'-' | b'.' | b'_' | b'~' | b'/' | b':') {
+            enc.push(*b as char);
+        } else {
+            enc.push_str(&format!("%{:02X}", b));
+        }
+    }
+    Ok(format!("{}\n", enc))
+}
+
 fn expand_tilde(raw: &str) -> Result<PathBuf, String> {
     let raw = raw.trim();
     if raw.is_empty() {
         return Err("path is required".to_string());
     }
     if raw == "~" {
-        return std::env::var_os("HOME")
-            .map(PathBuf::from)
-            .ok_or_else(|| "HOME is not set.".to_string());
+        return Ok(crate::config::home_dir());
     }
     if let Some(rest) = raw.strip_prefix("~/") {
-        let home = std::env::var_os("HOME")
-            .map(PathBuf::from)
-            .ok_or_else(|| "HOME is not set.".to_string())?;
-        return Ok(home.join(rest));
+        return Ok(crate::config::home_dir().join(rest));
     }
     Ok(PathBuf::from(raw))
 }
@@ -1335,10 +1363,10 @@ mod tests {
         let _ = fs::remove_dir_all(&root);
     }
 
+    #[cfg(unix)]
     fn write_script(path: &Path, body: &str) {
-        use std::os::unix::fs::PermissionsExt;
         fs::write(path, body).unwrap();
-        fs::set_permissions(path, fs::Permissions::from_mode(0o755)).unwrap();
+        crate::platform::make_executable(path);
     }
 
     #[test]
@@ -1452,6 +1480,7 @@ mod tests {
         let _ = fs::remove_dir_all(&root);
     }
 
+    #[cfg(unix)]
     #[test]
     fn projmap_bin_and_running_helpers() {
         let root = temp_root("projmap");
@@ -1524,6 +1553,7 @@ mod tests {
         assert!(parse_lan_status("not json").is_err());
     }
 
+    #[cfg(unix)]
     #[test]
     fn send_to_pc_puts_uri_list_on_shared_clipboard() {
         let root = temp_root("send");
diff --git a/src/pty_session.rs b/src/pty_session.rs
index 26375fc..6a72d63 100644
--- a/src/pty_session.rs
+++ b/src/pty_session.rs
@@ -332,7 +332,7 @@ impl PtySession {
             cmd.arg("--continue");
             cmd.arg(chat);
         }
-        cmd.cwd(cwd);
+        cmd.cwd(crate::platform::strip_win_prefix_str(cwd));
         cmd.env("TERM", "xterm-256color");
         cmd.env("COLORTERM", "truecolor");
         cmd.env("TERM_PROGRAM", "BuffDeck");
@@ -345,10 +345,11 @@ impl PtySession {
         cmd.env("BUFFDECK_HOME", bd_home.to_string_lossy().to_string());
         let helper_dir = bd_home.join("bin");
         let old_path = std::env::var("PATH").unwrap_or_default();
+        let sep = if cfg!(windows) { ';' } else { ':' };
         let new_path = if old_path.is_empty() {
             helper_dir.to_string_lossy().to_string()
         } else {
-            format!("{}:{}", helper_dir.to_string_lossy(), old_path)
+            format!("{}{}{}", helper_dir.to_string_lossy(), sep, old_path)
         };
         cmd.env("PATH", new_path);
         if let Some(parent) = config_dir.parent() {
@@ -411,10 +412,28 @@ impl PtySession {
         thread::spawn(move || {
             let mut reader = reader;
             let mut buf = [0u8; 16384];
+            // Windows ConPTY (portable-pty 0.9 sets PSEUDOCONSOLE_INHERIT_CURSOR) asks the
+            // terminal for the cursor position with ESC[6n at startup and sends no output
+            // until it gets a reply. Answer like a real terminal. Keep the last 3 bytes
+            // so a query split across reads is still seen.
+            let mut tail: Vec<u8> = Vec::new();
             loop {
                 match reader.read(&mut buf) {
                     Ok(0) => break,
                     Ok(n) => {
+                        #[cfg(windows)]
+                        {
+                            let mut scan = Vec::with_capacity(tail.len() + n);
+                            scan.extend_from_slice(&tail);
+                            scan.extend_from_slice(&buf[..n]);
+                            if scan.windows(4).any(|w| w == b"\x1b[6n") {
+                                if let Ok(mut w) = s_reader.writer.lock() {
+                                    let _ = w.write_all(b"\x1b[1;1R");
+                                    let _ = w.flush();
+                                }
+                            }
+                            tail = scan[scan.len().saturating_sub(3)..].to_vec();
+                        }
                         if let Ok(mut parser) = s_reader.parser.lock() {
                             parser.process(&buf[..n]);
                         }
@@ -527,15 +546,13 @@ impl PtySession {
             let _ = k.kill();
         }
         if let Some(pid) = self.pid {
-            unsafe {
-                libc::kill(pid as i32, libc::SIGTERM);
-            }
+            crate::platform::terminate_pid(pid);
         }
         self.alive.store(false, Ordering::Relaxed);
     }
 
-    /// Force-kill the child process (SIGKILL) when a normal `terminate` did not
-    /// stop it. Used by the shutdown path to leave no CLI process behind.
+    /// Force-kill the child process when a normal `terminate` did not stop it.
+    /// Used by the shutdown path to leave no CLI process behind.
     pub fn force_kill(&self) {
         if let Ok(mut killer) = self.killer.lock()
             && let Some(k) = killer.as_mut()
@@ -543,9 +560,7 @@ impl PtySession {
             let _ = k.kill();
         }
         if let Some(pid) = self.pid {
-            unsafe {
-                libc::kill(pid as i32, libc::SIGKILL);
-            }
+            crate::platform::kill_pid(pid);
         }
         self.alive.store(false, Ordering::Relaxed);
     }
@@ -793,7 +808,172 @@ pub fn encode_key(
     }
 }
 
-#[cfg(test)]
+// The tests spawn `/bin/sh` and drive it with POSIX shell commands.
+/// Live probe for the Windows login screen: `cargo test probe_login_screen_on_windows -- --ignored --nocapture`.
+/// Spawns the real CLI in a fresh profile, prints the screen and what the login matcher sees.
+#[cfg(all(test, windows))]
+mod win_probe {
+    use super::*;
+
+    #[test]
+    #[ignore]
+    fn probe_login_screen_on_windows() {
+        let cli = crate::config::cli_bin();
+        let wasm = crate::config::home_dir().join(r".config\manicode\tree-sitter.wasm");
+        let dir = std::env::temp_dir().join("bd-login-probe");
+        let _ = std::fs::remove_dir_all(&dir);
+        let s = PtySession::spawn(
+            &cli,
+            &dir,
+            &crate::config::default_cwd(),
+            None,
+            40,
+            120,
+            Some(&wasm),
+            4,
+            4,
+        )
+        .expect("spawn freebuff");
+        for step in 0..3 {
+            std::thread::sleep(std::time::Duration::from_secs(5));
+            let snap = s.snapshot(false);
+            let text = snap.text.clone();
+            let info = crate::login::login_info(&text);
+            eprintln!(
+                "=== step {step} bytes={} alive={} exit={:?} ===",
+                s.bytes_since(),
+                s.alive(),
+                s.exit_code()
+            );
+            eprintln!("{text}");
+            eprintln!(
+                "=== info on_login={} needs_enter={} waiting={} error={} url={:?} prompt={} ===",
+                info.on_login,
+                info.needs_enter,
+                info.waiting,
+                info.error,
+                info.url.as_deref().map(|u| &u[..u.len().min(70)]),
+                crate::login::login_prompt(&text)
+            );
+            if step == 1 {
+                eprintln!("--- sending Enter after step 1 ---");
+                s.write_bytes(b"\r");
+            }
+        }
+        s.terminate();
+    }
+
+    fn raw_probe(label: &str, program: &str, args: &[&str], envs: &[(&str, &str)], secs: u64) {
+        let pty = native_pty_system();
+        let pair = pty
+            .openpty(PtySize {
+                rows: 40,
+                cols: 120,
+                pixel_width: 0,
+                pixel_height: 0,
+            })
+            .unwrap();
+        let mut cmd = CommandBuilder::new(program);
+        for a in args {
+            cmd.arg(a);
+        }
+        for (k, v) in envs {
+            cmd.env(k, v);
+        }
+        let mut child = match pair.slave.spawn_command(cmd) {
+            Ok(c) => c,
+            Err(e) => {
+                eprintln!("[{label}] spawn failed: {e}");
+                return;
+            }
+        };
+        drop(pair.slave);
+        let mut reader = pair.master.try_clone_reader().unwrap();
+        let mut writer = pair.master.take_writer().unwrap();
+        let (tx, rx) = std::sync::mpsc::channel::<Vec<u8>>();
+        let label_owned = label.to_string();
+        std::thread::spawn(move || {
+            let mut buf = [0u8; 4096];
+            loop {
+                match reader.read(&mut buf) {
+                    Ok(0) => {
+                        eprintln!("[{label_owned}] reader EOF");
+                        break;
+                    }
+                    Ok(n) => {
+                        if buf[..n].windows(4).any(|w| w == b"\x1b[6n") {
+                            let _ = writer.write_all(b"\x1b[1;1R");
+                            let _ = writer.flush();
+                        }
+                        let _ = tx.send(buf[..n].to_vec());
+                    }
+                    Err(e) => {
+                        eprintln!("[{label_owned}] reader error: {e:?}");
+                        break;
+                    }
+                }
+            }
+        });
+        let deadline = std::time::Instant::now() + Duration::from_secs(secs);
+        let mut all: Vec<u8> = Vec::new();
+        let mut exited = false;
+        while std::time::Instant::now() < deadline {
+            if let Ok(v) = rx.recv_timeout(Duration::from_millis(150)) {
+                all.extend_from_slice(&v);
+            }
+            if !exited && let Ok(Some(st)) = child.try_wait() {
+                eprintln!("[{label}] exited: {st:?}");
+                exited = true;
+            }
+        }
+        eprintln!(
+            "[{label}] raw bytes={} head={:?}",
+            all.len(),
+            String::from_utf8_lossy(&all[..all.len().min(400)])
+        );
+        let _ = child.kill();
+    }
+
+    #[test]
+    #[ignore]
+    fn probe_raw_reads_on_windows() {
+        raw_probe(
+            "cmd-echo",
+            r"C:\Windows\System32\cmd.exe",
+            &["/C", "echo hello-from-conpty & ping -n 2 127.0.0.1 >nul"],
+            &[],
+            4,
+        );
+        let cli = crate::config::cli_bin();
+        let dir = std::env::temp_dir().join("bd-raw-probe");
+        let _ = std::fs::remove_dir_all(&dir);
+        let _ = std::fs::create_dir_all(&dir);
+        let dir_s = dir.to_string_lossy().to_string();
+        raw_probe(
+            "freebuff-plain",
+            &cli.to_string_lossy(),
+            &[],
+            &[
+                ("TERM", "xterm-256color"),
+                ("COLORTERM", "truecolor"),
+                ("FREEBUFF_CONFIG_DIR", &dir_s),
+            ],
+            10,
+        );
+        raw_probe(
+            "freebuff-login",
+            &cli.to_string_lossy(),
+            &["login"],
+            &[
+                ("TERM", "xterm-256color"),
+                ("FREEBUFF_CONFIG_DIR", &dir_s),
+            ],
+            8,
+        );
+    }
+}
+
+#[cfg(all(test, unix))]
 mod tests {
     use super::*;
     use std::time::Instant;
diff --git a/src/views_deck.rs b/src/views_deck.rs
index 53270f7..c2d1532 100644
--- a/src/views_deck.rs
+++ b/src/views_deck.rs
@@ -258,6 +258,8 @@ impl AppView {
         for account in 0..MAX_PROFILES {
             let view_tab = self.account_focus_tab(account);
             let profile = self.profiles[account].clone();
+            let on = self.settings.account_on(account);
+            let locked = self.settings.account_locked(account);
             let has_session = account_tabs(account).any(|t| self.sessions[t].is_some());
             let extra_live = account_tabs(account)
                 .skip(1)
@@ -280,7 +282,11 @@ impl AppView {
             let live_alive = live.map(|l| l.session.alive()).unwrap_or(false);
             let active = tab_account(self.active_tab_idx()) == account;
             let accent = accent_for_slot(account);
-            let status_color = if !has_session {
+            let status_color = if !on {
+                p.faint
+            } else if locked {
+                p.amber
+            } else if !has_session {
                 p.faint
             } else if !alive {
                 p.rose
@@ -289,7 +295,12 @@ impl AppView {
             } else {
                 accent
             };
-            let sub_text = match live {
+            let sub_text = if !on {
+                "off · opt-in".to_string()
+            } else if locked {
+                "locked".to_string()
+            } else {
+                match live {
                 Some(_) if !live_alive => "ended · restart".to_string(),
                 Some(l) if working => {
                     format!("working · {}", fmt_elapsed((now - l.working_since).max(0)))
@@ -315,6 +326,7 @@ impl AppView {
                         "not logged in".to_string()
                     }
                 }
+                }
             };
 
             let mut tab = div()
@@ -329,17 +341,34 @@ impl AppView {
                 .items_center()
                 .gap_2()
                 .cursor_pointer()
-                .when(active, |el| {
+                .when(active && on, |el| {
                     el.bg(hx(p.panel)).border_1().border_color(hxa(accent, 0.6))
                 })
-                .when(!active, |el| {
+                .when(!active && on, |el| {
                     el.bg(hxa(p.panel, 0.45))
                         .border_1()
                         .border_color(hx(p.border))
                         .hover(|s| s.bg(hx(p.panel)))
                 })
+                .when(!on, |el| {
+                    el.bg(hxa(p.bg_deep, 0.6))
+                        .border_1()
+                        .border_color(hx(p.border))
+                })
+                .when(locked, |el| el.border_color(hxa(p.amber, 0.5)))
                 .on_click(cx.listener(move |this, _, window, cx| {
-                    this.select_account(account, window, cx);
+                    if !this.settings.account_on(account) {
+                        this.toast(
+                            format!(
+                                "Account {} is off (opt-in). Turn it on in CONFIG → CLI ACCOUNTS.",
+                                account + 1
+                            ),
+                            pal().amber,
+                        );
+                        cx.notify();
+                    } else {
+                        this.select_account(account, window, cx);
+                    }
                 }))
                 .child(dot(status_color, working))
                 .child(
@@ -353,7 +382,13 @@ impl AppView {
                             div()
                                 .font_weight(FontWeight::SEMIBOLD)
                                 .text_size(px(12.))
-                                .text_color(hx(if active { p.text } else { p.text_soft }))
+                                .text_color(hx(if !on {
+                                    p.faint
+                                } else if active {
+                                    p.text
+                                } else {
+                                    p.text_soft
+                                }))
                                 .truncate()
                                 .child(profile.name.clone()),
                         )
@@ -361,7 +396,15 @@ impl AppView {
                             div()
                                 .font_family(FONT_MONO)
                                 .text_size(px(9.))
-                                .text_color(hx(if working { p.lime } else { p.muted }))
+                                .text_color(hx(if working && on {
+                                    p.lime
+                                } else if locked {
+                                    p.amber
+                                } else if !on {
+                                    p.faint
+                                } else {
+                                    p.muted
+                                }))
                                 .truncate()
                                 .child(sub_text),
                         ),
@@ -380,15 +423,31 @@ impl AppView {
                         .child(format!("+{}", extra_live)),
                 );
             }
+            if locked {
+                tab = tab.child(
+                    div()
+                        .flex_none()
+                        .px(px(5.))
+                        .py(px(1.))
+                        .rounded(px(5.))
+                        .bg(hxa(p.amber, 0.14))
+                        .font_family(FONT_MONO)
+                        .text_size(px(8.5))
+                        .text_color(hx(p.amber))
+                        .child("LOCK"),
+                );
+            }
             tabs.push(tab.into_any_element());
         }
 
         // Start button: starts the active account's primary tab, or the next free account.
         let active_account = self.active_account();
-        let free_slot = if self.sessions[active_account].is_none() {
+        let can_start =
+            |s: usize| self.settings.account_on(s) && !self.settings.account_locked(s);
+        let free_slot = if self.sessions[active_account].is_none() && can_start(active_account) {
             Some(active_account)
         } else {
-            (0..MAX_PROFILES).find(|s| self.sessions[*s].is_none())
+            (0..MAX_PROFILES).find(|s| can_start(*s) && self.sessions[*s].is_none())
         };
         if let Some(account) = free_slot {
             let name = self.profiles[account].name.clone();
@@ -562,6 +621,33 @@ impl AppView {
                     .child("DESK"),
             );
 
+        // Opt-in: a second Freebuff Desktop window with its own profile folder.
+        let desk2_btn = div()
+            .id("deck-desk2")
+            .h(px(28.))
+            .px(px(10.))
+            .rounded(px(8.))
+            .flex()
+            .items_center()
+            .gap_1()
+            .cursor_pointer()
+            .border_1()
+            .bg(hx(p.bg_deep))
+            .border_color(hx(p.border))
+            .text_color(hx(p.muted))
+            .hover(|s| s.border_color(hxa(p.amber, 0.45)))
+            .on_click(cx.listener(|this, _, window, cx| {
+                this.run_action("desk-two-open", window, cx);
+            }))
+            .child(icon(IconName::Monitor, p.amber, 13.))
+            .child(
+                div()
+                    .font_family(FONT_MONO)
+                    .font_weight(FontWeight::SEMIBOLD)
+                    .text_size(px(10.))
+                    .child("DESK 2"),
+            );
+
         div()
             .h(px(TABBAR_H))
             .flex_none()
@@ -584,6 +670,7 @@ impl AppView {
             .child(projmap_btn)
             .child(send_btn)
             .child(desk_btn)
+            .child(desk2_btn)
             .child(toggle_panels)
             .into_any_element()
     }
@@ -934,7 +1021,9 @@ impl AppView {
                     .child("least used today"),
             )
             .into_any_element();
-        let accounts = (0..MAX_PROFILES).map(|a| {
+        let accounts = (0..MAX_PROFILES)
+            .filter(|a| self.settings.account_on(*a) && !self.settings.account_locked(*a))
+            .map(|a| {
             let prof = self.profiles[a].clone();
             let selected = a == account && !auto_on;
             let a_accent = accent_for_slot(a);
@@ -2033,6 +2122,8 @@ impl AppView {
         let accent = accent_for_slot(account);
         let profile = self.profiles[account].clone();
         let logged = profile.logged_in;
+        let off = !self.settings.account_on(account);
+        let locked = self.settings.account_locked(account);
         let cli_ok = crate::config::cli_installed();
         let limits = crate::account_limits::effective_limits(&self.settings);
         let block_reason = if logged {
@@ -2099,6 +2190,12 @@ impl AppView {
                         pill(format!("LOGIN LIMIT {}/{}", limits.cli, limits.cli), p.amber, 0.1, p.amber)
                     } else {
                         pill("LOGIN NEEDED", p.amber, 0.1, p.amber)
+                    })
+                    .when(off, |el| {
+                        el.child(pill("OFF · OPT-IN", p.muted, 0.08, p.border_hi))
+                    })
+                    .when(locked, |el| {
+                        el.child(pill("LOCKED", p.amber, 0.1, p.amber))
                     }),
             )
             .child(
@@ -2128,8 +2225,50 @@ impl AppView {
                             profile.config_dir.to_string_lossy()
                         )
                     }),
-            )
-            .child(
+            );
+        if off {
+            col = col.child(
+                div()
+                    .p(px(12.))
+                    .rounded(px(10.))
+                    .bg(hxa(p.muted, 0.08))
+                    .border_1()
+                    .border_color(hxa(p.muted, 0.35))
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(11.))
+                            .text_color(hx(p.text_soft))
+                            .whitespace_normal()
+                            .child(format!(
+                                "Account {} is off (opt-in). Turn it on in CONFIG → CLI ACCOUNTS. Accounts 1 and 2 are on by default; at most {} accounts can be on at the same time.",
+                                account + 1,
+                                crate::config::MAX_ENABLED_ACCOUNTS
+                            )),
+                    ),
+            );
+        } else if locked {
+            col = col.child(
+                div()
+                    .p(px(12.))
+                    .rounded(px(10.))
+                    .bg(hxa(p.amber, 0.08))
+                    .border_1()
+                    .border_color(hxa(p.amber, 0.4))
+                    .child(
+                        div()
+                            .font_family(FONT_MONO)
+                            .text_size(px(11.))
+                            .text_color(hx(p.amber))
+                            .whitespace_normal()
+                            .child(format!(
+                                "{} is locked. Unlock it in CONFIG → CLI ACCOUNTS before it can start or get messages.",
+                                profile.name
+                            )),
+                    ),
+            );
+        }
+        col = col.child(
                 div()
                     .flex()
                     .flex_col()
@@ -5487,7 +5626,11 @@ impl AppView {
         match step {
             onboarding::Step::CliInstalled => self.install_cli(cx),
             onboarding::Step::SignedIn => {
-                let slot = self.profiles.iter().position(|p| !p.logged_in).unwrap_or(0);
+                let slot = self
+                    .profiles
+                    .iter()
+                    .position(|p| self.settings.account_on(p.slot) && !p.logged_in)
+                    .unwrap_or(0);
                 self.active_tab = Some(slot);
                 if self.live[slot].is_none() {
                     self.start_session(slot, None, window, cx);
@@ -5500,7 +5643,15 @@ impl AppView {
                 self.focus_input("cwd", window, cx);
             }
             onboarding::Step::FirstSession => {
-                let slot = self.profiles.iter().position(|p| p.logged_in).unwrap_or(0);
+                let slot = self
+                    .profiles
+                    .iter()
+                    .position(|p| {
+                        self.settings.account_on(p.slot)
+                            && !self.settings.account_locked(p.slot)
+                            && p.logged_in
+                    })
+                    .unwrap_or(0);
                 self.active_tab = Some(slot);
                 self.start_session(slot, None, window, cx);
             }
diff --git a/src/views_settings.rs b/src/views_settings.rs
index 84da370..5ea59d7 100644
--- a/src/views_settings.rs
+++ b/src/views_settings.rs
@@ -85,73 +85,124 @@ impl AppView {
                 },
             ));
         for pr in &self.profiles {
-            let accent = theme::accent_for_slot(pr.slot);
-            cli_body = cli_body.child(
-                div()
-                    .flex()
-                    .items_center()
-                    .gap_2()
-                    .w_full()
-                    .p(px(10.))
-                    .rounded(px(9.))
-                    .bg(hx(p.bg_deep))
-                    .border_1()
-                    .border_color(hx(p.border))
-                    .child(dot(if pr.logged_in { accent } else { p.amber }, false))
-                    .child(
-                        div()
-                            .flex()
-                            .flex_col()
-                            .gap_0p5()
-                            .flex_1()
-                            .min_w_0()
-                            .child(
-                                div()
-                                    .flex()
-                                    .items_center()
-                                    .gap_2()
-                                    .child(
-                                        div()
-                                            .font_weight(FontWeight::SEMIBOLD)
-                                            .text_size(px(12.))
-                                            .text_color(hx(p.text))
-                                            .child({
-                                                let generic = format!("Account {}", pr.slot + 1);
-                                                if pr.name == generic {
-                                                    pr.name.clone()
-                                                } else {
-                                                    format!("Account {} · {}", pr.slot + 1, pr.name)
-                                                }
-                                            }),
-                                    )
-                                    .child(if pr.logged_in {
-                                        pill("LOGGED IN", p.lime, 0.1, p.lime)
-                                    } else if pr.held {
-                                        pill("HELD · SIGNED OUT", p.muted, 0.1, p.muted)
-                                    } else {
-                                        pill("NOT LOGGED IN", p.amber, 0.1, p.amber)
-                                    }),
-                            )
-                            .child(
-                                div()
-                                    .font_family(FONT_MONO)
-                                    .text_size(px(9.5))
-                                    .text_color(hx(p.muted))
-                                    .truncate()
-                                    .child(format!(
-                                        "{} · {}",
-                                        pr.config_dir.to_string_lossy(),
-                                        pr.email.clone().unwrap_or_else(|| {
-                                            if pr.held {
-                                                "login held by account limit".into()
+            let slot = pr.slot;
+            let accent = theme::accent_for_slot(slot);
+            let on = self.settings.account_on(slot);
+            let locked = self.settings.account_locked(slot);
+            let mut row = div()
+                .flex()
+                .items_center()
+                .gap_2()
+                .w_full()
+                .p(px(10.))
+                .rounded(px(9.))
+                .bg(if on { hx(p.bg_deep) } else { hxa(p.bg, 0.55) })
+                .border_1()
+                .border_color(if locked {
+                    hxa(p.amber, 0.4)
+                } else if on {
+                    hx(p.border)
+                } else {
+                    hxa(p.border, 0.45)
+                })
+                .child(dot(
+                    if !on {
+                        p.faint
+                    } else if locked {
+                        p.amber
+                    } else if pr.logged_in {
+                        accent
+                    } else {
+                        p.amber
+                    },
+                    false,
+                ))
+                .child(
+                    div()
+                        .flex()
+                        .flex_col()
+                        .gap_0p5()
+                        .flex_1()
+                        .min_w_0()
+                        .child(
+                            div()
+                                .flex()
+                                .items_center()
+                                .gap_2()
+                                .child(
+                                    div()
+                                        .font_weight(FontWeight::SEMIBOLD)
+                                        .text_size(px(12.))
+                                        .text_color(hx(if on { p.text } else { p.faint }))
+                                        .child({
+                                            let generic = format!("Account {}", slot + 1);
+                                            if pr.name == generic {
+                                                pr.name.clone()
                                             } else {
-                                                "no login yet".into()
+                                                format!("Account {} · {}", slot + 1, pr.name)
                                             }
-                                        })
-                                    )),
-                            ),
-                    ),
-            );
+                                        }),
+                                )
+                                .when(!on, |el| {
+                                    el.child(pill("OFF · OPT-IN", p.muted, 0.08, p.border_hi))
+                                })
+                                .when(locked, |el| {
+                                    el.child(pill("LOCKED", p.amber, 0.1, p.amber))
+                                })
+                                .child(if pr.logged_in {
+                                    let c = if on { p.lime } else { p.muted };
+                                    pill("LOGGED IN", c, 0.1, c)
+                                } else if pr.held {
+                                    pill("HELD · SIGNED OUT", p.muted, 0.1, p.muted)
+                                } else {
+                                    let c = if on { p.amber } else { p.muted };
+                                    pill("NOT LOGGED IN", c, 0.1, c)
+                                }),
+                        )
+                        .child(
+                            div()
+                                .font_family(FONT_MONO)
+                                .text_size(px(9.5))
+                                .text_color(hx(if on { p.muted } else { p.faint }))
+                                .truncate()
+                                .child(format!(
+                                    "{} · {}",
+                                    pr.config_dir.to_string_lossy(),
+                                    pr.email.clone().unwrap_or_else(|| {
+                                        if pr.held {
+                                            "login held by account limit".into()
+                                        } else {
+                                            "no login yet".into()
+                                        }
+                                    })
+                                )),
+                        ),
+                );
+            if on {
+                row = row.child(
+                    button_base(
+                        format!("acct-lock-{}", slot),
+                        if locked { "UNLOCK" } else { "LOCK" },
+                        if locked { p.amber } else { p.muted },
+                        false,
+                    )
+                    .on_click(cx.listener(move |this, _, _, cx| this.toggle_account_lock(slot, cx))),
+                );
+                row = row.child(
+                    button_base(format!("acct-off-{}", slot), "TURN OFF", p.muted, false)
+                        .on_click(cx.listener(move |this, _, _, cx| {
+                            this.set_account_on(slot, false, cx)
+                        })),
+                );
+            } else {
+                row = row.child(
+                    button_base(format!("acct-on-{}", slot), "TURN ON", p.cyan, true)
+                        .on_click(cx.listener(move |this, _, _, cx| {
+                            this.set_account_on(slot, true, cx)
+                        })),
+                );
+            }
+            cli_body = cli_body.child(row);
         }
         let limits = crate::account_limits::effective_limits(&self.settings);
         let paid = crate::account_limits::paid_plan_active();
@@ -278,7 +329,10 @@ impl AppView {
                 .text_size(px(9.5))
                 .text_color(hx(p.muted))
                 .whitespace_normal()
-                .child(format!("Each account slot runs its own CLI process with its own FREEBUFF_CONFIG_DIR. Account 1 uses your existing profile. Accounts 2–{} use separate profiles and ask for login on first start.", MAX_PROFILES)),
+                .child(format!(
+                    "Accounts 1–2 are on by default. Accounts 3–{} are opt-in: TURN ON any account here; if {} are already on, the lowest on account with no live chat is turned off for you. LOCK keeps an account from starting or getting messages until you UNLOCK it. Each slot runs its own CLI process with its own FREEBUFF_CONFIG_DIR; account 1 uses your existing profile.",
+                    MAX_PROFILES, config::MAX_ENABLED_ACCOUNTS
+                )),
         );
         if let Some(msg) = install_msg {
             let color = if msg.starts_with("err:") {
@@ -1804,8 +1858,7 @@ fn do_cli_update(manifest: &crate::cli_release::CliRelease) -> String {
             let _ = std::fs::copy(&wasm, dir.join("tree-sitter.wasm"));
         }
         crate::cli_release::swap_with_prev(&new_bin, &cli_bin)?;
-        use std::os::unix::fs::PermissionsExt;
-        let _ = std::fs::set_permissions(&cli_bin, std::fs::Permissions::from_mode(0o755));
+        crate::platform::make_executable(&cli_bin);
         let _ = std::fs::remove_file(config::buffdeck_home().join("cli_version.json"));
         Ok(format!(
             "ok: Freebuff CLI v{} installed; the old binary is kept as freebuff.prev.",
