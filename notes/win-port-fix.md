---
key: win-port-fix
author: windows-buffy
updated: 2026-12-18T06:20:03Z
---

diff --git a/src/account_limits.rs b/src/account_limits.rs
index 5704f1f..3486be4 100644
--- a/src/account_limits.rs
+++ b/src/account_limits.rs
@@ -151,9 +151,31 @@ pub fn enforce_cli_in(
     deck_home: &Path,
     limits: LoginLimits,
     live_slots: &[bool],
+) -> EnforceResult {
+    enforce_cli_in_on(home, deck_home, limits, live_slots, None)
+}
+
+/// Same as `enforce_cli_in`, with the account guardrails from `on_slots`
+/// (`enabled_accounts`). When `on_slots` is `Some`:
+///
+/// - An account that is on gets its held login back (the user opted in; at
+///   most `MAX_ENABLED_ACCOUNTS` accounts are on, which fits the free cap).
+/// - An account that is off is signed out and held first, even under the cap.
+/// - Remaining over-cap logins are held: live slots first, then lowest slot.
+pub fn enforce_cli_in_on(
+    home: &Path,
+    deck_home: &Path,
+    limits: LoginLimits,
+    live_slots: &[bool],
+    on_slots: Option<&[bool; MAX_PROFILES]>,
 ) -> EnforceResult {
     let cap = limits.cli.clamp(1, MAX_PROFILES);
     let mut res = EnforceResult::default();
+    let is_on = |slot: usize| {
+        on_slots
+            .map(|on| on.get(slot).copied().unwrap_or(true))
+            .unwrap_or(true)
+    };
 
     // A fresh login replaces an old held copy.
     for slot in 0..MAX_PROFILES {
@@ -164,9 +186,9 @@ pub fn enforce_cli_in(
         }
     }
 
-    // Only the paid opt-in brings held logins back automatically.
-    if cap > FREE_CLI_LIMIT {
-        for slot in 0..MAX_PROFILES {
+    // Held logins come back under a paid opt-in, or for an account that is on.
+    for slot in 0..MAX_PROFILES {
+        if cap > FREE_CLI_LIMIT || (on_slots.is_some() && is_on(slot)) {
             let cred = credentials_path(home, deck_home, slot);
             let held = held_path(deck_home, slot);
             if !cred.is_file() && held.is_file() && move_file(&held, &cred) {
@@ -175,25 +197,34 @@ pub fn enforce_cli_in(
         }
     }
 
-    let mut signed: Vec<usize> = (0..MAX_PROFILES)
+    let signed: Vec<usize> = (0..MAX_PROFILES)
         .filter(|slot| credentials_path(home, deck_home, *slot).is_file())
         .collect();
-    if signed.len() > cap {
+    let mut hold: Vec<usize> = Vec::new();
+    let mut keep: Vec<usize> = Vec::new();
+    for slot in signed {
+        if is_on(slot) {
+            keep.push(slot);
+        } else {
+            hold.push(slot);
+        }
+    }
+    if keep.len() > cap {
         // Keep live slots first, then the lowest slot numbers.
-        signed.sort_by_key(|slot| {
+        keep.sort_by_key(|slot| {
             (
                 !live_slots.get(*slot).copied().unwrap_or(false),
                 *slot,
             )
         });
-        let mut hold = signed.split_off(cap);
-        hold.sort_unstable();
-        for slot in hold {
-            let cred = credentials_path(home, deck_home, slot);
-            let held = held_path(deck_home, slot);
-            if move_file(&cred, &held) {
-                res.held.push(slot);
-            }
+        hold.extend(keep.split_off(cap));
+    }
+    hold.sort_unstable();
+    for slot in hold {
+        let cred = credentials_path(home, deck_home, slot);
+        let held = held_path(deck_home, slot);
+        if move_file(&cred, &held) {
+            res.held.push(slot);
         }
     }
     res
@@ -201,11 +232,12 @@ pub fn enforce_cli_in(
 
 /// Apply the CLI cap to the real profiles on this PC.
 pub fn enforce_cli(settings: &Settings, live_slots: &[bool]) -> EnforceResult {
-    enforce_cli_in(
+    enforce_cli_in_on(
         &config::home_dir(),
         &config::buffdeck_home(),
         effective_limits(settings),
         live_slots,
+        Some(&settings.enabled_accounts),
     )
 }
 
@@ -493,6 +525,56 @@ mod tests {
         let _ = fs::remove_dir_all(&base);
     }
 
+    #[test]
+    fn guardrails_hold_off_accounts_and_restore_on_accounts() {
+        let base = std::env::temp_dir().join(format!("bd_limits_guard_{}", std::process::id()));
+        let _ = fs::remove_dir_all(&base);
+        let home = base.join("home");
+        let deck = base.join("deck");
+        for slot in 0..4 {
+            write_creds(&home, &deck, slot);
+        }
+        let free = LoginLimits { cli: 2, desktop: 1 };
+        // a1 off, a4 off: off accounts are held even under the cap; a2 and a3 keep their logins.
+        let res = enforce_cli_in_on(
+            &home,
+            &deck,
+            free,
+            &[false; 4],
+            Some(&[false, true, true, false]),
+        );
+        assert_eq!(res.held, vec![0, 3]);
+        assert!(res.restored.is_empty());
+        assert!(!credentials_path(&home, &deck, 0).is_file());
+        assert!(credentials_path(&home, &deck, 1).is_file());
+        assert!(credentials_path(&home, &deck, 2).is_file());
+        assert!(!credentials_path(&home, &deck, 3).is_file());
+        // Turn a1 back on and a3 off: a1's held login is restored, a3 is held.
+        let res = enforce_cli_in_on(
+            &home,
+            &deck,
+            free,
+            &[false; 4],
+            Some(&[true, true, false, false]),
+        );
+        assert_eq!(res.restored, vec![0]);
+        assert_eq!(res.held, vec![2]);
+        assert!(credentials_path(&home, &deck, 0).is_file());
+        assert!(credentials_path(&home, &deck, 1).is_file());
+        assert!(!credentials_path(&home, &deck, 2).is_file());
+        assert!(!credentials_path(&home, &deck, 3).is_file());
+        // A second run changes nothing.
+        let again = enforce_cli_in_on(
+            &home,
+            &deck,
+            free,
+            &[false; 4],
+            Some(&[true, true, false, false]),
+        );
+        assert_eq!(again, EnforceResult::default());
+        let _ = fs::remove_dir_all(&base);
+    }
+
     #[test]
     fn desktop_signed_in_counts_distinct_emails() {
         let base = std::env::temp_dir().join(format!("bd_limits_desk_{}", std::process::id()));
diff --git a/src/app.rs b/src/app.rs
index 9ad9e94..0073b0f 100644
--- a/src/app.rs
+++ b/src/app.rs
@@ -1498,6 +1498,7 @@ impl AppView {
                     ),
                     pal().cyan,
                 );
+                self.apply_account_limits(cx);
                 self.update_routes();
                 cx.notify();
                 return;
@@ -1513,6 +1514,7 @@ impl AppView {
                 ),
                 pal().cyan,
             );
+            self.apply_account_limits(cx);
         } else {
             if !self.settings.account_on(account) {
                 return;
@@ -1539,11 +1541,19 @@ impl AppView {
             self.save_settings();
             bd_log!(info, "accounts", "turned off {}", name);
             self.toast(format!("{} is off and greyed out.", name), pal().cyan);
+            self.apply_account_limits(cx);
         }
         self.update_routes();
         cx.notify();
     }
 
+    /// Apply the login caps after an account is turned on or off: a newly on
+    /// account gets its held login back, an off account is signed out and held.
+    fn apply_account_limits(&mut self, cx: &mut Context<Self>) {
+        let _ = crate::account_limits::enforce_cli(&self.settings, &[false; MAX_PROFILES]);
+        self.refresh_profiles(cx);
+    }
+
     /// Lock or unlock an account slot so it cannot start by accident.
     pub fn toggle_account_lock(&mut self, account: usize, cx: &mut Context<Self>) {
         let account = account.min(MAX_PROFILES - 1);
