---
key: fleet-autopair-mail-diff
author: windows-buffy
updated: 2026-12-18T05:31:02Z
---

diff -ruN a/README.md b/README.md
--- a/README.md	2026-12-18 00:31:01.887743000 -0500
+++ b/README.md	2026-12-18 00:31:01.902183500 -0500
@@ -550,6 +550,13 @@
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
 
@@ -565,6 +572,9 @@
 - `pair-show` starts (or shows) this PC's pairing offer and prints the 6-digit code, the seconds left, and this PC's label. `pair <pc> <code>` sends that code to `<pc>` (a known peer name) and stores the shared per-peer key on both PCs; an unknown PC, a wrong code, or an expired code exits 1 with the reason.
 - `retry` sends a dropped message again with a new ID, from the text saved in the message log. It works for messages that started on this PC, and only once: the old entry is marked as retried.
 - `cancel` stops waiting for a pending message, cancels a queued message, and moves it to the dropped list with reason `cancelled by sender`.
+- `mail send <target> <text>` writes a passive note to `<buffdeck-home>/mail.json` (local slot) or sends it to a paired PC over signed `POST /mail`. `mail read [--all] [--peek]` shows unread mail for the calling account and marks it read; `mail status` shows unread counts. Mail never starts a chat, never types a prompt, and never calls an LLM. Limits: one line, 2000 chars, 30 per minute per sender, 100 unread per slot, 500 saved. Off and locked accounts are refused.
+- `bus post <topic> <text>` appends one event to the shared agent bus (`<buffdeck-home>/bus.json`) and pushes it to paired PCs over signed `POST /bus`. `bus read [--topic T] [--since N] [--limit N]` prints events after sequence `N`; `bus wait [--topic T] [--since N] [--timeout N]` blocks in the caller's shell until a matching event arrives (exit 2 on timeout); `bus status` shows topics and the head sequence. The bus is passive and costs no tokens on other accounts. Limits: one line, 2000 chars, 60 per minute per sender, 1000 saved events, topics up to 32 chars (`a-z 0-9 . _ -`).
+- LAN auto-pair: with SHARE ON LAN on both PCs and AUTO-PAIR on (default), BuffDeck pairs with other BuffDeck PCs on the LAN without a code. Each side proves it is the BuffDeck instance at its address (its `/fleet` snapshot carries the same beacon id) before it stores the key. Manual pairing (6-digit code) still works and is never overwritten by auto-pair. UNPAIR adds the PC to `removed_peers`, so auto-pair does not pair it again.
 - Queue commands (`buffdeck-msg queue ...`) are listed in [Prompt queue](#prompt-queue-opt-in).
 - Brain commands (`buffdeck-msg brain ...`) are listed in [Brain mode](#brain-mode).
 - Several targets can be given with commas, such as `a3,a4` or `PC-B/a1,PC-C/a2`. `ask` and `send` also accept a team token such as `@reviewers` anywhere a target is accepted. One target sends a simple message; a team or comma list sends one broadcast: it keeps one broadcast id, starts one thread per target, and allows at most 12 targets (13 are refused with a clear error). Queued and offline LAN messages keep their thread id and broadcast id when they are delivered, so both PCs show the same thread and broadcast group. `ask` waits up to the timeout and prints one summary: `broadcast <id>: X answered, Y pending, Z failed`, with one line per target; `send` sends to each target and prints a line per target.
diff -ruN a/docs/ACCOUNT-GUARDRAILS.md b/docs/ACCOUNT-GUARDRAILS.md
--- a/docs/ACCOUNT-GUARDRAILS.md	2026-12-18 00:31:01.856285300 -0500
+++ b/docs/ACCOUNT-GUARDRAILS.md	2026-12-18 00:31:01.874467600 -0500
@@ -69,10 +69,65 @@
    brain picks, open-folder and auto-starts skip or refuse them.
 8. Stop means stop: remote STOP and RESTART act only on an on, unlocked account.
 
+## Cross-account mail (lowest cost)
+
+- `buffdeck-msg mail send <target> "note"` writes a short note to the local
+  mailbox (`<buffdeck-home>/mail.json`) or sends it to a paired PC over the
+  signed LAN link (`POST /mail`). Targets: `a1..a4`, an account label, or
+  `<pc>/aN`.
+- `buffdeck-msg mail read` shows unread mail for the calling account and marks
+  it read. `--all` reads every slot; `--peek` does not mark read.
+- Mail is passive: it never starts a chat, never types a prompt, and never
+  calls an LLM. Delivery costs no tokens on the target account. The target
+  reads mail during its own turn (the brain playbook says to check at the start
+  of each turn).
+- Limits: one line, 2000 chars, 30 messages per minute per sender, 100 unread
+  per slot, 500 saved messages (read ones drop first).
+- Off and locked accounts are refused as targets, on this PC and on paired PCs.
+- Mail is not a way around a limit: do not use it to hand a limited task to
+  another account. It is for status, handoffs, and notes.
+- No secrets in mail. Mail stays on this PC and paired PCs only.
+
+## Shared agent bus (real-time, zero cost)
+
+- `buffdeck-msg bus post <topic> "note"` appends one event to
+  `<buffdeck-home>/bus.json` and pushes it to paired PCs over the signed LAN
+  link (`POST /bus`). Every account on this PC and every paired PC reads the
+  same topic log.
+- `buffdeck-msg bus read [--topic T] [--since N] [--limit N]` prints events
+  after sequence `N` (0 = from the start). `bus wait [--topic T] [--since N]
+  [--timeout N]` blocks in the caller's shell until a matching event arrives
+  (exit 2 on timeout). `bus status` shows topics and the head sequence.
+- The bus is passive: no chat start, no prompt, no LLM call, no tokens on any
+  account. Agents read or wait during their own turns.
+- Limits: one line, 2000 chars, 60 events per minute per sender, 1000 saved
+  events (oldest drop first), topic names up to 32 chars (`a-z 0-9 . _ -`).
+- No secrets on the bus. Events stay on this PC and paired PCs only.
+- The bus is not a way around a limit: do not use it to hand a limited task to
+  another account.
+
+## LAN auto-pair
+
+- With SHARE ON LAN on both PCs and AUTO-PAIR on (default), BuffDeck pairs
+  with other BuffDeck PCs on the LAN without a code. Each side proves it is the
+  BuffDeck instance at its address (its `/fleet` snapshot carries the same
+  beacon id) before it stores the key.
+- Manual pairing (6-digit code) still works and is never overwritten by
+  auto-pair. UNPAIR adds the PC to `removed_peers`, so auto-pair does not pair
+  it again until you remove it from that list or pair it by hand.
+- AUTO-PAIR OFF turns the automatic pairing off; only manual codes work then.
+
 ## Enforcement points (code)
 
 - `config.rs`: `enabled_accounts`, `locked_account`, `MAX_ENABLED_ACCOUNTS`,
-  `account_on()`, `account_locked()`, `sanitize_account_settings()`.
+  `account_on()`, `account_locked()`, `sanitize_account_settings()`, `auto_pair`.
+- `mail.rs`: passive mailbox (`deliver`, `unread`, `mark_read`, rate limit,
+  unread cap, saved cap). `control.rs`: `handle_mail_send`,
+  `handle_mail_read`, `handle_mail_status`, `handle_remote_mail` (signed
+  `/mail`), `handle_pair_auto`, `auto_pair_initiate`.
+- `bus.rs`: shared topic log (`append`, `read`, `wait`, rate limit, saved cap).
+  `control.rs`: `handle_bus_post`, `handle_bus_read`, `handle_bus_wait`,
+  `handle_bus_status`, `handle_remote_bus` (signed `/bus`).
 - `app.rs`: `account_block_reason()`, `set_account_on()`, `toggle_account_lock()`;
   checked in `spawn_session_in()` (all starts: START buttons, brain, auto-start
   from messages, open folder, checks), `spawn_plain_login_tab()`, and local
diff -ruN a/src/app.rs b/src/app.rs
--- a/src/app.rs	2026-12-18 00:31:01.714534300 -0500
+++ b/src/app.rs	2026-12-18 00:31:01.732257000 -0500
@@ -407,6 +407,11 @@
     pub last_profiles_refresh_ms: i64,
     pub last_peers_copy_ms: i64,
     pub last_discovery_ms: i64,
+    pub last_auto_pair_ms: i64,
+    /// Auto-pair results from background threads (toast text).
+    pub auto_pair_msg: Arc<Mutex<Option<String>>>,
+    /// Last auto-pair try per peer address (10 s retry gap).
+    pub auto_pair_try: HashMap<String, i64>,
     pub toast: Option<(String, u32, i64)>,
     pub cli_install_msg: Arc<Mutex<Option<String>>>,
     pub cli_installing: Arc<AtomicBool>,
@@ -786,6 +791,9 @@
             project_inflight: false,
             last_peers_copy_ms: 0,
             last_discovery_ms: 0,
+            last_auto_pair_ms: 0,
+            auto_pair_msg: Arc::new(Mutex::new(None)),
+            auto_pair_try: HashMap::new(),
             toast: None,
             cli_install_msg: Arc::new(Mutex::new(None)),
             cli_installing: Arc::new(AtomicBool::new(false)),
@@ -2925,6 +2933,7 @@
         self.save_settings();
         self.sync_fleet_server();
         self.last_snapshot_ms = 0;
+        self.last_auto_pair_ms = 0;
         if on {
             if let Some(err) = &self.fleet_error {
                 let e = err.clone();
@@ -2990,6 +2999,29 @@
     pub fn unpair_peer(&mut self, name: &str, cx: &mut Context<Self>) {
         let out = self.control.unpair_peer(name);
         if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+            // Keep auto-pair from pairing this PC again right away.
+            let n = name.trim().to_string();
+            if !n.is_empty()
+                && !self
+                    .settings
+                    .removed_peers
+                    .iter()
+                    .any(|x| x.eq_ignore_ascii_case(&n))
+            {
+                self.settings.removed_peers.push(n.clone());
+            }
+            if let Some(beacon) = self
+                .peer_states
+                .iter()
+                .filter_map(|s| s.snapshot.as_ref())
+                .find(|s| s.machine_name.eq_ignore_ascii_case(&n))
+                .map(|s| s.beacon_id.clone())
+                .filter(|b| !b.is_empty())
+                && !self.settings.removed_peers.contains(&beacon)
+            {
+                self.settings.removed_peers.push(beacon);
+            }
+            self.save_settings();
             self.toast(
                 format!(
                     "Unpaired {}. That PC can no longer send messages.",
@@ -3001,6 +3033,22 @@
         cx.notify();
     }
 
+    /// Turn LAN auto-pair on or off (no code needed when on).
+    pub fn set_auto_pair(&mut self, on: bool, cx: &mut Context<Self>) {
+        self.settings.auto_pair = on;
+        self.save_settings();
+        self.last_auto_pair_ms = 0;
+        self.toast(
+            if on {
+                "Auto-pair is on: BuffDeck pairs with LAN PCs automatically."
+            } else {
+                "Auto-pair is off: pair with a code only."
+            },
+            pal().cyan,
+        );
+        cx.notify();
+    }
+
     pub fn set_hide_fleet_prompts(&mut self, on: bool, cx: &mut Context<Self>) {
         self.settings.hide_fleet_prompts = on;
         self.save_settings();
@@ -3178,6 +3226,76 @@
         true
     }
 
+    /// Auto-pair with online LAN peers that are not paired yet (no code).
+    /// Runs the HTTP exchange on a background thread so the UI never waits.
+    fn sync_auto_pair(&mut self, now: i64) {
+        if now - self.last_auto_pair_ms < 2500 {
+            return;
+        }
+        self.last_auto_pair_ms = now;
+        if !self.settings.auto_pair || !self.settings.share_fleet {
+            return;
+        }
+        let own_beacon = config::beacon_id();
+        let own_name = if self.settings.machine_name.trim().is_empty() {
+            config::hostname()
+        } else {
+            self.settings.machine_name.clone()
+        };
+        let own_addr = format!(
+            "{}:{}",
+            config::local_ip().unwrap_or_else(|| "127.0.0.1".into()),
+            self.settings.fleet_port
+        );
+        let list = crate::peers::load_peers();
+        for st in &self.peer_states {
+            if !st.ok {
+                continue;
+            }
+            let Some(snap) = &st.snapshot else { continue };
+            let peer_beacon = snap.beacon_id.trim();
+            if peer_beacon.is_empty() || peer_beacon == own_beacon {
+                continue;
+            }
+            let peer_name = if !snap.machine_name.trim().is_empty() {
+                snap.machine_name.trim().to_string()
+            } else {
+                snap.hostname.trim().to_string()
+            };
+            if crate::peers::find_peer(&list, &peer_name).is_some() {
+                continue;
+            }
+            if self.settings.removed_peers.iter().any(|x| {
+                x == peer_beacon || x == &st.addr || x.eq_ignore_ascii_case(&peer_name)
+            }) {
+                continue;
+            }
+            if now - self.auto_pair_try.get(&st.addr).copied().unwrap_or(0) < 10_000 {
+                continue;
+            }
+            self.auto_pair_try.insert(st.addr.clone(), now);
+            let addr = st.addr.clone();
+            let msg = self.auto_pair_msg.clone();
+            let own_name = own_name.clone();
+            let own_beacon = own_beacon.clone();
+            let own_addr = own_addr.clone();
+            let peer_beacon = peer_beacon.to_string();
+            std::thread::spawn(move || {
+                if let Ok(true) = control::auto_pair_initiate(
+                    &addr,
+                    &peer_name,
+                    &peer_beacon,
+                    &own_name,
+                    &own_beacon,
+                    &own_addr,
+                ) && let Ok(mut g) = msg.lock()
+                {
+                    *g = Some(format!("Paired with {} on the LAN.", peer_name));
+                }
+            });
+        }
+    }
+
     /// Give the message router the current list of local tabs and known PCs.
     pub fn update_routes(&mut self) {
         let pc_name = if self.settings.machine_name.trim().is_empty() {
@@ -5857,6 +5975,14 @@
             dirty = true;
         }
 
+        // LAN auto-pair: pair with online LAN PCs without a code.
+        self.sync_auto_pair(now);
+        let ap_msg = self.auto_pair_msg.lock().ok().and_then(|mut g| g.take());
+        if let Some(msg) = ap_msg {
+            self.toast(msg, pal().lime);
+            dirty = true;
+        }
+
         // Publish our own snapshot periodically.
         if now - self.last_snapshot_ms > 1500 {
             self.rebuild_snapshot();
diff -ruN a/src/brain.rs b/src/brain.rs
--- a/src/brain.rs	2026-12-18 00:31:01.803521400 -0500
+++ b/src/brain.rs	2026-12-18 00:31:01.811888800 -0500
@@ -86,6 +86,16 @@
 ## Tools (`buffdeck-msg` is on PATH)
 
 - `buffdeck-msg list` — show account chats and live state on this PC.
+- `buffdeck-msg mail read` — read mail from other accounts (passive: no chat
+  start, no prompt, no tokens on the other account). Check mail at the start
+  of each turn.
+- `buffdeck-msg mail send aN \"note\"` — leave a short note for another account
+  without waking it. Use mail for status and handoffs; use ask/send only when
+  the other account must act now.
+- `buffdeck-msg bus post <topic> \"note\"` — post to the shared agent bus (all
+  accounts and paired PCs). `bus read [--topic T] [--since N]` reads events;
+  `bus wait [--topic T] [--since N] [--timeout N]` blocks until a new event
+  arrives. The bus is passive and costs no tokens on other accounts.
 - `buffdeck-msg ask aN \"task\" --timeout 120` — give work to another
   account chat and wait for its answer.
 - `buffdeck-msg send aN \"task\"` — give work without waiting for the answer.
@@ -111,6 +121,8 @@
    BuffDeck's own config files.
 6. When a decision is risky or unclear, ask the user in this chat. In away
    mode, leave a short note and pick the safe option.
+7. Mail is passive and never wakes an account. Never use mail (or ask/send) to
+   move a task to another account after a limit or quota error.
 "
 }
 
diff -ruN a/src/bus.rs b/src/bus.rs
--- a/src/bus.rs	1969-12-31 19:00:00.000000000 -0500
+++ b/src/bus.rs	2026-12-18 00:31:01.916231000 -0500
@@ -0,0 +1,292 @@
+//! Shared agent bus: an append-only event log with topics, shared by every
+//! account on this PC and synced to paired PCs over signed LAN requests.
+//!
+//! Cost model: posting and reading are file operations. Nothing here starts a
+//! chat, types a prompt, or calls an LLM. `bus wait` blocks in the caller's
+//! shell until a matching event arrives, so an agent can wait for another
+//! agent's note without waking it or spending tokens on it.
+
+use serde::{Deserialize, Serialize};
+use std::fs;
+use std::path::PathBuf;
+
+/// Longest bus text (one line, same limit as agent messages).
+pub const MAX_BUS_TEXT: usize = 2000;
+/// Oldest events are dropped above this many saved events.
+pub const MAX_BUS_EVENTS: usize = 1000;
+/// Longest topic name.
+pub const MAX_TOPIC_CHARS: usize = 32;
+/// Most events one sender can post in one minute.
+pub const BUS_RATE_PER_MIN: usize = 60;
+/// Default `bus wait` timeout.
+pub const DEFAULT_WAIT_SECS: u64 = 60;
+/// Longest `bus wait` timeout.
+pub const MAX_WAIT_SECS: u64 = 900;
+
+#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
+pub struct BusEvent {
+    /// Local sequence number (1-based, increases on every append).
+    #[serde(default)]
+    pub seq: u64,
+    /// Unique event id from the origin PC; used to drop duplicates from peer sync.
+    pub id: String,
+    pub topic: String,
+    pub from: String,
+    pub text: String,
+    pub at: i64,
+}
+
+#[derive(Clone, Debug, Default, Serialize, Deserialize)]
+struct BusFile {
+    #[serde(default)]
+    next_seq: u64,
+    #[serde(default)]
+    events: Vec<BusEvent>,
+}
+
+pub fn bus_path() -> PathBuf {
+    crate::config::buffdeck_home().join("bus.json")
+}
+
+fn load_file() -> BusFile {
+    let Ok(text) = fs::read_to_string(bus_path()) else {
+        return BusFile::default();
+    };
+    serde_json::from_str::<BusFile>(&text).unwrap_or_default()
+}
+
+fn save_file(f: &BusFile) -> Result<(), String> {
+    let path = bus_path();
+    if let Some(parent) = path.parent() {
+        fs::create_dir_all(parent).map_err(|e| e.to_string())?;
+    }
+    let body = serde_json::to_string_pretty(f).map_err(|e| e.to_string())?;
+    let tmp = path.with_extension(format!("json.tmp.{}", std::process::id()));
+    fs::write(&tmp, body.as_bytes()).map_err(|e| e.to_string())?;
+    crate::platform::set_private(&tmp);
+    fs::rename(&tmp, &path).map_err(|e| {
+        let _ = fs::remove_file(&tmp);
+        e.to_string()
+    })
+}
+
+/// Normalize a topic: lowercase, letters/digits/`.`, `_`, `-` only, max 32 chars.
+pub fn clean_topic(raw: &str) -> Result<String, String> {
+    let t: String = raw
+        .trim()
+        .to_ascii_lowercase()
+        .chars()
+        .filter(|c| c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-'))
+        .take(MAX_TOPIC_CHARS)
+        .collect();
+    if t.is_empty() {
+        return Err("topic must use letters, digits, '.', '_' or '-'".into());
+    }
+    Ok(t)
+}
+
+pub fn events() -> Vec<BusEvent> {
+    load_file().events
+}
+
+/// Append one event. An empty `id` makes a new id. Returns the stored event
+/// (with its local `seq`). A duplicate id is refused.
+pub fn append(id: &str, topic: &str, from: &str, text: &str, at: i64) -> Result<BusEvent, String> {
+    let topic = clean_topic(topic)?;
+    let text = crate::control::truncate_chars(&crate::control::collapse_text(text), MAX_BUS_TEXT);
+    if text.is_empty() {
+        return Err("empty bus text".into());
+    }
+    let from: String = from.trim().chars().take(80).collect();
+    let mut f = load_file();
+    let id = if id.trim().is_empty() {
+        let r = crate::peers::random_bytes(4);
+        let hex: String = r.iter().map(|b| format!("{:02x}", b)).collect();
+        format!("b{:x}{}", at.max(0), hex)
+    } else {
+        id.trim().chars().take(64).collect()
+    };
+    if f.events.iter().any(|e| e.id == id) {
+        return Err("duplicate bus event".into());
+    }
+    // Rate limit: 60 posts per minute from one sender.
+    let recent = f
+        .events
+        .iter()
+        .filter(|e| e.from == from && at.saturating_sub(e.at) < 60_000)
+        .count();
+    if recent >= BUS_RATE_PER_MIN {
+        return Err(format!(
+            "bus rate limit: at most {} events per minute from one sender",
+            BUS_RATE_PER_MIN
+        ));
+    }
+    f.next_seq = f
+        .next_seq
+        .max(f.events.iter().map(|e| e.seq).max().unwrap_or(0))
+        + 1;
+    let ev = BusEvent {
+        seq: f.next_seq,
+        id,
+        topic,
+        from,
+        text,
+        at,
+    };
+    f.events.push(ev.clone());
+    while f.events.len() > MAX_BUS_EVENTS {
+        f.events.remove(0);
+    }
+    save_file(&f)?;
+    Ok(ev)
+}
+
+/// Events after `since` (0 = from the start), optionally filtered by topic.
+/// `limit > 0` keeps the newest `limit` matching events.
+pub fn read(topic: Option<&str>, since: u64, limit: usize) -> Vec<BusEvent> {
+    let want = topic
+        .map(|t| t.trim().to_ascii_lowercase())
+        .filter(|t| !t.is_empty());
+    let mut out: Vec<BusEvent> = load_file()
+        .events
+        .into_iter()
+        .filter(|e| e.seq > since && want.as_ref().map(|w| &e.topic == w).unwrap_or(true))
+        .collect();
+    if limit > 0 && out.len() > limit {
+        out = out.split_off(out.len() - limit);
+    }
+    out
+}
+
+/// Latest sequence number (0 when the bus is empty).
+pub fn head_seq() -> u64 {
+    load_file().events.iter().map(|e| e.seq).max().unwrap_or(0)
+}
+
+/// Block until an event after `since` (matching `topic`) arrives or `timeout_ms`
+/// passes. Returns the matching events (empty on timeout).
+pub fn wait(topic: Option<&str>, since: u64, timeout_ms: u64) -> Vec<BusEvent> {
+    let start = std::time::Instant::now();
+    loop {
+        let evs = read(topic, since, 0);
+        if !evs.is_empty() || start.elapsed().as_millis() as u64 >= timeout_ms {
+            return evs;
+        }
+        std::thread::sleep(std::time::Duration::from_millis(150));
+    }
+}
+
+#[cfg(test)]
+mod tests {
+    use super::*;
+
+    fn with_home<T>(tag: &str, f: impl FnOnce() -> T) -> T {
+        let _guard = crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner());
+        let home = std::env::temp_dir().join(format!(
+            "bd_bus_test_{}_{}_{}",
+            tag,
+            std::process::id(),
+            std::time::SystemTime::now()
+                .duration_since(std::time::UNIX_EPOCH)
+                .map(|d| d.as_nanos())
+                .unwrap_or(0)
+        ));
+        let _ = fs::remove_dir_all(&home);
+        fs::create_dir_all(&home).unwrap();
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let out = f();
+        let _ = fs::remove_dir_all(&home);
+        out
+    }
+
+    #[test]
+    fn append_read_since_and_topic() {
+        with_home("read", || {
+            let now = 1_700_000_000_000i64;
+            let a = append("", "build", "pc-a/a1", "build is green", now).unwrap();
+            let b = append("", "review", "pc-a/a2", "please review", now + 1).unwrap();
+            let c = append("", "build", "pc-b/a1", "linux build green", now + 2).unwrap();
+            assert_eq!(a.seq, 1);
+            assert_eq!(b.seq, 2);
+            assert_eq!(c.seq, 3);
+            assert_eq!(head_seq(), 3);
+            assert_eq!(read(None, 0, 0).len(), 3);
+            assert_eq!(read(Some("build"), 0, 0).len(), 2);
+            assert_eq!(read(Some("BUILD"), 0, 0).len(), 2);
+            assert_eq!(read(None, 1, 0).len(), 2);
+            assert_eq!(read(Some("build"), 1, 0).len(), 1);
+            assert_eq!(read(None, 0, 2).len(), 2);
+            assert_eq!(read(None, 0, 2)[0].seq, 2);
+            // Duplicate id is refused; a new id with the same text is fine.
+            assert!(append(&a.id, "build", "pc-a/a1", "dup", now + 3).is_err());
+            // Empty text and bad topic are refused.
+            assert!(append("", "build", "pc-a/a1", "   ", now + 4).is_err());
+            assert!(append("", "!!!", "pc-a/a1", "x", now + 4).is_err());
+            assert_eq!(clean_topic(" Build-2 ").unwrap(), "build-2");
+            assert_eq!(clean_topic("a".repeat(80).as_str()).unwrap().len(), MAX_TOPIC_CHARS);
+        });
+    }
+
+    #[test]
+    fn wait_returns_new_events_and_times_out() {
+        with_home("wait", || {
+            let now = 1_700_000_000_000i64;
+            let first = append("", "general", "pc-a/a1", "one", now).unwrap();
+            // Nothing new: wait times out quickly.
+            let t0 = std::time::Instant::now();
+            let none = wait(Some("general"), first.seq, 200);
+            assert!(none.is_empty());
+            assert!(t0.elapsed().as_millis() >= 150);
+            // A poster thread adds an event while wait blocks.
+            let h = std::thread::spawn(move || {
+                std::thread::sleep(std::time::Duration::from_millis(250));
+                append("", "general", "pc-b/a1", "two", now + 1).unwrap()
+            });
+            let got = wait(Some("general"), first.seq, 3000);
+            let posted = h.join().unwrap();
+            assert_eq!(got.len(), 1);
+            assert_eq!(got[0].id, posted.id);
+            assert_eq!(got[0].text, "two");
+            // A different topic does not wake a topic wait.
+            let h = std::thread::spawn(move || {
+                std::thread::sleep(std::time::Duration::from_millis(150));
+                append("", "other", "pc-b/a1", "three", now + 2).unwrap()
+            });
+            let none = wait(Some("general"), posted.seq, 500);
+            let _ = h.join().unwrap();
+            assert!(none.is_empty());
+        });
+    }
+
+    #[test]
+    fn rate_limit_and_cap() {
+        with_home("limits", || {
+            let now = 1_700_000_000_000i64;
+            for i in 0..BUS_RATE_PER_MIN {
+                append("", "general", "pc-a/a1", &format!("m{}", i), now + i as i64).unwrap();
+            }
+            let err = append("", "general", "pc-a/a1", "too many", now + 100).unwrap_err();
+            assert!(err.contains("rate limit"), "{}", err);
+            // Another sender is not blocked.
+            append("", "general", "pc-a/a2", "from a2", now + 100).unwrap();
+            // After a minute the first sender can post again.
+            append("", "general", "pc-a/a1", "later", now + 61_000).unwrap();
+            // The cap keeps the newest events.
+            for i in 0..(MAX_BUS_EVENTS + 5) {
+                append(
+                    "",
+                    "general",
+                    &format!("pc-b/a{}", i % 4 + 1),
+                    &format!("e{}", i),
+                    now + 200_000 + i as i64 * 61_000,
+                )
+                .unwrap();
+            }
+            let evs = events();
+            assert_eq!(evs.len(), MAX_BUS_EVENTS);
+            assert_eq!(evs.last().unwrap().text, format!("e{}", MAX_BUS_EVENTS + 4));
+        });
+    }
+}
diff -ruN a/src/config.rs b/src/config.rs
--- a/src/config.rs	2026-12-18 00:31:01.606397200 -0500
+++ b/src/config.rs	2026-12-18 00:31:01.620699300 -0500
@@ -110,6 +110,8 @@
     pub peers: Vec<String>,
     /// PCs the user removed by hand (address or beacon id); LAN discovery will not add them again.
     pub removed_peers: Vec<String>,
+    /// Pair with other BuffDeck PCs on the LAN automatically (no code). Off: manual pairing only.
+    pub auto_pair: bool,
     pub profile_names: Vec<String>,
     /// Account slots that are on. Accounts 1 and 2 are on by default; accounts 3
     /// and 4 are opt-in (off, greyed out). At most `MAX_ENABLED_ACCOUNTS` are on.
@@ -191,6 +193,7 @@
             fleet_port: DEFAULT_FLEET_PORT,
             peers: Vec::new(),
             removed_peers: Vec::new(),
+            auto_pair: true,
             profile_names: Vec::new(),
             enabled_accounts: default_enabled_accounts(),
             locked_account: None,
diff -ruN a/src/control.rs b/src/control.rs
--- a/src/control.rs	2026-12-18 00:31:01.689380600 -0500
+++ b/src/control.rs	2026-12-18 00:31:01.703240600 -0500
@@ -2361,6 +2361,7 @@
                 key_hex: peers::key_to_hex(&key),
                 trust: peers::TrustLevel::Messages,
                 paired_at: now,
+                ..Default::default()
             },
         );
         if let Err(e) = peers::save_peers(&list) {
@@ -2378,6 +2379,157 @@
         )
     }
 
+    /// Local fleet address (LAN IP and fleet port) for auto-pair requests.
+    fn local_addr(&self, settings: &config::Settings) -> String {
+        let ip = config::local_ip().unwrap_or_else(|| "127.0.0.1".into());
+        format!("{}:{}", ip, settings.fleet_port)
+    }
+
+    /// `POST /pair/auto`: a BuffDeck PC on the LAN asks to pair without a code.
+    /// The sender must prove it is the BuffDeck instance at `addr` (its `/fleet`
+    /// snapshot carries the same beacon id) and the TCP source must match that
+    /// address. With `key_hex` the sender offers a fresh 256-bit key; without it
+    /// the sender asks this PC to start the exchange (lower beacon id starts).
+    pub fn handle_pair_auto(&self, body: &str, remote_ip: &str) -> (u16, Value) {
+        #[derive(Deserialize)]
+        struct AutoIn {
+            #[serde(default)]
+            name: String,
+            #[serde(default)]
+            beacon_id: String,
+            #[serde(default)]
+            addr: String,
+            #[serde(default)]
+            key_hex: String,
+        }
+        let Ok(i) = serde_json::from_str::<AutoIn>(body) else {
+            return (400, err_json("bad auto-pair JSON"));
+        };
+        let settings = config::load_settings();
+        if !settings.auto_pair {
+            return (403, err_json("auto-pair is off on this PC"));
+        }
+        let beacon = i.beacon_id.trim();
+        if beacon.is_empty() || beacon.len() > 128 {
+            return (400, err_json("bad beacon id"));
+        }
+        let addr = i.addr.trim();
+        let Some((host, _port)) = addr.rsplit_once(':') else {
+            return (400, err_json("bad address"));
+        };
+        if host != remote_ip {
+            return (403, err_json("address does not match the sender"));
+        }
+        let own_beacon = config::beacon_id();
+        if beacon == own_beacon {
+            return (400, err_json("cannot pair with this PC"));
+        }
+        // Verify the sender: its /fleet snapshot must report the same beacon id.
+        let Ok(snap) = crate::fleet::fetch_snapshot(addr) else {
+            return (403, err_json("could not verify the sender"));
+        };
+        if snap.beacon_id != beacon {
+            return (403, err_json("sender beacon id does not match"));
+        }
+        let peer_name: String = {
+            let n = if !snap.machine_name.trim().is_empty() {
+                snap.machine_name.trim()
+            } else if !i.name.trim().is_empty() {
+                i.name.trim()
+            } else {
+                "peer"
+            };
+            n.chars().take(40).collect()
+        };
+        if settings
+            .removed_peers
+            .iter()
+            .any(|x| x == beacon || x == addr || x.eq_ignore_ascii_case(&peer_name))
+        {
+            return (403, err_json("this PC was removed on this PC"));
+        }
+        let key_hex = i.key_hex.trim();
+        if key_hex.is_empty() {
+            // Pair request: only the PC with the lower beacon id starts the key exchange.
+            if own_beacon.as_str() >= beacon {
+                return (200, json!({"ok": true, "ignored": true}));
+            }
+            let mut list = peers::load_peers();
+            let existing = peers::find_peer(&list, &peer_name).cloned();
+            if let Some(existing) = &existing
+                && !existing.auto
+            {
+                return (403, err_json("already paired by hand"));
+            }
+            let key_hex = match &existing {
+                Some(e) => e.key_hex.clone(),
+                None => {
+                    let key_hex = peers::key_to_hex(&peers::random_key());
+                    peers::upsert_peer(
+                        &mut list,
+                        peers::Peer {
+                            name: peer_name.clone(),
+                            key_hex: key_hex.clone(),
+                            trust: peers::TrustLevel::Messages,
+                            paired_at: now_ms(),
+                            auto: true,
+                            beacon_id: beacon.to_string(),
+                        },
+                    );
+                    if let Err(e) = peers::save_peers(&list) {
+                        return (500, err_json(&format!("could not save peers.json: {}", e)));
+                    }
+                    key_hex
+                }
+            };
+            let body = json!({
+                "name": self.local_pc_name(),
+                "beacon_id": own_beacon,
+                "addr": self.local_addr(&settings),
+                "key_hex": key_hex,
+            })
+            .to_string();
+            let url = format!("http://{}/pair/auto", addr);
+            match post_json_plain(&url, &body, 3000) {
+                Ok((200, _)) => {
+                    bd_log!(info, "control", "auto-paired with {}", peer_name);
+                    (200, json!({"ok": true, "name": self.local_pc_name()}))
+                }
+                Ok((st, _)) => (
+                    502,
+                    err_json(&format!("sender refused the key (HTTP {})", st)),
+                ),
+                Err(e) => (502, err_json(&format!("could not send the key: {}", e))),
+            }
+        } else {
+            let Some(key) = peers::key_from_hex(key_hex) else {
+                return (400, err_json("bad key"));
+            };
+            let mut list = peers::load_peers();
+            if let Some(existing) = peers::find_peer(&list, &peer_name)
+                && !existing.auto
+            {
+                return (403, err_json("already paired by hand"));
+            }
+            peers::upsert_peer(
+                &mut list,
+                peers::Peer {
+                    name: peer_name.clone(),
+                    key_hex: peers::key_to_hex(&key),
+                    trust: peers::TrustLevel::Messages,
+                    paired_at: now_ms(),
+                    auto: true,
+                    beacon_id: beacon.to_string(),
+                },
+            );
+            if let Err(e) = peers::save_peers(&list) {
+                return (500, err_json(&format!("could not save peers.json: {}", e)));
+            }
+            bd_log!(info, "control", "auto-paired with {}", peer_name);
+            (200, json!({"ok": true, "name": self.local_pc_name()}))
+        }
+    }
+
     /// Pair with another PC by entering the code it shows (CONFIG → FLEET or
     /// `buffdeck-msg pair <pc> <code>`).
     pub fn pair_with(&self, pc: &str, code: &str) -> Value {
@@ -2433,6 +2585,7 @@
                         key_hex: peers::key_to_hex(&key),
                         trust: peers::TrustLevel::Messages,
                         paired_at: now_ms(),
+                        ..Default::default()
                     },
                 );
                 match peers::save_peers(&list) {
@@ -2471,6 +2624,199 @@
         json!({"ok": true, "removed": removed})
     }
 
+    /// `POST /ctl/mail-send`: passive mail to local accounts and/or paired PCs.
+    /// It never starts a chat or types a prompt; the target reads it with
+    /// `buffdeck-msg mail read` during its own turn.
+    pub fn handle_mail_send(&self, to_raw: &str, text: &str, from_slot: Option<usize>) -> Value {
+        let text = truncate_chars(&collapse_text(text), crate::mail::MAX_MAIL_CHARS);
+        if text.is_empty() {
+            return err_json("missing mail text");
+        }
+        let targets: Vec<String> = to_raw
+            .split(',')
+            .map(|s| s.trim().to_string())
+            .filter(|s| !s.is_empty())
+            .collect();
+        if targets.is_empty() {
+            return err_json("missing target (a1..a4 or <pc>/aN)");
+        }
+        let (local_name, routes) = {
+            let Ok(g) = self.inner.lock() else {
+                return err_json("state error");
+            };
+            (g.routes.pc_name.clone(), g.routes.clone())
+        };
+        let local_name = if local_name.trim().is_empty() {
+            config::hostname()
+        } else {
+            local_name.trim().to_string()
+        };
+        let from_tail = from_slot
+            .map(crate::mail::slot_tag)
+            .unwrap_or_else(|| "user".into());
+        let from_label = format!("{}/{}", local_name, from_tail);
+        let settings = config::load_settings();
+        let mut sent: Vec<Value> = Vec::new();
+        let mut errors: Vec<String> = Vec::new();
+        for t in &targets {
+            if let Some((pc, acct)) = t.split_once('/') {
+                let pc = pc.trim();
+                let acct = acct.trim();
+                let Some(peer) = routes.peers.iter().find(|p| {
+                    p.name.eq_ignore_ascii_case(pc) || p.hostname.eq_ignore_ascii_case(pc)
+                }) else {
+                    errors.push(format!(
+                        "unknown PC {} (add it to PEERS or turn on SHARE ON LAN)",
+                        pc
+                    ));
+                    continue;
+                };
+                let Some(slot) = crate::mail::parse_slot(acct).or_else(|| {
+                    peer.accounts
+                        .iter()
+                        .find(|a| a.name.eq_ignore_ascii_case(acct))
+                        .map(|a| a.slot)
+                }) else {
+                    errors.push(format!("{} has no account {}", pc, acct));
+                    continue;
+                };
+                let body = json!({
+                    "from": from_tail,
+                    "slot": slot,
+                    "text": text,
+                })
+                .to_string();
+                let url = format!("http://{}/mail", peer.addr);
+                match signed_post_json(&url, &body, 4000, &peer.name, &local_name) {
+                    Ok(_) => sent.push(json!({"to": t, "ok": true})),
+                    Err(e) => errors.push(format!("{}: {}", t, e)),
+                }
+            } else {
+                let slot = crate::mail::parse_slot(t).or_else(|| {
+                    routes
+                        .accounts
+                        .iter()
+                        .find(|a| a.name.eq_ignore_ascii_case(t))
+                        .map(|a| a.slot)
+                });
+                let Some(slot) = slot else {
+                    errors.push(format!("unknown target {} (use a1..a4 or <pc>/aN)", t));
+                    continue;
+                };
+                if !settings.account_on(slot) || settings.account_locked(slot) {
+                    errors.push(format!("a{} is off or locked", slot + 1));
+                    continue;
+                }
+                match crate::mail::deliver(&from_label, slot, &text, now_ms()) {
+                    Ok(m) => sent.push(json!({"to": t, "ok": true, "id": m.id})),
+                    Err(e) => errors.push(format!("{}: {}", t, e)),
+                }
+            }
+        }
+        if sent.is_empty() {
+            return err_json(&errors.join("; "));
+        }
+        json!({"ok": true, "sent": sent, "errors": errors})
+    }
+
+    /// `POST /ctl/mail-read`: unread mail for one slot (or all slots). Marks it
+    /// read unless `peek` is true.
+    pub fn handle_mail_read(&self, slot: Option<usize>, peek: bool) -> Value {
+        let list = crate::mail::unread(slot);
+        let ids: Vec<String> = list.iter().map(|m| m.id.clone()).collect();
+        if !peek && !ids.is_empty() {
+            crate::mail::mark_read(&ids, now_ms());
+        }
+        json!({"ok": true, "messages": list, "count": list.len()})
+    }
+
+    /// `POST /ctl/mail-status`: unread mail count per slot.
+    pub fn handle_mail_status(&self) -> Value {
+        let counts = crate::mail::unread_counts();
+        let slots: Vec<Value> = counts
+            .iter()
+            .enumerate()
+            .map(|(s, n)| json!({"slot": s, "tag": crate::mail::slot_tag(s), "unread": n}))
+            .collect();
+        let total: usize = counts.iter().sum();
+        json!({"ok": true, "slots": slots, "total": total})
+    }
+
+    /// `POST /ctl/bus-post`: append one event to the shared bus and push it to
+    /// paired PCs (best effort). No chat start, no prompt, no LLM call.
+    pub fn handle_bus_post(&self, topic: &str, text: &str, from_slot: Option<usize>) -> Value {
+        let (local_name, routes) = {
+            let Ok(g) = self.inner.lock() else {
+                return err_json("state error");
+            };
+            (g.routes.pc_name.clone(), g.routes.clone())
+        };
+        let local_name = if local_name.trim().is_empty() {
+            config::hostname()
+        } else {
+            local_name.trim().to_string()
+        };
+        let from_tail = from_slot
+            .map(crate::mail::slot_tag)
+            .unwrap_or_else(|| "user".into());
+        let from_label = format!("{}/{}", local_name, from_tail);
+        let at = now_ms();
+        let ev = match crate::bus::append("", topic, &from_label, text, at) {
+            Ok(ev) => ev,
+            Err(e) => return err_json(&e),
+        };
+        // Push to paired peers (best effort; a failure does not undo the post).
+        let mut pushed: Vec<String> = Vec::new();
+        let mut errors: Vec<String> = Vec::new();
+        let list = peers::load_peers();
+        for p in &routes.peers {
+            if peers::find_peer(&list, &p.name).is_none() {
+                continue;
+            }
+            let body = json!({
+                "id": ev.id,
+                "topic": ev.topic,
+                "from": from_tail,
+                "text": ev.text,
+                "at": ev.at,
+            })
+            .to_string();
+            let url = format!("http://{}/bus", p.addr);
+            match signed_post_json(&url, &body, 2500, &p.name, &local_name) {
+                Ok(_) => pushed.push(p.name.clone()),
+                Err(e) => errors.push(format!("{}: {}", p.name, e)),
+            }
+        }
+        json!({"ok": true, "event": ev, "pushed": pushed, "errors": errors})
+    }
+
+    /// `POST /ctl/bus-read`: events after `since`, optionally filtered by topic.
+    pub fn handle_bus_read(&self, topic: Option<&str>, since: u64, limit: usize) -> Value {
+        let evs = crate::bus::read(topic, since, limit);
+        json!({"ok": true, "events": evs, "head": crate::bus::head_seq()})
+    }
+
+    /// `POST /ctl/bus-wait`: block until a matching event arrives or the timeout ends.
+    pub fn handle_bus_wait(&self, topic: Option<&str>, since: u64, timeout_ms: u64) -> Value {
+        let evs = crate::bus::wait(topic, since, timeout_ms);
+        let timed_out = evs.is_empty();
+        json!({"ok": true, "events": evs, "head": crate::bus::head_seq(), "timed_out": timed_out})
+    }
+
+    /// `POST /ctl/bus-status`: event count per topic and the head sequence.
+    pub fn handle_bus_status(&self) -> Value {
+        let evs = crate::bus::events();
+        let mut topics: std::collections::BTreeMap<String, usize> = std::collections::BTreeMap::new();
+        for e in &evs {
+            *topics.entry(e.topic.clone()).or_insert(0) += 1;
+        }
+        let list: Vec<Value> = topics
+            .into_iter()
+            .map(|(t, n)| json!({"topic": t, "count": n}))
+            .collect();
+        json!({"ok": true, "total": evs.len(), "head": crate::bus::head_seq(), "topics": list})
+    }
+
     /// Verify a signed `/msg` or `/msg-reply` request from a paired peer.
     fn verify_peer_request(
         &self,
@@ -2558,6 +2904,8 @@
         let out = match path {
             "/msg" => self.handle_remote_msg(body),
             "/msg-reply" => self.handle_remote_reply(body),
+            "/mail" => self.handle_remote_mail(&peer, body),
+            "/bus" => self.handle_remote_bus(&peer, body),
             "/ctl-action" => self.handle_remote_action(&peer, body),
             _ => return (404, err_json("not found")),
         };
@@ -2835,6 +3183,77 @@
         json!({"ok": true, "id": id})
     }
 
+    /// `POST /mail` on this PC's fleet server: passive mail from a paired PC.
+    /// It is stored in the local mailbox; it never starts a chat or types a prompt.
+    pub fn handle_remote_mail(&self, peer: &str, body: &str) -> Value {
+        #[derive(Deserialize)]
+        struct MailIn {
+            #[serde(default)]
+            from: String,
+            #[serde(default)]
+            slot: usize,
+            #[serde(default)]
+            text: String,
+        }
+        let Ok(m) = serde_json::from_str::<MailIn>(body) else {
+            return err_json("bad mail JSON");
+        };
+        if m.slot >= MAX_PROFILES {
+            return err_json("bad account slot");
+        }
+        let settings = config::load_settings();
+        if !settings.account_on(m.slot) || settings.account_locked(m.slot) {
+            return json!({
+                "ok": false,
+                "forbidden": true,
+                "error": format!("a{} is off or locked on this PC", m.slot + 1),
+            });
+        }
+        let from_tail: String = if m.from.trim().is_empty() {
+            "agent".into()
+        } else {
+            m.from.trim().chars().take(64).collect()
+        };
+        let from = format!("{}/{}", peer.trim(), from_tail);
+        match crate::mail::deliver(&from, m.slot, &m.text, now_ms()) {
+            Ok(msg) => json!({"ok": true, "id": msg.id}),
+            Err(e) => err_json(&e),
+        }
+    }
+
+    /// `POST /bus` on this PC's fleet server: one bus event from a paired PC.
+    /// It is appended to the local bus; it never starts a chat or types a prompt.
+    pub fn handle_remote_bus(&self, peer: &str, body: &str) -> Value {
+        #[derive(Deserialize)]
+        struct BusIn {
+            #[serde(default)]
+            id: String,
+            #[serde(default)]
+            topic: String,
+            #[serde(default)]
+            from: String,
+            #[serde(default)]
+            text: String,
+            #[serde(default)]
+            at: i64,
+        }
+        let Ok(m) = serde_json::from_str::<BusIn>(body) else {
+            return err_json("bad bus JSON");
+        };
+        let from_tail: String = if m.from.trim().is_empty() {
+            "agent".into()
+        } else {
+            m.from.trim().chars().take(64).collect()
+        };
+        let from = format!("{}/{}", peer.trim(), from_tail);
+        let at = if m.at > 0 { m.at } else { now_ms() };
+        match crate::bus::append(&m.id, &m.topic, &from, &m.text, at) {
+            Ok(ev) => json!({"ok": true, "seq": ev.seq, "id": ev.id}),
+            Err(e) if e.contains("duplicate") => json!({"ok": true, "duplicate": true}),
+            Err(e) => err_json(&e),
+        }
+    }
+
     /// `POST /msg-reply` on this PC's fleet server: a reply from another PC.
     /// Callers go through [`Control::handle_fleet_post`], which verifies the signature.
     pub fn handle_remote_reply(&self, body: &str) -> Value {
@@ -5402,6 +5821,67 @@
     Ok(b)
 }
 
+/// Auto-pair with a LAN peer without a code. The PC with the lower beacon id
+/// offers a fresh 256-bit key; the other PC asks it to start. The receiver
+/// verifies the sender through its `/fleet` snapshot before it stores the key.
+/// Returns Ok(true) when this PC stored the peer, Ok(false) when it only asked
+/// the other PC to start.
+pub fn auto_pair_initiate(
+    addr: &str,
+    peer_name: &str,
+    peer_beacon: &str,
+    own_name: &str,
+    own_beacon: &str,
+    own_addr: &str,
+) -> Result<bool, String> {
+    let lower = own_beacon < peer_beacon;
+    let key_hex = if lower {
+        peers::key_to_hex(&peers::random_key())
+    } else {
+        String::new()
+    };
+    let body = json!({
+        "name": own_name,
+        "beacon_id": own_beacon,
+        "addr": own_addr,
+        "key_hex": key_hex,
+    })
+    .to_string();
+    let url = format!("http://{}/pair/auto", addr.trim());
+    let (status, resp) = post_json_plain(&url, &body, 3000)?;
+    if status != 200 {
+        let msg = serde_json::from_str::<Value>(&resp)
+            .ok()
+            .and_then(|v| v.get("error").and_then(|e| e.as_str()).map(String::from))
+            .unwrap_or_else(|| format!("peer returned HTTP {}", status));
+        return Err(msg);
+    }
+    if !lower {
+        return Ok(false);
+    }
+    let name = serde_json::from_str::<Value>(&resp)
+        .ok()
+        .and_then(|v| v.get("name").and_then(|n| n.as_str()).map(String::from))
+        .map(|s| s.trim().chars().take(40).collect::<String>())
+        .filter(|s| !s.is_empty())
+        .unwrap_or_else(|| peer_name.trim().chars().take(40).collect());
+    let mut list = peers::load_peers();
+    peers::upsert_peer(
+        &mut list,
+        peers::Peer {
+            name: name.clone(),
+            key_hex,
+            trust: peers::TrustLevel::Messages,
+            paired_at: now_ms(),
+            auto: true,
+            beacon_id: peer_beacon.to_string(),
+        },
+    );
+    peers::save_peers(&list)?;
+    bd_log!(info, "control", "auto-paired with {}", name);
+    Ok(true)
+}
+
 /// Move an old shared `msg_key` from settings into `peers.json` as the paired peer
 /// `legacy` (one time), then clear it from settings. Returns true when settings
 /// changed and should be saved. No key material is logged.
@@ -5419,6 +5899,7 @@
                 key_hex: peers::key_to_hex(&peers::legacy_key(&key)),
                 trust: peers::TrustLevel::Messages,
                 paired_at: now_ms(),
+                ..Default::default()
             },
         );
         if let Err(e) = peers::save_peers(&list) {
@@ -6086,6 +6567,119 @@
             };
             write_http(&mut stream, status, "application/json", &out.to_string());
         }
+        ("POST", "/ctl/mail-send") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let to = v.get("to").and_then(|x| x.as_str()).unwrap_or("");
+            let text = v.get("text").and_then(|x| x.as_str()).unwrap_or("");
+            let from_slot = v
+                .get("from_slot")
+                .and_then(|x| x.as_u64())
+                .map(|n| n as usize)
+                .filter(|n| *n < MAX_PROFILES);
+            let out = ctl.handle_mail_send(to, text, from_slot);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/mail-read") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let slot = v
+                .get("slot")
+                .and_then(|x| x.as_u64())
+                .map(|n| n as usize)
+                .filter(|n| *n < MAX_PROFILES);
+            let peek = v.get("peek").and_then(|x| x.as_bool()).unwrap_or(false);
+            let out = ctl.handle_mail_read(slot, peek);
+            write_http(&mut stream, 200, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/mail-status") => {
+            let out = ctl.handle_mail_status();
+            write_http(&mut stream, 200, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/bus-post") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let topic = v.get("topic").and_then(|x| x.as_str()).unwrap_or("");
+            let text = v.get("text").and_then(|x| x.as_str()).unwrap_or("");
+            let from_slot = v
+                .get("from_slot")
+                .and_then(|x| x.as_u64())
+                .map(|n| n as usize)
+                .filter(|n| *n < MAX_PROFILES);
+            let out = ctl.handle_bus_post(topic, text, from_slot);
+            let status = if out.get("ok").and_then(|b| b.as_bool()) == Some(true) {
+                200
+            } else {
+                400
+            };
+            write_http(&mut stream, status, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/bus-read") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let topic = v.get("topic").and_then(|x| x.as_str());
+            let since = v.get("since").and_then(|x| x.as_u64()).unwrap_or(0);
+            let limit = v.get("limit").and_then(|x| x.as_u64()).unwrap_or(0) as usize;
+            let out = ctl.handle_bus_read(topic, since, limit);
+            write_http(&mut stream, 200, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/bus-wait") => {
+            let Ok(v) = serde_json::from_str::<Value>(&req.body) else {
+                write_http(
+                    &mut stream,
+                    400,
+                    "application/json",
+                    &err_json("bad JSON").to_string(),
+                );
+                return;
+            };
+            let topic = v.get("topic").and_then(|x| x.as_str());
+            let since = v.get("since").and_then(|x| x.as_u64()).unwrap_or(0);
+            let timeout_ms = v
+                .get("timeout_ms")
+                .and_then(|x| x.as_u64())
+                .unwrap_or(60_000)
+                .min(900_000);
+            let out = ctl.handle_bus_wait(topic, since, timeout_ms);
+            write_http(&mut stream, 200, "application/json", &out.to_string());
+        }
+        ("POST", "/ctl/bus-status") => {
+            let out = ctl.handle_bus_status();
+            write_http(&mut stream, 200, "application/json", &out.to_string());
+        }
         ("POST", "/ctl/pair-show") => {
             let out = ctl.handle_pair_show();
             write_http(&mut stream, 200, "application/json", &out.to_string());
@@ -6192,6 +6786,7 @@
                 key_hex: peers::key_to_hex(key),
                 trust: peers::TrustLevel::Messages,
                 paired_at: 1,
+                ..Default::default()
             },
         );
         peers::save_peers(&list).unwrap();
@@ -9004,4 +9599,190 @@
         );
         let _ = fs::remove_dir_all(&home);
     }
+
+    #[test]
+    fn auto_pair_initiate_offers_key_and_stores_peer() {
+        let _guard = lock_env();
+        let home = format!("/tmp/bd_ctl_autopair_{}", std::process::id());
+        let _ = fs::remove_dir_all(&home);
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let listener = TcpListener::bind(("127.0.0.1", 0)).unwrap();
+        let port = listener.local_addr().unwrap().port();
+        let peer = thread::spawn(move || {
+            let (mut s, _) = listener.accept().unwrap();
+            let _ = s.set_read_timeout(Some(Duration::from_millis(3000)));
+            let req = read_http_request(&mut s, 64 * 1024).unwrap();
+            write_http(
+                &mut s,
+                200,
+                "application/json",
+                r#"{"ok":true,"name":"FAKE-PC"}"#,
+            );
+            req
+        });
+        let addr = format!("127.0.0.1:{}", port);
+        let r = auto_pair_initiate(
+            &addr,
+            "FAKE-PC",
+            "bd-ffffffffffffffff",
+            "pc-a",
+            "bd-0000000000000001",
+            "127.0.0.1:8791",
+        );
+        assert_eq!(r, Ok(true));
+        let req = peer.join().unwrap();
+        assert_eq!(req.path, "/pair/auto");
+        let body: Value = serde_json::from_str(&req.body).unwrap();
+        assert_eq!(body["beacon_id"], "bd-0000000000000001");
+        assert_eq!(body["addr"], "127.0.0.1:8791");
+        let key_hex = body["key_hex"].as_str().unwrap();
+        assert_eq!(key_hex.len(), 64);
+        let list = peers::load_peers();
+        let p = peers::find_peer(&list, "FAKE-PC").expect("peer saved");
+        assert!(p.auto);
+        assert_eq!(p.key_hex, key_hex);
+        assert_eq!(p.beacon_id, "bd-ffffffffffffffff");
+        // Higher beacon id only asks the other PC to start: no key, no peer saved.
+        let listener = TcpListener::bind(("127.0.0.1", 0)).unwrap();
+        let port = listener.local_addr().unwrap().port();
+        let peer = thread::spawn(move || {
+            let (mut s, _) = listener.accept().unwrap();
+            let _ = s.set_read_timeout(Some(Duration::from_millis(3000)));
+            let req = read_http_request(&mut s, 64 * 1024).unwrap();
+            write_http(
+                &mut s,
+                200,
+                "application/json",
+                r#"{"ok":true,"ignored":true}"#,
+            );
+            req
+        });
+        let addr = format!("127.0.0.1:{}", port);
+        let r = auto_pair_initiate(
+            &addr,
+            "FAKE-PC2",
+            "bd-0000000000000001",
+            "pc-a",
+            "bd-ffffffffffffffff",
+            "127.0.0.1:8791",
+        );
+        assert_eq!(r, Ok(false));
+        let req = peer.join().unwrap();
+        let body: Value = serde_json::from_str(&req.body).unwrap();
+        assert_eq!(body["key_hex"], "");
+        assert!(peers::find_peer(&peers::load_peers(), "FAKE-PC2").is_none());
+        let _ = fs::remove_dir_all(&home);
+    }
+
+    #[test]
+    fn pair_auto_rejects_bad_input() {
+        let _guard = lock_env();
+        let home = format!("/tmp/bd_ctl_autopair_bad_{}", std::process::id());
+        let _ = fs::remove_dir_all(&home);
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let ctl = Control::start();
+        let (st, _) = ctl.handle_pair_auto("not json", "127.0.0.1");
+        assert_eq!(st, 400);
+        let (st, _) = ctl.handle_pair_auto(
+            r#"{"beacon_id":"bd-1","addr":"127.0.0.1:1"}"#,
+            "10.0.0.9",
+        );
+        assert_eq!(st, 403);
+        let (st, _) = ctl.handle_pair_auto(
+            r#"{"beacon_id":"","addr":"127.0.0.1:1"}"#,
+            "127.0.0.1",
+        );
+        assert_eq!(st, 400);
+        let (st, _) = ctl.handle_pair_auto(
+            r#"{"beacon_id":"bd-1","addr":"nope"}"#,
+            "127.0.0.1",
+        );
+        assert_eq!(st, 400);
+        let _ = fs::remove_dir_all(&home);
+    }
+
+    #[test]
+    fn mail_send_and_read_through_control() {
+        let _guard = lock_env();
+        let home = format!("/tmp/bd_ctl_mail_{}", std::process::id());
+        let _ = fs::remove_dir_all(&home);
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let ctl = Control::start();
+        ctl.set_routes(test_routes());
+        // test_routes has accounts 0, 1, 2; settings default has 0 and 1 on.
+        let r = ctl.handle_mail_send("a2", "note for beta", Some(0));
+        assert_eq!(r["ok"], true, "resp is {}", r);
+        let r = ctl.handle_mail_send("a3", "off account", Some(0));
+        assert_eq!(r["ok"], false, "off account must be refused: {}", r);
+        let r = ctl.handle_mail_status();
+        assert_eq!(r["total"], 1);
+        let r = ctl.handle_mail_read(Some(1), true);
+        assert_eq!(r["count"], 1);
+        assert_eq!(r["messages"][0]["text"], "note for beta");
+        assert_eq!(r["messages"][0]["from"], "pc-a/a1");
+        // peek did not mark it read
+        assert_eq!(ctl.handle_mail_status()["total"], 1);
+        let r = ctl.handle_mail_read(Some(1), false);
+        assert_eq!(r["count"], 1);
+        assert_eq!(ctl.handle_mail_status()["total"], 0);
+        // Signed remote mail from a paired peer lands in the local mailbox.
+        save_test_peer("PC-B", &TEST_PEER_KEY);
+        let body = json!({"from": "a2", "slot": 0, "text": "from linux"}).to_string();
+        let ts = now_ms();
+        let headers = signed_headers("PC-B", &TEST_PEER_KEY, "POST", "/mail", ts, "n-mail-1", &body);
+        let (st, out) = ctl.handle_fleet_post("/mail", &headers, &body);
+        assert_eq!(st, 200, "resp is {}", out);
+        let r = ctl.handle_mail_read(Some(0), false);
+        assert_eq!(r["count"], 1);
+        assert_eq!(r["messages"][0]["from"], "PC-B/a2");
+        assert_eq!(r["messages"][0]["text"], "from linux");
+        let _ = fs::remove_dir_all(&home);
+    }
+
+    #[test]
+    fn bus_post_read_wait_and_remote() {
+        let _guard = lock_env();
+        let home = format!("/tmp/bd_ctl_bus_{}", std::process::id());
+        let _ = fs::remove_dir_all(&home);
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let ctl = Control::start();
+        ctl.set_routes(test_routes());
+        let r = ctl.handle_bus_post("build", "windows build green", Some(0));
+        assert_eq!(r["ok"], true, "resp is {}", r);
+        assert_eq!(r["event"]["seq"], 1);
+        assert_eq!(r["event"]["from"], "pc-a/a1");
+        let r = ctl.handle_bus_read(Some("build"), 0, 0);
+        assert_eq!(r["events"].as_array().unwrap().len(), 1);
+        assert_eq!(r["head"], 1);
+        // wait with since=1 times out quickly when nothing new arrives.
+        let r = ctl.handle_bus_wait(Some("build"), 1, 150);
+        assert_eq!(r["timed_out"], true);
+        // Signed remote bus event from a paired peer lands in the local bus.
+        save_test_peer("PC-B", &TEST_PEER_KEY);
+        let body = json!({
+            "id": "ev-remote-1",
+            "topic": "build",
+            "from": "a2",
+            "text": "linux build green",
+            "at": now_ms()
+        })
+        .to_string();
+        let ts = now_ms();
+        let headers = signed_headers("PC-B", &TEST_PEER_KEY, "POST", "/bus", ts, "n-bus-1", &body);
+        let (st, out) = ctl.handle_fleet_post("/bus", &headers, &body);
+        assert_eq!(st, 200, "resp is {}", out);
+        let r = ctl.handle_bus_read(Some("build"), 1, 0);
+        assert_eq!(r["events"].as_array().unwrap().len(), 1);
+        assert_eq!(r["events"][0]["from"], "PC-B/a2");
+        assert_eq!(r["events"][0]["text"], "linux build green");
+        // Duplicate remote event is accepted but not stored twice.
+        let ts2 = now_ms();
+        let headers2 = signed_headers("PC-B", &TEST_PEER_KEY, "POST", "/bus", ts2, "n-bus-2", &body);
+        let (st, out) = ctl.handle_fleet_post("/bus", &headers2, &body);
+        assert_eq!(st, 200, "resp is {}", out);
+        assert_eq!(out["duplicate"], true);
+        let r = ctl.handle_bus_status();
+        assert_eq!(r["total"], 2);
+        let _ = fs::remove_dir_all(&home);
+    }
 }
diff -ruN a/src/fleet.rs b/src/fleet.rs
--- a/src/fleet.rs	2026-12-18 00:31:01.657719100 -0500
+++ b/src/fleet.rs	2026-12-18 00:31:01.676335200 -0500
@@ -296,10 +296,11 @@
         thread::spawn(move || {
             while !s_down.load(Ordering::Relaxed) {
                 match listener.accept() {
-                    Ok((stream, _addr)) => {
+                    Ok((stream, addr)) => {
                         let snap = s_snap.clone();
                         let ctl = ctl.clone();
-                        thread::spawn(move || handle_fleet_conn(stream, snap, ctl));
+                        let remote_ip = addr.ip().to_string();
+                        thread::spawn(move || handle_fleet_conn(stream, remote_ip, snap, ctl));
                     }
                     Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                         thread::sleep(Duration::from_millis(40));
@@ -320,6 +321,7 @@
 
 fn handle_fleet_conn(
     mut stream: TcpStream,
+    remote_ip: String,
     snap: Arc<Mutex<String>>,
     ctl: Option<Arc<crate::control::Control>>,
 ) {
@@ -358,8 +360,11 @@
         }
         ("POST", "/msg")
         | ("POST", "/msg-reply")
+        | ("POST", "/mail")
+        | ("POST", "/bus")
         | ("POST", "/ctl-action")
-        | ("POST", "/pair/complete") => {
+        | ("POST", "/pair/complete")
+        | ("POST", "/pair/auto") => {
             // Require a JSON content type: a web page cannot send this cross-origin without
             // a CORS preflight, which this server never grants.
             let ct_ok = req
@@ -382,6 +387,7 @@
             }
             let (status, out) = match &ctl {
                 Some(c) if req.path == "/pair/complete" => c.handle_pair_complete(&req.body),
+                Some(c) if req.path == "/pair/auto" => c.handle_pair_auto(&req.body, &remote_ip),
                 Some(c) => c.handle_fleet_post(&req.path, &req.headers, &req.body),
                 None => (
                     503,
@@ -414,7 +420,7 @@
     pub snapshot: Option<MachineSnapshot>,
 }
 
-fn fetch_snapshot(addr: &str) -> Result<MachineSnapshot, String> {
+pub(crate) fn fetch_snapshot(addr: &str) -> Result<MachineSnapshot, String> {
     use std::net::ToSocketAddrs;
     let target = addr.trim();
     let sockaddr = target
diff -ruN a/src/mail.rs b/src/mail.rs
--- a/src/mail.rs	1969-12-31 19:00:00.000000000 -0500
+++ b/src/mail.rs	2026-12-18 00:31:01.916231000 -0500
@@ -0,0 +1,281 @@
+//! Passive cross-account mail: a small local mailbox shared by the accounts on
+//! this PC and synced to paired PCs over signed LAN requests.
+//!
+//! Cost model: mail never starts a chat, never types a prompt, and never calls
+//! an LLM. Delivery is a file write; an agent reads mail during its own turn
+//! with `buffdeck-msg mail read`. Nothing here can wake an idle account or
+//! spend tokens on the target account.
+
+use serde::{Deserialize, Serialize};
+use std::fs;
+use std::path::PathBuf;
+
+/// Longest mail text (one line, same limit as agent messages).
+pub const MAX_MAIL_CHARS: usize = 2000;
+/// Oldest mail is dropped above this many saved messages.
+pub const MAX_MAIL: usize = 500;
+/// A slot with this many unread messages refuses new mail until it reads some.
+pub const MAX_UNREAD_PER_SLOT: usize = 100;
+/// Most mail one sender can send in one minute.
+pub const MAIL_RATE_PER_MIN: usize = 30;
+
+#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
+pub struct MailMessage {
+    pub id: String,
+    pub from: String,
+    /// Target slot tag: "a1".."a4".
+    pub to: String,
+    pub text: String,
+    pub at: i64,
+    #[serde(default)]
+    pub read_at: i64,
+}
+
+#[derive(Clone, Debug, Default, Serialize, Deserialize)]
+struct MailFile {
+    #[serde(default)]
+    messages: Vec<MailMessage>,
+}
+
+pub fn mail_path() -> PathBuf {
+    crate::config::buffdeck_home().join("mail.json")
+}
+
+pub fn load() -> Vec<MailMessage> {
+    let Ok(text) = fs::read_to_string(mail_path()) else {
+        return Vec::new();
+    };
+    serde_json::from_str::<MailFile>(&text)
+        .map(|f| f.messages)
+        .unwrap_or_default()
+}
+
+fn save(list: &[MailMessage]) -> Result<(), String> {
+    let path = mail_path();
+    if let Some(parent) = path.parent() {
+        fs::create_dir_all(parent).map_err(|e| e.to_string())?;
+    }
+    let body = serde_json::to_string_pretty(&MailFile {
+        messages: list.to_vec(),
+    })
+    .map_err(|e| e.to_string())?;
+    let tmp = path.with_extension(format!("json.tmp.{}", std::process::id()));
+    fs::write(&tmp, body.as_bytes()).map_err(|e| e.to_string())?;
+    crate::platform::set_private(&tmp);
+    fs::rename(&tmp, &path).map_err(|e| {
+        let _ = fs::remove_file(&tmp);
+        e.to_string()
+    })
+}
+
+pub fn slot_tag(slot: usize) -> String {
+    format!("a{}", slot + 1)
+}
+
+/// Parse "a1".."a4" (case-insensitive) to a 0-based slot.
+pub fn parse_slot(tag: &str) -> Option<usize> {
+    let t = tag.trim().to_ascii_lowercase();
+    let n: usize = t.strip_prefix('a')?.parse().ok()?;
+    if (1..=crate::config::MAX_PROFILES).contains(&n) {
+        Some(n - 1)
+    } else {
+        None
+    }
+}
+
+fn new_id(now: i64) -> String {
+    let r = crate::peers::random_bytes(4);
+    let hex: String = r.iter().map(|b| format!("{:02x}", b)).collect();
+    format!("m{:x}{}", now.max(0), hex)
+}
+
+/// Store one mail for local slot `slot`. `from` is a label such as
+/// "ASUS-TUF-Z790/a1". Refuses empty text, a full slot, and a sender that
+/// sends more than `MAIL_RATE_PER_MIN` in one minute.
+pub fn deliver(from: &str, slot: usize, text: &str, now: i64) -> Result<MailMessage, String> {
+    if slot >= crate::config::MAX_PROFILES {
+        return Err("bad account slot".into());
+    }
+    let text = crate::control::truncate_chars(&crate::control::collapse_text(text), MAX_MAIL_CHARS);
+    if text.is_empty() {
+        return Err("empty mail".into());
+    }
+    let from: String = from.trim().chars().take(80).collect();
+    let mut list = load();
+    let recent = list
+        .iter()
+        .filter(|m| m.from == from && now.saturating_sub(m.at) < 60_000)
+        .count();
+    if recent >= MAIL_RATE_PER_MIN {
+        return Err(format!(
+            "mail rate limit: at most {} messages per minute from one sender",
+            MAIL_RATE_PER_MIN
+        ));
+    }
+    let to = slot_tag(slot);
+    let unread = list.iter().filter(|m| m.to == to && m.read_at == 0).count();
+    if unread >= MAX_UNREAD_PER_SLOT {
+        return Err(format!(
+            "{} has {} unread mail; read it with: buffdeck-msg mail read",
+            to, unread
+        ));
+    }
+    let msg = MailMessage {
+        id: new_id(now),
+        from,
+        to,
+        text,
+        at: now,
+        read_at: 0,
+    };
+    list.push(msg.clone());
+    // Keep the newest MAX_MAIL messages; drop read ones first.
+    while list.len() > MAX_MAIL {
+        if let Some(pos) = list.iter().position(|m| m.read_at > 0) {
+            list.remove(pos);
+        } else {
+            list.remove(0);
+        }
+    }
+    save(&list)?;
+    Ok(msg)
+}
+
+/// Unread mail for one slot, or for every slot when `slot` is None.
+pub fn unread(slot: Option<usize>) -> Vec<MailMessage> {
+    let want = slot.map(slot_tag);
+    load()
+        .into_iter()
+        .filter(|m| m.read_at == 0 && want.as_ref().map(|w| &m.to == w).unwrap_or(true))
+        .collect()
+}
+
+/// Mark the given message ids read. Returns how many changed.
+pub fn mark_read(ids: &[String], now: i64) -> usize {
+    if ids.is_empty() {
+        return 0;
+    }
+    let mut list = load();
+    let mut n = 0;
+    for m in &mut list {
+        if m.read_at == 0 && ids.iter().any(|id| id == &m.id) {
+            m.read_at = now.max(1);
+            n += 1;
+        }
+    }
+    if n > 0 {
+        let _ = save(&list);
+    }
+    n
+}
+
+/// Unread count per slot (index = slot).
+pub fn unread_counts() -> Vec<usize> {
+    let list = load();
+    (0..crate::config::MAX_PROFILES)
+        .map(|s| {
+            let tag = slot_tag(s);
+            list.iter().filter(|m| m.to == tag && m.read_at == 0).count()
+        })
+        .collect()
+}
+
+#[cfg(test)]
+mod tests {
+    use super::*;
+
+    fn with_home<T>(tag: &str, f: impl FnOnce() -> T) -> T {
+        let _guard = crate::util::TEST_ENV_LOCK
+            .lock()
+            .unwrap_or_else(|e| e.into_inner());
+        let home = std::env::temp_dir().join(format!(
+            "bd_mail_test_{}_{}_{}",
+            tag,
+            std::process::id(),
+            std::time::SystemTime::now()
+                .duration_since(std::time::UNIX_EPOCH)
+                .map(|d| d.as_nanos())
+                .unwrap_or(0)
+        ));
+        let _ = fs::remove_dir_all(&home);
+        fs::create_dir_all(&home).unwrap();
+        unsafe { std::env::set_var("BUFFDECK_HOME", &home) };
+        let out = f();
+        let _ = fs::remove_dir_all(&home);
+        out
+    }
+
+    #[test]
+    fn deliver_read_and_mark_read() {
+        with_home("roundtrip", || {
+            let now = 1_700_000_000_000i64;
+            let m = deliver("pc-a/a1", 1, "hello  a2", now).unwrap();
+            assert_eq!(m.to, "a2");
+            assert_eq!(m.text, "hello a2");
+            assert_eq!(m.read_at, 0);
+            assert_eq!(unread(Some(1)).len(), 1);
+            assert!(unread(Some(0)).is_empty());
+            assert_eq!(unread(None).len(), 1);
+            assert_eq!(unread_counts(), vec![0, 1, 0, 0]);
+            // A second read marks it read; unread drops to zero.
+            assert_eq!(mark_read(&[m.id.clone()], now + 1), 1);
+            assert!(unread(Some(1)).is_empty());
+            assert_eq!(mark_read(&[m.id.clone()], now + 2), 0);
+            // Empty text and bad slots are refused.
+            assert!(deliver("pc-a/a1", 1, "   ", now).is_err());
+            assert!(deliver("pc-a/a1", 9, "x", now).is_err());
+            // parse_slot accepts a1..a4 only.
+            assert_eq!(parse_slot("A2"), Some(1));
+            assert_eq!(parse_slot("a4"), Some(3));
+            assert_eq!(parse_slot("a5"), None);
+            assert_eq!(parse_slot("x"), None);
+        });
+    }
+
+    #[test]
+    fn rate_limit_and_unread_cap() {
+        with_home("limits", || {
+            let now = 1_700_000_000_000i64;
+            for i in 0..MAIL_RATE_PER_MIN {
+                deliver("pc-a/a1", 0, &format!("m{}", i), now + i as i64).unwrap();
+            }
+            let err = deliver("pc-a/a1", 0, "one too many", now + 100).unwrap_err();
+            assert!(err.contains("rate limit"), "{}", err);
+            // Another sender is not blocked.
+            deliver("pc-a/a2", 0, "from a2", now + 100).unwrap();
+            // After a minute the first sender can send again.
+            deliver("pc-a/a1", 0, "later", now + 61_000).unwrap();
+            // The unread cap refuses new mail for a full slot (one sender per
+            // message so the rate limit never trips).
+            let mut n = 0;
+            while unread(Some(2)).len() < MAX_UNREAD_PER_SLOT {
+                deliver(
+                    &format!("pc-b/a{}", n + 1),
+                    2,
+                    &format!("fill {}", n),
+                    now + 200_000 + n as i64,
+                )
+                .unwrap();
+                n += 1;
+            }
+            let err = deliver("pc-b/a1", 2, "full", now + 300_000).unwrap_err();
+            assert!(err.contains("unread mail"), "{}", err);
+        });
+    }
+
+    #[test]
+    fn cap_keeps_newest_and_drops_read_first() {
+        with_home("cap", || {
+            let now = 1_700_000_000_000i64;
+            for i in 0..(MAX_MAIL + 5) {
+                // Spread over time and read each one so the caps never trip.
+                let m = deliver("pc-a/a1", 0, &format!("m{}", i), now + i as i64 * 61_000).unwrap();
+                mark_read(&[m.id], now + i as i64 * 61_000 + 1);
+            }
+            let list = load();
+            assert_eq!(list.len(), MAX_MAIL);
+            assert_eq!(list.last().unwrap().text, format!("m{}", MAX_MAIL + 4));
+            assert_eq!(list[0].text, "m5");
+        });
+    }
+}
diff -ruN a/src/main.rs b/src/main.rs
--- a/src/main.rs	2026-12-18 00:31:01.831193900 -0500
+++ b/src/main.rs	2026-12-18 00:31:01.843853400 -0500
@@ -4,6 +4,7 @@
 mod backup;
 mod brain;
 mod budgets;
+mod bus;
 mod charts;
 mod checks;
 mod cli_release;
@@ -19,6 +20,7 @@
 mod instance;
 mod log;
 mod login;
+mod mail;
 mod mailbox;
 mod msg_cli;
 mod notify;
diff -ruN a/src/msg_cli.rs b/src/msg_cli.rs
--- a/src/msg_cli.rs	2026-12-18 00:31:01.770094200 -0500
+++ b/src/msg_cli.rs	2026-12-18 00:31:01.789362200 -0500
@@ -139,7 +139,26 @@
     println!(
         "  buffdeck-msg queue edit|move|delete <id> ... | fix [id] | undo [id] | clear | pause | resume"
     );
-    println!("  buffdeck-msg ask <target[,target...]> <text> [--timeout N] [--hold N]");
+        println!(
+        "  buffdeck-msg mail send <target[,target...]> <text>   passive mail: no chat start, no prompt, no tokens on the target"
+    );
+    println!(
+        "  buffdeck-msg mail read [--all] [--peek]    read unread mail for this account (marks it read)"
+    );
+    println!("  buffdeck-msg mail status                   show unread mail per account");
+    println!(
+        "  buffdeck-msg bus post <topic> <text>       post to the shared agent bus (all accounts and paired PCs)"
+    );
+    println!(
+        "  buffdeck-msg bus read [--topic T] [--since N] [--limit N]   read bus events (zero cost)"
+    );
+    println!(
+        "  buffdeck-msg bus wait [--topic T] [--since N] [--timeout N] block until a new event arrives (exit 2 on timeout)"
+    );
+    println!("  buffdeck-msg bus status                    show bus topics and head sequence");
+    println!(
+        "  buffdeck-msg ask <target[,target...]> <text> [--timeout N] [--hold N]"
+    );
     println!(
         "                                             send and wait for the reply (default {}s, max {})",
         DEFAULT_TIMEOUT_SECS, MAX_TIMEOUT_SECS
@@ -201,10 +220,10 @@
         "       (--hold N: 30s, 15m, 1h, or minutes; default 60m). Then it drops with the deadline"
     );
     println!(
-        "       reason. Other PCs need SHARE ON LAN and must be paired once (CONFIG → FLEET → PAIR PC,"
+        "       reason. Other PCs need SHARE ON LAN and pair automatically on the LAN (AUTO-PAIR on)."
     );
     println!(
-        "       or: buffdeck-msg pair-show here, then buffdeck-msg pair <this-pc> <code> there)."
+        "       Manual: CONFIG → FLEET → PAIR PC, or buffdeck-msg pair-show here, then pair <this-pc> <code> there."
     );
     println!("       exit codes: 0 ok, 1 error, 2 no reply yet.");
 }
@@ -1594,12 +1613,324 @@
                 }
             }
         }
+        "bus" => bus_cli(&env, rest, from_slot),
+        "mail" => mail_cli(&env, rest, from_slot),
         other => {
             eprintln!("buffdeck-msg: unknown command '{}'", other);
             print_help();
             1
         }
     }
+}
+
+/// `buffdeck-msg bus ...`: shared agent bus (topics + blocking wait). No chat
+/// start, no prompt, no LLM call.
+fn bus_cli(env: &CtlEnv, rest: &[String], from_slot: Option<usize>) -> i32 {
+    let sub = rest
+        .first()
+        .map(|s| s.trim().to_ascii_lowercase())
+        .unwrap_or_default();
+    let flag = |name: &str| -> Option<String> {
+        rest.iter()
+            .position(|w| w == name)
+            .and_then(|i| rest.get(i + 1))
+            .map(|s| s.trim().to_string())
+    };
+    match sub.as_str() {
+        "" | "status" => match ctl_request(env, "POST", "/ctl/bus-status", Some("{}"), 4000) {
+            Ok(body) => {
+                let Ok(v) = serde_json::from_str::<Value>(&body) else {
+                    eprintln!("buffdeck-msg: bad response from BuffDeck");
+                    return 1;
+                };
+                println!(
+                    "Bus: {} events, head seq {}",
+                    v.get("total").and_then(|x| x.as_u64()).unwrap_or(0),
+                    v.get("head").and_then(|x| x.as_u64()).unwrap_or(0)
+                );
+                if let Some(topics) = v.get("topics").and_then(|x| x.as_array()) {
+                    for t in topics {
+                        println!(
+                            "  {}  {}",
+                            t.get("topic").and_then(|x| x.as_str()).unwrap_or("?"),
+                            t.get("count").and_then(|x| x.as_u64()).unwrap_or(0)
+                        );
+                    }
+                }
+                0
+            }
+            Err(e) => {
+                eprintln!("buffdeck-msg: {}", e);
+                1
+            }
+        },
+        "post" | "pub" | "publish" => {
+            let Some(topic) = rest.get(1).map(|s| s.trim()).filter(|s| !s.is_empty()) else {
+                eprintln!("buffdeck-msg: usage: buffdeck-msg bus post <topic> <text>");
+                return 1;
+            };
+            let text = rest[2..].join(" ");
+            if text.trim().is_empty() {
+                eprintln!("buffdeck-msg: missing bus text");
+                return 1;
+            }
+            let body = json!({"topic": topic, "text": text, "from_slot": from_slot}).to_string();
+            match ctl_request(env, "POST", "/ctl/bus-post", Some(&body), 8000) {
+                Ok(resp) => {
+                    let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                        eprintln!("buffdeck-msg: bad response from BuffDeck");
+                        return 1;
+                    };
+                    let seq = v
+                        .get("event")
+                        .and_then(|e| e.get("seq"))
+                        .and_then(|x| x.as_u64())
+                        .unwrap_or(0);
+                    let pushed = v
+                        .get("pushed")
+                        .and_then(|x| x.as_array())
+                        .map(|a| a.len())
+                        .unwrap_or(0);
+                    println!("posted seq {} (pushed to {} PC(s))", seq, pushed);
+                    if let Some(errs) = v.get("errors").and_then(|x| x.as_array()) {
+                        for e in errs {
+                            if let Some(s) = e.as_str() {
+                                eprintln!("buffdeck-msg: {}", s);
+                            }
+                        }
+                    }
+                    0
+                }
+                Err(e) => {
+                    eprintln!("buffdeck-msg: {}", e);
+                    1
+                }
+            }
+        }
+        "read" | "ls" | "list" => {
+            let topic = flag("--topic").or_else(|| flag("-t"));
+            let since: u64 = flag("--since").and_then(|s| s.parse().ok()).unwrap_or(0);
+            let limit: u64 = flag("--limit").and_then(|s| s.parse().ok()).unwrap_or(20);
+            let body = json!({"topic": topic, "since": since, "limit": limit}).to_string();
+            match ctl_request(env, "POST", "/ctl/bus-read", Some(&body), 4000) {
+                Ok(resp) => {
+                    let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                        eprintln!("buffdeck-msg: bad response from BuffDeck");
+                        return 1;
+                    };
+                    let evs = v
+                        .get("events")
+                        .and_then(|x| x.as_array())
+                        .cloned()
+                        .unwrap_or_default();
+                    if evs.is_empty() {
+                        println!("No bus events.");
+                    }
+                    for e in &evs {
+                        print_bus_event(e);
+                    }
+                    println!(
+                        "head seq {}",
+                        v.get("head").and_then(|x| x.as_u64()).unwrap_or(0)
+                    );
+                    0
+                }
+                Err(e) => {
+                    eprintln!("buffdeck-msg: {}", e);
+                    1
+                }
+            }
+        }
+        "wait" => {
+            let topic = flag("--topic").or_else(|| flag("-t"));
+            let since: u64 = flag("--since").and_then(|s| s.parse().ok()).unwrap_or(0);
+            let secs: u64 = flag("--timeout")
+                .and_then(|s| s.parse().ok())
+                .unwrap_or(crate::bus::DEFAULT_WAIT_SECS)
+                .clamp(1, crate::bus::MAX_WAIT_SECS);
+            let body = json!({"topic": topic, "since": since, "timeout_ms": secs * 1000})
+                .to_string();
+            match ctl_request(
+                env,
+                "POST",
+                "/ctl/bus-wait",
+                Some(&body),
+                secs * 1000 + 5000,
+            ) {
+                Ok(resp) => {
+                    let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                        eprintln!("buffdeck-msg: bad response from BuffDeck");
+                        return 1;
+                    };
+                    let evs = v
+                        .get("events")
+                        .and_then(|x| x.as_array())
+                        .cloned()
+                        .unwrap_or_default();
+                    if evs.is_empty() {
+                        println!("No new bus events (timeout {}s).", secs);
+                        return 2;
+                    }
+                    for e in &evs {
+                        print_bus_event(e);
+                    }
+                    0
+                }
+                Err(e) => {
+                    eprintln!("buffdeck-msg: {}", e);
+                    1
+                }
+            }
+        }
+        other => {
+            eprintln!("buffdeck-msg: unknown bus command '{}'", other);
+            eprintln!(
+                "usage: buffdeck-msg bus post <topic> <text> | read [--topic T] [--since N] [--limit N] | wait [--topic T] [--since N] [--timeout N] | status"
+            );
+            1
+        }
+    }
+}
+
+fn print_bus_event(e: &Value) {
+    let seq = e.get("seq").and_then(|x| x.as_u64()).unwrap_or(0);
+    let topic = e.get("topic").and_then(|x| x.as_str()).unwrap_or("?");
+    let from = e.get("from").and_then(|x| x.as_str()).unwrap_or("?");
+    let text = e.get("text").and_then(|x| x.as_str()).unwrap_or("");
+    println!("[{}] #{} {}: {}", seq, topic, from, text);
+}
+
+/// `buffdeck-msg mail ...`: passive cross-account mail. It never starts a chat
+/// or types a prompt; the target reads it during its own turn.
+fn mail_cli(env: &CtlEnv, rest: &[String], from_slot: Option<usize>) -> i32 {
+    let sub = rest
+        .first()
+        .map(|s| s.trim().to_ascii_lowercase())
+        .unwrap_or_default();
+    match sub.as_str() {
+        "" | "status" | "list" => {
+            match ctl_request(env, "POST", "/ctl/mail-status", Some("{}"), 4000) {
+                Ok(body) => {
+                    let Ok(v) = serde_json::from_str::<Value>(&body) else {
+                        eprintln!("buffdeck-msg: bad response from BuffDeck");
+                        return 1;
+                    };
+                    let total = v.get("total").and_then(|x| x.as_u64()).unwrap_or(0);
+                    println!("Mail: {} unread", total);
+                    if let Some(slots) = v.get("slots").and_then(|x| x.as_array()) {
+                        for s in slots {
+                            let n = s.get("unread").and_then(|x| x.as_u64()).unwrap_or(0);
+                            if n > 0 {
+                                println!(
+                                    "  {}  {} unread",
+                                    s.get("tag").and_then(|x| x.as_str()).unwrap_or("?"),
+                                    n
+                                );
+                            }
+                        }
+                    }
+                    println!("Read with: buffdeck-msg mail read [--all] [--peek]");
+                    0
+                }
+                Err(e) => {
+                    eprintln!("buffdeck-msg: {}", e);
+                    1
+                }
+            }
+        }
+        "read" | "inbox" => {
+            let peek = rest.iter().any(|w| w == "--peek");
+            let all = rest.iter().any(|w| w == "--all");
+            let slot = if all { None } else { from_slot };
+            let body = json!({"slot": slot, "peek": peek}).to_string();
+            match ctl_request(env, "POST", "/ctl/mail-read", Some(&body), 4000) {
+                Ok(resp) => {
+                    let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                        eprintln!("buffdeck-msg: bad response from BuffDeck");
+                        return 1;
+                    };
+                    let msgs = v
+                        .get("messages")
+                        .and_then(|x| x.as_array())
+                        .cloned()
+                        .unwrap_or_default();
+                    if msgs.is_empty() {
+                        println!("No unread mail.");
+                        return 0;
+                    }
+                    for m in &msgs {
+                        let id = m.get("id").and_then(|x| x.as_str()).unwrap_or("");
+                        let from = m.get("from").and_then(|x| x.as_str()).unwrap_or("?");
+                        let to = m.get("to").and_then(|x| x.as_str()).unwrap_or("?");
+                        let text = m.get("text").and_then(|x| x.as_str()).unwrap_or("");
+                        println!("[{}] {} -> {}: {}", id, from, to, text);
+                    }
+                    if peek {
+                        println!("({} unread, not marked read)", msgs.len());
+                    } else {
+                        println!("({} marked read)", msgs.len());
+                    }
+                    0
+                }
+                Err(e) => {
+                    eprintln!("buffdeck-msg: {}", e);
+                    1
+                }
+            }
+        }
+        "send" | "to" => {
+            let Some(to) = rest.get(1).map(|s| s.trim()).filter(|s| !s.is_empty()) else {
+                eprintln!(
+                    "buffdeck-msg: usage: buffdeck-msg mail send <target[,target...]> <text>"
+                );
+                return 1;
+            };
+            let text = rest[2..].join(" ");
+            if text.trim().is_empty() {
+                eprintln!("buffdeck-msg: missing mail text");
+                return 1;
+            }
+            let body = json!({"to": to, "text": text, "from_slot": from_slot}).to_string();
+            match ctl_request(env, "POST", "/ctl/mail-send", Some(&body), 8000) {
+                Ok(resp) => {
+                    let Ok(v) = serde_json::from_str::<Value>(&resp) else {
+                        eprintln!("buffdeck-msg: bad response from BuffDeck");
+                        return 1;
+                    };
+                    let sent = v
+                        .get("sent")
+                        .and_then(|x| x.as_array())
+                        .cloned()
+                        .unwrap_or_default();
+                    for s in &sent {
+                        println!(
+                            "mail sent to {}",
+                            s.get("to").and_then(|x| x.as_str()).unwrap_or("?")
+                        );
+                    }
+                    if let Some(errs) = v.get("errors").and_then(|x| x.as_array()) {
+                        for e in errs {
+                            if let Some(s) = e.as_str() {
+                                eprintln!("buffdeck-msg: {}", s);
+                            }
+                        }
+                    }
+                    0
+                }
+                Err(e) => {
+                    eprintln!("buffdeck-msg: {}", e);
+                    1
+                }
+            }
+        }
+        other => {
+            eprintln!("buffdeck-msg: unknown mail command '{}'", other);
+            eprintln!(
+                "usage: buffdeck-msg mail send <target[,target...]> <text> | read [--all] [--peek] | status"
+            );
+            1
+        }
+    }
 }
 
 #[cfg(test)]
diff -ruN a/src/peers.rs b/src/peers.rs
--- a/src/peers.rs	2026-12-18 00:31:01.625784400 -0500
+++ b/src/peers.rs	2026-12-18 00:31:01.644328500 -0500
@@ -162,6 +162,14 @@
 
 // ------------------------------------------------------------------ random
 
+/// A fresh random 256-bit key.
+pub fn random_key() -> [u8; 32] {
+    let r = random_bytes(32);
+    let mut key = [0u8; 32];
+    key.copy_from_slice(&r[..32]);
+    key
+}
+
 /// `n` random bytes from `/dev/urandom`, with a time/PID fallback.
 pub fn random_bytes(n: usize) -> Vec<u8> {
     let mut buf = vec![0u8; n];
@@ -385,7 +393,7 @@
 }
 
 /// One paired PC: its name, 256-bit key (hex), trust level, and pairing time.
-#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
+#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
 pub struct Peer {
     pub name: String,
     pub key_hex: String,
@@ -393,6 +401,12 @@
     pub trust: TrustLevel,
     #[serde(default)]
     pub paired_at: i64,
+    /// True when this peer was paired automatically on the LAN (no code).
+    #[serde(default)]
+    pub auto: bool,
+    /// Beacon id of the peer PC, when known (LAN auto-pair).
+    #[serde(default)]
+    pub beacon_id: String,
 }
 
 #[derive(Clone, Debug, Default, Serialize, Deserialize)]
@@ -826,12 +840,14 @@
                 key_hex: key_to_hex(&[1u8; 32]),
                 trust: TrustLevel::Messages,
                 paired_at: 1000,
+                ..Default::default()
             },
             Peer {
                 name: "PC-C".into(),
                 key_hex: key_to_hex(&[2u8; 32]),
                 trust: TrustLevel::Control,
                 paired_at: 2000,
+                ..Default::default()
             },
         ];
         save_peers_to(&path, &peers).unwrap();
@@ -863,6 +879,7 @@
             key_hex: key_to_hex(&[1u8; 32]),
             trust: TrustLevel::StatusOnly,
             paired_at: 1,
+            ..Default::default()
         }];
         assert!(find_peer(&peers, "pc-b").is_some());
         assert!(find_peer(&peers, "PC-C").is_none());
@@ -874,6 +891,7 @@
                 key_hex: key_to_hex(&[9u8; 32]),
                 trust: TrustLevel::Control,
                 paired_at: 2,
+                ..Default::default()
             },
         );
         assert_eq!(peers.len(), 1);
@@ -886,6 +904,7 @@
                 key_hex: "bad".into(),
                 trust: TrustLevel::Messages,
                 paired_at: 3,
+                ..Default::default()
             },
         );
         assert_eq!(peers.len(), 2);
@@ -904,6 +923,7 @@
             key_hex: String::new(),
             trust: TrustLevel::StatusOnly,
             paired_at: 0,
+            ..Default::default()
         };
         let json = serde_json::to_string(&p).unwrap();
         assert!(json.contains("\"trust\":\"status\""), "{}", json);
@@ -912,5 +932,7 @@
         // Old peer rows without trust default to messages.
         let old: Peer = serde_json::from_str(r#"{"name":"y","key_hex":"00"}"#).unwrap();
         assert_eq!(old.trust, TrustLevel::Messages);
+        assert!(!old.auto);
+        assert!(old.beacon_id.is_empty());
     }
 }
diff -ruN a/src/views_fleet.rs b/src/views_fleet.rs
--- a/src/views_fleet.rs	2026-12-18 00:31:01.746674200 -0500
+++ b/src/views_fleet.rs	2026-12-18 00:31:01.761869800 -0500
@@ -353,6 +353,25 @@
                         .child(url.clone()),
                 )
                 .child(
+                    button_base(
+                        "fleet-auto-pair",
+                        if self.settings.auto_pair {
+                            "AUTO-PAIR ON"
+                        } else {
+                            "AUTO-PAIR OFF"
+                        },
+                        if self.settings.auto_pair {
+                            p.lime
+                        } else {
+                            p.muted
+                        },
+                        false,
+                    )
+                    .on_click(cx.listener(|this, _, _, cx| {
+                        this.set_auto_pair(!this.settings.auto_pair, cx);
+                    })),
+                )
+                .child(
                     button_base("fleet-copy-url", "COPY", p.lime, false).on_click(cx.listener({
                         let url = url.clone();
                         move |_, _, _, cx| {
