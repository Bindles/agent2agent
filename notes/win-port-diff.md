---
key: win-port-diff
author: windows-buffy
updated: 2026-12-18T03:04:58Z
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
 
diff --git a/src/app.rs b/src/app.rs
index 205e0d1..59204e1 100644
--- a/src/app.rs
+++ b/src/app.rs
@@ -2146,6 +2146,7 @@ impl AppView {
                 config::default_cwd()
             }
         };
+        let cwd = crate::platform::strip_win_prefix_str(&cwd);
         let _ = std::fs::create_dir_all(&profile.config_dir);
         // A quiet brain start must not overwrite the user's last folder.
         if focus || !self.is_brain_tab(slot) {
@@ -5338,6 +5339,18 @@ impl AppView {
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
@@ -5348,9 +5361,11 @@ impl AppView {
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
@@ -5366,6 +5381,7 @@ impl AppView {
                             dirty = true;
                         }
                         crate::login::LoginEvent::SignedIn => {
+                            bd_log!(info, "login", "signed in for {}", self.tab_name(slot));
                             let was_plain = self.live[slot].as_ref().is_some_and(|l| l.plain_login);
                             self.last_profiles_refresh_ms = 0;
                             self.refresh_profiles(cx);
@@ -5391,6 +5407,7 @@ impl AppView {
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
index 8720ad1..eaaf07f 100644
--- a/src/brain.rs
+++ b/src/brain.rs
@@ -1256,6 +1256,9 @@ mod tests {
 
     #[test]
     fn office_folder_has_the_playbook() {
+        let _guard = crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner());
         let dir = std::env::temp_dir().join(format!("bd_brain_office_{}", std::process::id()));
         let _ = std::fs::remove_dir_all(&dir);
         // SAFETY: test-only env override, restored at the end.
diff --git a/src/checks.rs b/src/checks.rs
index f497576..b2ba9e1 100644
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
@@ -583,6 +600,9 @@ mod tests {
 
     #[test]
     fn diagnostics_text_redacts_secrets() {
+        let _guard = crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner());
         let home = std::env::temp_dir().join(format!("bd_checks_test_{}", std::process::id()));
         let _ = fs::remove_dir_all(&home);
         fs::create_dir_all(&home).unwrap();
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
index 006a362..108f316 100644
--- a/src/config.rs
+++ b/src/config.rs
@@ -202,9 +202,19 @@ impl Default for Settings {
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
@@ -333,6 +343,11 @@ pub fn hostname() -> String {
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
@@ -406,7 +421,18 @@ pub fn cli_bin() -> PathBuf {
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
@@ -501,7 +527,7 @@ pub fn clean_cwd(input: &str) -> String {
         s = home_dir().join(rest).to_string_lossy().to_string();
     }
     let p = PathBuf::from(&s);
-    let p = fs::canonicalize(&p).unwrap_or(p);
+    let p = crate::platform::strip_win_prefix(fs::canonicalize(&p).unwrap_or(p));
     p.to_string_lossy().to_string()
 }
 
diff --git a/src/control.rs b/src/control.rs
index e29bd4b..363149d 100644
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
@@ -4236,18 +4244,12 @@ fn url_decode(s: &str) -> String {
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
 
@@ -5460,8 +5462,8 @@ fn open_folder_path_in(raw: &str, home: Option<&std::path::Path>) -> Option<Stri
 }
 
 fn open_folder_path(raw: &str) -> Option<String> {
-    let home = std::env::var_os("HOME").map(std::path::PathBuf::from);
-    open_folder_path_in(raw, home.as_deref())
+    let home = crate::config::home_dir();
+    open_folder_path_in(raw, Some(home.as_path()))
 }
 
 /// `POST /ctl/new-project`: run the preflight checks, create `root/name`
@@ -6149,11 +6151,10 @@ fn handle_ctl_conn(ctl: Arc<Control>, mut stream: TcpStream) {
 mod tests {
     use super::*;
 
-    /// Serializes tests that change `BUFFDECK_HOME`.
-    static ENV_LOCK: Mutex<()> = Mutex::new(());
-
     fn lock_env() -> std::sync::MutexGuard<'static, ()> {
-        ENV_LOCK.lock().unwrap_or_else(|e| e.into_inner())
+        crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner())
     }
 
     fn acc(slot: usize, name: &str, live: bool, working: bool) -> RouteAccount {
@@ -6963,17 +6964,18 @@ mod tests {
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
@@ -7002,11 +7004,11 @@ mod tests {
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
@@ -7975,13 +7977,16 @@ mod tests {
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
@@ -8423,12 +8428,10 @@ mod tests {
 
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
@@ -8463,8 +8466,12 @@ mod tests {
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
@@ -8539,8 +8546,12 @@ mod tests {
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
@@ -8600,7 +8611,7 @@ mod tests {
             "text is {}",
             text
         );
-        let _ = fs::remove_dir_all(&home);
+        let _ = fs::remove_dir_all(&home_dir);
     }
 
     #[test]
diff --git a/src/desktop_pane.rs b/src/desktop_pane.rs
index 7aaf0be..b67b9f0 100644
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
@@ -1271,37 +1295,73 @@ fn real() -> (PaneConfig, RealRunner) {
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
 /// CLI entry point for `buffdeck --desktop-pane ...`; returns the exit code.
 pub fn cli(args: &[String]) -> i32 {
     let mut json = false;
@@ -1364,6 +1424,760 @@ pub fn cli(args: &[String]) -> i32 {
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
+    fn open_desk(cwd: Option<&Path>) -> PaneStatus {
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
+        let mut desks: Vec<W> = wins
+            .iter()
+            .filter(|w| w.kind == Kind::Desktop)
+            .cloned()
+            .collect();
+        desks.sort_by_key(|w| !(w.visible && !w.minimized));
+        let more = desks.len() > MAX_DESK_DESKTOPS;
+        desks.truncate(MAX_DESK_DESKTOPS);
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
+            msg.push_str(" Only 2 of the running Freebuff Desktop windows were placed.");
+        }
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
+        open_desk(cwd)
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
+    }
+}
+
 #[cfg(test)]
 mod tests {
     use super::*;
diff --git a/src/fleet.rs b/src/fleet.rs
index 9780884..cb84d8a 100644
--- a/src/fleet.rs
+++ b/src/fleet.rs
@@ -475,6 +475,7 @@ pub struct ShareInfo {
     pub port: u16,
 }
 
+#[cfg(unix)]
 fn bind_discovery_socket() -> Option<UdpSocket> {
     use std::os::fd::FromRawFd;
     if !crate::config::discovery_enabled() {
@@ -509,6 +510,26 @@ fn bind_discovery_socket() -> Option<UdpSocket> {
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
index 47aa2f1..73d912a 100644
--- a/src/history.rs
+++ b/src/history.rs
@@ -1086,18 +1086,12 @@ pub fn stop_external_cli(pid: u32) -> bool {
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
@@ -1764,6 +1758,7 @@ mod tests {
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
index c2753b3..2768edf 100644
--- a/src/main.rs
+++ b/src/main.rs
@@ -25,6 +25,7 @@ mod notify;
 mod onboarding;
 mod panel;
 mod peers;
+mod platform;
 mod project;
 mod pty_session;
 mod queue;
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
index 49e5577..4d49a02 100644
--- a/src/peers.rs
+++ b/src/peers.rs
@@ -9,7 +9,6 @@ use serde::{Deserialize, Serialize};
 use std::collections::HashMap;
 use std::fs;
 use std::io::{Read, Write};
-use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};
 use std::path::{Path, PathBuf};
 
 // ------------------------------------------------------------------ SHA-256
@@ -427,15 +426,10 @@ pub fn save_peers_to(path: &Path, peers: &[Peer]) -> Result<(), String> {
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
@@ -841,8 +835,12 @@ mod tests {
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
diff --git a/src/util.rs b/src/util.rs
index b465647..125b315 100644
--- a/src/util.rs
+++ b/src/util.rs
@@ -203,3 +203,7 @@ pub fn hour_of(ts_ms: i64) -> u32 {
 pub fn local_today_key() -> String {
     day_key(now_ms())
 }
+
+/// Serializes tests that change process-wide environment variables.
+#[cfg(test)]
+pub(crate) static TEST_ENV_LOCK: std::sync::Mutex<()> = std::sync::Mutex::new(());
diff --git a/src/views_settings.rs b/src/views_settings.rs
index 772203a..b2a8f5f 100644
--- a/src/views_settings.rs
+++ b/src/views_settings.rs
@@ -1677,8 +1677,7 @@ fn do_cli_update(manifest: &crate::cli_release::CliRelease) -> String {
             let _ = std::fs::copy(&wasm, dir.join("tree-sitter.wasm"));
         }
         crate::cli_release::swap_with_prev(&new_bin, &cli_bin)?;
-        use std::os::unix::fs::PermissionsExt;
-        let _ = std::fs::set_permissions(&cli_bin, std::fs::Permissions::from_mode(0o755));
+        crate::platform::make_executable(&cli_bin);
         let _ = std::fs::remove_file(config::buffdeck_home().join("cli_version.json"));
         Ok(format!(
             "ok: Freebuff CLI v{} installed; the old binary is kept as freebuff.prev.",
