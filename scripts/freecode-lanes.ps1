# freecode-lanes.ps1: run several freecode prompts in tabs of ONE Windows Terminal window.
#
# Main mode (default):
#   powershell -NoProfile -ExecutionPolicy Bypass -File C:\project\buffy\freecode-lanes.ps1
#     - Opens one Windows Terminal window, minimized and without taking focus, with
#       one tab per lane from the lane list (lane name <TAB> folder <TAB> prompt).
#     - Each tab starts freecode in its lane folder on a real console, types the
#       lane prompt into the freecode input, and watches the screen.
#     - If the screen says "All runs are busy", the lane closes freecode, logs
#       WAITING, sleeps 120 s and tries again.
#     - When the reply is finished, the lane logs DONE and keeps the tab open so
#       the result stays visible.
#     - Each lane writes its own log and state file under the log folder so BuffDeck
#       can show waiting, running or done:
#         <LogDir>\<lane>.log
#         <LogDir>\<lane>.state.json  (state: queued | waiting | running | done | failed)
#
# Options:
#   -LaneList  path to lane list (default: freecode-lanes.txt next to this script)
#   -LogDir    log and state folder (default: C:\project\buffy\logs\freecode-lanes)
#   -RetrySeconds  wait between busy retries (default: 120)
#   -DryRun    do not call freecode; print the busy and wait-and-retry text once and exit
#   -Worker -LaneFile <json> -LogPath <log> -StatePath <state>
#              internal mode used by each tab
#
# freecode only runs in an interactive terminal, so the prompt is typed into its
# input through the console input buffer. freecode itself is not changed.

param(
    [string]$LaneList = '',
    [string]$LogDir = 'C:\project\buffy\logs\freecode-lanes',
    [int]$RetrySeconds = 120,
    [switch]$DryRun,
    [switch]$Worker,
    [string]$LaneFile = '',
    [string]$LogPath = '',
    [string]$StatePath = '',
    [string]$FreecodeCommand = 'freecode'
)

$ErrorActionPreference = 'Continue'

function Write-LaneLog([string]$Path, [string]$Message) {
    $line = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + ' ' + $Message
    try { Add-Content -LiteralPath $Path -Value $line -Encoding UTF8 } catch { }
    Write-Host $line
}

function Set-LaneState([string]$Path, [string]$Lane, [string]$State, [string]$Message, [int]$Attempt) {
    $data = [ordered]@{
        lane    = $Lane
        state   = $State
        message = $Message
        attempt = $Attempt
        updated = (Get-Date).ToString('o')
        log     = $LogPath
    }
    try {
        $json = $data | ConvertTo-Json -Compress
        Set-Content -LiteralPath $Path -Value $json -Encoding UTF8
    } catch { }
}

function Add-ConsoleType {
    if ('CfConsole' -as [type]) { return $true }
    try {
        Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class CfConsole {
    [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr GetStdHandle(int n);
    [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)] static extern bool ReadConsoleOutputCharacterW(IntPtr h, StringBuilder sb, uint len, COORD coord, out uint read);
    [DllImport("kernel32.dll", SetLastError=true)] static extern bool GetConsoleScreenBufferInfo(IntPtr h, out CONSOLE_SCREEN_BUFFER_INFO info);
    [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)] static extern bool WriteConsoleInputW(IntPtr h, INPUT_RECORD[] recs, uint len, out uint written);
    [StructLayout(LayoutKind.Sequential)] public struct COORD { public short X; public short Y; }
    [StructLayout(LayoutKind.Sequential)] struct SMALL_RECT { public short Left; public short Top; public short Right; public short Bottom; }
    [StructLayout(LayoutKind.Sequential)] struct CONSOLE_SCREEN_BUFFER_INFO {
        public COORD dwSize; public COORD dwCursorPosition; public ushort wAttributes;
        public SMALL_RECT srWindow; public COORD dwMaximumWindowSize;
    }
    [StructLayout(LayoutKind.Sequential)] struct KEY_EVENT_RECORD {
        public int bKeyDown; public ushort wRepeatCount; public ushort wVirtualKeyCode;
        public ushort wVirtualScanCode; public char uChar; public uint dwControlKeyState;
    }
    [StructLayout(LayoutKind.Sequential)] struct INPUT_RECORD {
        public ushort EventType; public KEY_EVENT_RECORD KeyEvent;
    }
    public static string Screen() {
        IntPtr h = GetStdHandle(-11);
        CONSOLE_SCREEN_BUFFER_INFO info;
        if (!GetConsoleScreenBufferInfo(h, out info)) return "";
        int w = info.dwSize.X;
        var sb = new StringBuilder();
        for (int y = info.srWindow.Top; y <= info.srWindow.Bottom; y++) {
            var line = new StringBuilder(w);
            uint read;
            var c = new COORD(); c.X = 0; c.Y = (short)y;
            ReadConsoleOutputCharacterW(h, line, (uint)w, c, out read);
            sb.AppendLine(line.ToString().TrimEnd());
        }
        return sb.ToString();
    }
    public static int Send(string text) {
        IntPtr h = GetStdHandle(-10);
        var recs = new List<INPUT_RECORD>();
        foreach (char ch in text) {
            var down = new INPUT_RECORD(); down.EventType = 1;
            down.KeyEvent.bKeyDown = 1; down.KeyEvent.wRepeatCount = 1; down.KeyEvent.uChar = ch == '\n' ? '\r' : ch;
            down.KeyEvent.wVirtualKeyCode = ch == '\n' ? (ushort)13 : (ushort)0;
            down.KeyEvent.wVirtualScanCode = ch == '\n' ? (ushort)28 : (ushort)0;
            recs.Add(down);
            var up = down; up.KeyEvent.bKeyDown = 0; recs.Add(up);
        }
        uint written;
        bool ok = WriteConsoleInputW(h, recs.ToArray(), (uint)recs.Count, out written);
        if (!ok) return -Marshal.GetLastWin32Error();
        return (int)written;
    }
}
"@
        return $true
    } catch {
        return $false
    }
}

# ------------------------------------------------------------------ worker mode

if ($Worker) {
    $lane = Get-Content -LiteralPath $LaneFile -Raw -Encoding UTF8 | ConvertFrom-Json
    $name = [string]$lane.name
    $folder = [string]$lane.folder
    $prompt = [string]$lane.prompt
    $attempt = 0

    try { $Host.UI.RawUI.WindowTitle = $name } catch { }

    if (-not (Test-Path -LiteralPath $folder)) {
        Write-LaneLog $LogPath ("FAILED lane=" + $name + " folder not found: " + $folder)
        Set-LaneState $StatePath $name 'failed' ('folder not found: ' + $folder) 0
        exit 1
    }
    Set-Location -LiteralPath $folder

    while ($true) {
        $attempt++
        Write-LaneLog $LogPath ("RUNNING lane=" + $name + " folder=" + $folder + " attempt=" + $attempt)
        Set-LaneState $StatePath $name 'running' ("freecode running (attempt " + $attempt + ")") $attempt

        if ($DryRun) {
            # Dry run: show the busy text and the wait-and-retry line, write the log
            # and state, then exit. No real retry loop is left running.
            $fake = 'All runs are busy'
            Write-LaneLog $LogPath ("freecode: " + $fake)
            Write-LaneLog $LogPath ("WAITING lane=" + $name + ": All runs are busy. Wait " + $RetrySeconds + "s and retry (attempt " + $attempt + "). Dry run: stopping now.")
            Set-LaneState $StatePath $name 'waiting' ("All runs are busy. Retry in " + $RetrySeconds + "s") $attempt
            Start-Sleep -Seconds 6
            Write-LaneLog $LogPath ("DONE lane=" + $name + " (dry run)")
            Set-LaneState $StatePath $name 'done' 'dry run finished' $attempt
            exit 0
        }

        if (-not (Add-ConsoleType)) {
            Write-LaneLog $LogPath ("FAILED lane=" + $name + ": console helper could not start")
            Set-LaneState $StatePath $name 'failed' 'console helper could not start' $attempt
            exit 1
        }

        # Start freecode attached to this tab's real console (no pipes, so it stays interactive).
        $startInfo = New-Object System.Diagnostics.ProcessStartInfo
        $startInfo.FileName = $env:ComSpec
        $startInfo.Arguments = '/c ' + $FreecodeCommand
        $startInfo.WorkingDirectory = $folder
        $startInfo.UseShellExecute = $false
        $proc = $null
        try {
            $proc = [System.Diagnostics.Process]::Start($startInfo)
        } catch {
            Write-LaneLog $LogPath ("FAILED lane=" + $name + ": " + $_.Exception.Message)
            Set-LaneState $StatePath $name 'failed' $_.Exception.Message $attempt
            exit 1
        }

        function Stop-FreecodeTree {
            if ($proc -and -not $proc.HasExited) {
                try { & taskkill /PID $proc.Id /T /F 2>&1 | Out-Null } catch { }
                try { if (-not $proc.WaitForExit(3000)) { $proc.Kill() } } catch { }
            }
        }

        # Wait for the freecode input prompt on screen.
        $sent = $false
        $sentAt = Get-Date
        $ready = $false
        $lastFlat = ''
        $lastSnapshot = Get-Date
        $quiet = 0
        $busy = $false
        $busyText = ''
        $done = $false

        $deadline = (Get-Date).AddSeconds(40)
        while ((Get-Date) -lt $deadline) {
            Start-Sleep -Milliseconds 600
            if ($proc.HasExited) { break }
            $screen = ''
            try { $screen = [CfConsole]::Screen() } catch { }
            $flat = ($screen -replace '\s+', ' ').Trim()
            if ($flat -match 'Ask anything|ctrl\+p commands|New session') { $ready = $true; break }
        }
        if ($proc.HasExited) {
            Write-LaneLog $LogPath ("FAILED lane=" + $name + ": freecode closed before the prompt was sent")
            Set-LaneState $StatePath $name 'failed' 'freecode closed before the prompt was sent' $attempt
            continue
        }
        if (-not $ready) {
            Write-LaneLog $LogPath ("WARNING lane=" + $name + ": input prompt not seen; sending the prompt anyway")
        }

        # Type the prompt into the freecode input and press Enter.
        $text = $prompt + "`n"
        $sentOk = $true
        for ($pos = 0; $pos -lt $text.Length; $pos += 120) {
            $chunk = $text.Substring($pos, [Math]::Min(120, $text.Length - $pos))
            $n = 0
            try { $n = [CfConsole]::Send($chunk) } catch { $n = -99 }
            if ($n -lt 0) { $sentOk = $false; Write-LaneLog $LogPath ("WARNING lane=" + $name + ": key send failed code=" + $n) }
            Start-Sleep -Milliseconds 40
        }
        $sent = $true
        $sentAt = Get-Date
        Write-LaneLog $LogPath ("PROMPT sent lane=" + $name + " chars=" + $prompt.Length + " ok=" + $sentOk)
        Set-LaneState $StatePath $name 'running' ("prompt sent (attempt " + $attempt + "); freecode is working") $attempt

        # Watch the screen: busy -> retry; quiet reply -> done.
        while ($true) {
            Start-Sleep -Milliseconds 800
            if ($proc.HasExited) { break }
            $screen = ''
            try { $screen = [CfConsole]::Screen() } catch { }
            $flat = ($screen -replace '\s+', ' ').Trim()
            if ($flat -ne $lastFlat) {
                $lastFlat = $flat
                if ($flat -match 'All runs are busy|account slots are full|model_account_concurrency_limited|Try again in \d+ (second|minute)') {
                    $busy = $true
                    $m = [regex]::Match($flat, '.{0,40}(All runs are busy|account slots are full|Try again in [^.]{0,40}).{0,60}')
                    $busyText = $m.Value.Trim()
                    break
                }
            }
            if ($flat -notmatch 'esc interrupt') {
                $quiet++
            } else {
                $quiet = 0
            }
            if (($quiet -ge 12) -and ($flat -match 'ctrl\+p commands')) {
                $done = $true
                break
            }
            if (((Get-Date) - $lastSnapshot).TotalSeconds -ge 20) {
                $lastSnapshot = Get-Date
                $excerpt = $flat
                if ($excerpt.Length -gt 240) { $excerpt = $excerpt.Substring(0, 240) }
                Write-LaneLog $LogPath ("PROGRESS lane=" + $name + ": " + $excerpt)
            }
        }

        if ($busy) {
            Write-LaneLog $LogPath ("BUSY lane=" + $name + ": " + $busyText)
            Stop-FreecodeTree
            Write-LaneLog $LogPath ("WAITING lane=" + $name + ": All runs are busy. Retry in " + $RetrySeconds + "s (attempt " + $attempt + ").")
            Set-LaneState $StatePath $name 'waiting' ("All runs are busy. Retry in " + $RetrySeconds + "s") $attempt
            Start-Sleep -Seconds $RetrySeconds
            continue
        }

        if ($done) {
            $excerpt = $lastFlat
            if ($excerpt.Length -gt 300) { $excerpt = $excerpt.Substring(0, 300) }
            Write-LaneLog $LogPath ("DONE lane=" + $name + ": " + $excerpt)
            Set-LaneState $StatePath $name 'done' 'freecode reply finished' $attempt
            # Keep the tab open with the result on screen until the freecode process ends.
            if ($proc -and -not $proc.HasExited) {
                try { $proc.WaitForExit() } catch { }
            }
            exit 0
        }

        # Process exited while we watched.
        $exitCode = -1
        try { $exitCode = $proc.ExitCode } catch { }
        if ($lastFlat -match 'All runs are busy|account slots are full|Try again in \d+ (second|minute)') {
            Write-LaneLog $LogPath ("WAITING lane=" + $name + ": All runs are busy. Retry in " + $RetrySeconds + "s (attempt " + $attempt + ").")
            Set-LaneState $StatePath $name 'waiting' ("All runs are busy. Retry in " + $RetrySeconds + "s") $attempt
            Start-Sleep -Seconds $RetrySeconds
            continue
        }
        if ($exitCode -eq 0) {
            Write-LaneLog $LogPath ("DONE lane=" + $name + " exit=0")
            Set-LaneState $StatePath $name 'done' 'freecode finished' $attempt
            exit 0
        }
        Write-LaneLog $LogPath ("FAILED lane=" + $name + " exit=" + $exitCode)
        Set-LaneState $StatePath $name 'failed' ("freecode exit " + $exitCode) $attempt
        exit 1
    }
}

# ------------------------------------------------------------------ main mode

$Here = $PSScriptRoot
if (-not $LaneList) { $LaneList = Join-Path $Here 'freecode-lanes.txt' }
if (-not (Test-Path -LiteralPath $LaneList)) {
    Write-Error ("Lane list not found: " + $LaneList)
    exit 1
}
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$WorkDir = Join-Path $LogDir 'lanes'
New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null

$lanes = @()
foreach ($raw in (Get-Content -LiteralPath $LaneList -Encoding UTF8)) {
    $line = $raw.Trim()
    if (-not $line -or $line.StartsWith('#')) { continue }
    $m = [regex]::Match($raw, '^\s*([^\t]+)\t+([^\t]+)\t+(.*)$')
    if (-not $m.Success) { Write-Warning ("Skipping lane line without 3 tab fields: " + $line); continue }
    $lanes += [pscustomobject]@{
        name   = $m.Groups[1].Value.Trim()
        folder = $m.Groups[2].Value.Trim()
        prompt = $m.Groups[3].Value.Trim()
    }
}
if ($lanes.Count -eq 0) {
    Write-Error 'No lanes found in the lane list.'
    exit 1
}

$tabs = @()
foreach ($lane in $lanes) {
    $safe = ($lane.name -replace '[^A-Za-z0-9._-]', '_')
    $laneJson = Join-Path $WorkDir ($safe + '.json')
    $logPath = Join-Path $LogDir ($safe + '.log')
    $statePath = Join-Path $LogDir ($safe + '.state.json')
    $lane | ConvertTo-Json | Set-Content -LiteralPath $laneJson -Encoding UTF8
    # Fresh start: new log and queued state for this run.
    Set-Content -LiteralPath $logPath -Value ("[" + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + "] QUEUED lane=" + $lane.name) -Encoding UTF8
    Set-Content -LiteralPath $statePath -Value (@{ lane = $lane.name; state = 'queued'; message = 'waiting for tab'; attempt = 0; updated = (Get-Date).ToString('o'); log = $logPath } | ConvertTo-Json -Compress) -Encoding UTF8

    $scriptPath = Join-Path $Here 'freecode-lanes.ps1'
    $workerArgs = '-NoProfile -ExecutionPolicy Bypass -File "' + $scriptPath + '" -Worker -LaneFile "' + $laneJson + '" -LogPath "' + $logPath + '" -StatePath "' + $statePath + '" -RetrySeconds ' + $RetrySeconds + ' -FreecodeCommand "' + $FreecodeCommand + '"'
    if ($DryRun) { $workerArgs += ' -DryRun' }
    $tabs += ('new-tab --title "' + $lane.name + '" powershell.exe ' + $workerArgs)
}
$wtArgs = '-w -1 ' + ($tabs -join ' ; ')

$before = 0
$beforeWin = @()
try {
    Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class CfFocus {
    public delegate bool EnumProc(IntPtr hWnd, IntPtr lParam);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc cb, IntPtr lParam);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hWnd);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr hWnd);
    [DllImport("user32.dll")] static extern int GetWindowText(IntPtr hWnd, StringBuilder sb, int max);
    [DllImport("user32.dll")] static extern int GetWindowThreadProcessId(IntPtr hWnd, out int pid);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr hWnd, int cmd);
    static HashSet<int> WtPids() {
        var pids = new HashSet<int>();
        foreach (var p in System.Diagnostics.Process.GetProcessesByName("WindowsTerminal")) pids.Add(p.Id);
        return pids;
    }
    public static List<long> All() {
        var list = new List<long>();
        var pids = WtPids();
        EnumWindows((h, l) => {
            if (!IsWindowVisible(h)) return true;
            int pid; GetWindowThreadProcessId(h, out pid);
            if (pids.Contains(pid)) list.Add(h.ToInt64());
            return true;
        }, IntPtr.Zero);
        return list;
    }
    public static List<string> Minimize(List<long> before) {
        var done = new List<string>();
        var pids = WtPids();
        EnumWindows((h, l) => {
            if (!IsWindowVisible(h)) return true;
            int pid; GetWindowThreadProcessId(h, out pid);
            if (!pids.Contains(pid)) return true;
            if (before.Contains(h.ToInt64())) return true;
            var sb = new StringBuilder(256); GetWindowText(h, sb, 256);
            ShowWindow(h, 7);
            done.Add("title='" + sb.ToString() + "' minimized=" + IsIconic(h));
            return true;
        }, IntPtr.Zero);
        return done;
    }
}
"@ -ErrorAction SilentlyContinue
    $before = [CfFocus]::GetForegroundWindow().ToInt64()
    $beforeWin = [CfFocus]::All()
} catch { }

$wt = Start-Process -FilePath 'wt.exe' -ArgumentList $wtArgs -WindowStyle Minimized -PassThru
# Windows Terminal shares one process. Start-Process does not minimize the new
# window when it joins a running WindowsTerminal process, so minimize the new
# window handle without activating it (SW_SHOWMINNOACTIVE = 7).
$minimized = @()
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 150
    try { $minimized = @([CfFocus]::Minimize([System.Collections.Generic.List[long]]$beforeWin)) } catch { $minimized = @() }
    if ($minimized.Count -gt 0) { break }
}
Write-Host ("Started Windows Terminal (PID " + $wt.Id + ") with " + $lanes.Count + " lane tabs.")
Write-Host ("Lane list: " + $LaneList)
Write-Host ("Logs and states: " + $LogDir)
foreach ($m in $minimized) { Write-Host ("New window: " + $m) }
if ($DryRun) {
    # Check the dry tabs and focus while they are still open (they exit after 6 s).
    Start-Sleep -Seconds 2
    $mid = 0
    try { $mid = [CfFocus]::GetForegroundWindow().ToInt64() } catch { }
    $tabCount = 0
    try {
        $tabCount = @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -like '*freecode-lanes.ps1*' -and $_.CommandLine -like '*-Worker*' }).Count
    } catch { }
    Write-Host ("Focus check: before=" + $before + " after=" + $mid + " same=" + ($before -eq $mid))
    Write-Host ("Worker tabs open: " + $tabCount)
    # Wait for the dry tabs to finish, then read state files.
    Start-Sleep -Seconds 5
    $after = 0
    try { $after = [CfFocus]::GetForegroundWindow().ToInt64() } catch { }
    Write-Host ("Foreground window before=" + $before + " after=" + $after + " same=" + ($before -eq $after))
    foreach ($lane in $lanes) {
        $safe = ($lane.name -replace '[^A-Za-z0-9._-]', '_')
        $statePath = Join-Path $LogDir ($safe + '.state.json')
        $logPath = Join-Path $LogDir ($safe + '.log')
        $st = ''
        try { $st = Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 } catch { }
        Write-Host ("STATE " + $lane.name + ": " + $st)
        if (Test-Path -LiteralPath $logPath) {
            Write-Host ("LOG " + $lane.name + ":")
            Get-Content -LiteralPath $logPath -Encoding UTF8 | ForEach-Object { Write-Host ("  " + $_) }
        }
    }
}
exit 0
