<#
upgrade-onecrew.ps1 - install or upgrade OneCrew on this machine (Windows PowerShell 5.1 or later, Python 3.10+).

A run without -Apply is a TRIAL: it checks and says what it would do, and writes nothing.

  -Version <v>        release to install (the tag v<v> of tamnguyendev/one-crew)
  -InstallRoot <dir>  where runtimes and backups go (default %LOCALAPPDATA%\OneCrewRuntime)
  -RepoRoots <dirs>   folders searched (depth 4) for .claude\settings*.json whose OneCrew hooks should move too
  -Apply              do it
  -Rollback           show what would be put back; with -Apply put it back
  -WheelFile, -Sha256 use a wheel you already have (no network)
  -PythonExe          the Python 3.10+ that creates the new virtual environment
  -SettingsFile       another user settings file (a rehearsal)
  -SimulateFailure    rehearsal only: make the final check fail, to see the automatic undo

What -Apply does: creates <InstallRoot>\runtime-<Version> from the wheel (SHA256 checked first), backs up every file it will change under
<InstallRoot>\backups, runs `hook user install` of the new runtime (with --observe when the old hook observed sessions), moves the repo
hooks that run the same onecrew.exe as your user hook, checks the result, and puts every file back when a check fails. Older runtimes are
kept. No OneCrew ledger is read or written.

Exit codes: 0 done (or nothing to do), 1 failed, 2 refused.
#>
[CmdletBinding()]
param(
    [string]$Version = '2.5.0.dev40',
    [string]$InstallRoot = '',
    [string[]]$RepoRoots = @(),
    [switch]$Apply,
    [switch]$Rollback,
    [string]$WheelFile = '',
    [string]$Sha256 = '',
    [string]$SettingsFile = '',
    [string]$PythonExe = '',
    [switch]$SimulateFailure
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$OutputEncoding = New-Object System.Text.UTF8Encoding($false)
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false) } catch { }

$Repository = 'tamnguyendev/one-crew'
$UserArgs = 'hook check --scope user'

function Stop-Upgrade([string]$Why, [int]$Code = 1) {
    Write-Host ('FAILED: ' + $Why) -ForegroundColor Red
    exit $Code
}

function Get-FullPath([string]$Path) { return $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path) }
function Get-Norm([string]$Path) { return ([string]$Path).Trim().Replace('/', '\').ToLowerInvariant() }
function Get-Sha([string]$Path) { return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }

# The text of a UTF-8 file and whether it starts with a byte order mark; a file that is not UTF-8 throws, so it is never rewritten.
function Read-Utf8([string]$Path) {
    $bytes = [IO.File]::ReadAllBytes($Path)
    $bom = ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF)
    $skip = 0
    if ($bom) { $skip = 3 }
    $text = (New-Object System.Text.UTF8Encoding($false, $true)).GetString($bytes, $skip, $bytes.Length - $skip)
    return [pscustomobject]@{ Text = $text; Bom = $bom }
}

function Write-Utf8([string]$Path, [string]$Text, [bool]$Bom = $false) {
    [IO.File]::WriteAllText($Path, $Text, (New-Object System.Text.UTF8Encoding($Bom)))
}

# Runs a program and returns its exit code and standard output; its error output goes to the console.
function Invoke-Program([string]$Program, [string[]]$Arguments) {
    $ErrorActionPreference = 'Continue'
    $out = & $Program @Arguments
    return [pscustomobject]@{ Code = $LASTEXITCODE; Out = (@($out) -join "`n") }
}

function ConvertFrom-Settings([string]$Text) {
    $data = $Text | ConvertFrom-Json
    if ($data -isnot [System.Management.Automation.PSCustomObject]) { throw 'not a JSON object' }
    return $data
}

# Every hook handler of a settings object that has a command: event, matcher, command, arguments, and the object itself.
function Get-Handlers($Data) {
    $found = @()
    if ($null -eq $Data -or -not $Data.PSObject.Properties['hooks'] -or $null -eq $Data.hooks) { return $found }
    foreach ($evtProperty in $Data.hooks.PSObject.Properties) {
        foreach ($group in @($evtProperty.Value)) {
            if ($null -eq $group -or -not $group.PSObject.Properties['hooks']) { continue }
            $matcher = ''
            if ($group.PSObject.Properties['matcher']) { $matcher = [string]$group.matcher }
            foreach ($handler in @($group.hooks)) {
                if ($null -eq $handler -or -not $handler.PSObject.Properties['command']) { continue }
                $joined = ''
                if ($handler.PSObject.Properties['args'] -and $null -ne $handler.args) { $joined = (@($handler.args) -join ' ') }
                $found += [pscustomobject]@{ Event = $evtProperty.Name; Matcher = $matcher; Command = [string]$handler.command; Args = $joined; Handler = $handler }
            }
        }
    }
    return $found
}

function Test-OneCrewProgram([string]$Command) {
    $leaf = (($Command.Trim()) -split '[\\/]')[-1].ToLowerInvariant()
    return ($leaf -eq 'onecrew.exe' -or $leaf -eq 'onecrew')
}

function Test-Observer($Item) { return ((Test-OneCrewProgram $Item.Command) -and $Item.Args -match '^hook observe( |$)') }

function Test-VersionText([string]$Text) { return ($Text -match ('(?<![\d.])' + [regex]::Escape($Version) + '(?!\d)')) }

# ---- checks of the request ---------------------------------------------------------------------------------------------------
if ($Version -notmatch '^\d+\.\d+\.\d+(\.?(dev|a|b|rc)\d+)?$') { Stop-Upgrade ('-Version is not a release number: ' + $Version) 2 }
if (-not $InstallRoot) { $InstallRoot = Join-Path $env:LOCALAPPDATA 'OneCrewRuntime' }
$InstallRoot = Get-FullPath $InstallRoot

$ProfileFiles = @((Join-Path $env:USERPROFILE '.claude\settings.json'))
if ($env:CLAUDE_CONFIG_DIR) { $ProfileFiles = @((Join-Path $env:CLAUDE_CONFIG_DIR 'settings.json')) + $ProfileFiles }
if ($SettingsFile) { $Settings = Get-FullPath $SettingsFile } else { $Settings = Get-FullPath $ProfileFiles[0] }

$InAiSession = [bool]($env:CLAUDECODE -or $env:CLAUDE_CODE_CHILD_SESSION)
if ($Apply -and $InAiSession) {
    $ownProfile = @($ProfileFiles | Where-Object { (Get-Norm (Get-FullPath $_)) -eq (Get-Norm $Settings) }).Count -gt 0
    if (-not $SettingsFile -or $ownProfile) { Stop-Upgrade 'this is an AI session. -Apply changes your own hooks: run it in a terminal of your own.' 2 }
}
if ($SimulateFailure -and -not $SettingsFile) { Stop-Upgrade '-SimulateFailure is for a rehearsal only (use it with -SettingsFile).' 2 }

$BackupRoot = Join-Path $InstallRoot 'backups'

# ---- rollback ------------------------------------------------------------------------------------------------------------------
function Restore-Files($Manifest, [string]$Folder) {
    $failed = @()
    foreach ($file in @($Manifest.files)) {
        try {
            if ($file.existed) {
                Copy-Item -LiteralPath (Join-Path $Folder $file.copy) -Destination $file.path -Force
                if ((Get-Sha $file.path) -ne $file.sha_before) { $failed += $file.path }
            } elseif (Test-Path -LiteralPath $file.path) {
                Remove-Item -LiteralPath $file.path -Force
            }
        } catch { $failed += $file.path }
    }
    return $failed
}

if ($Rollback) {
    $latest = $null
    if (Test-Path -LiteralPath $BackupRoot) {
        $latest = Get-ChildItem -LiteralPath $BackupRoot -Directory | Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'manifest.json') } |
            Sort-Object Name | Select-Object -Last 1
    }
    if ($null -eq $latest) { Stop-Upgrade ('nothing to roll back: no backup under ' + $BackupRoot) }
    $manifestPath = Join-Path $latest.FullName 'manifest.json'
    $manifest = (Read-Utf8 $manifestPath).Text | ConvertFrom-Json
    if ($SettingsFile -and (Get-Norm $manifest.settings) -ne (Get-Norm $Settings)) { Stop-Upgrade ('that backup is of another settings file: ' + $manifest.settings) 2 }
    $edited = @()
    foreach ($file in @($manifest.files)) {
        $now = ''
        if (Test-Path -LiteralPath $file.path) { $now = Get-Sha $file.path }
        if ($file.sha_after -ne $null -and $now -ne [string]$file.sha_after -and $now -ne [string]$file.sha_before) { $edited += $file.path }
    }
    Write-Host ('Backup: ' + $latest.FullName + ' (upgrade to ' + $manifest.version + ')')
    foreach ($file in @($manifest.files)) {
        if ($file.existed) { Write-Host ('  put back  ' + $file.path) } else { Write-Host ('  remove    ' + $file.path + ' (the upgrade created it)') }
    }
    if ($edited.Count) { Stop-Upgrade ('changed since the upgrade, so nothing is put back (merge by hand from the backup folder): ' + ($edited -join ', ')) }
    if (-not $Apply) { Write-Host 'TRIAL: nothing was changed. Run again with -Rollback -Apply.' -ForegroundColor Green; exit 0 }
    $failed = @(Restore-Files $manifest $latest.FullName)
    if ($failed.Count) { Stop-Upgrade ('these files could not be put back, copy them from ' + $latest.FullName + ': ' + ($failed -join ', ')) }
    Rename-Item -LiteralPath $manifestPath -NewName 'manifest.restored.json'
    Write-Host 'DONE: every file is as it was before the upgrade. The new runtime folder is kept.' -ForegroundColor Green
    exit 0
}

# ---- what is installed now -----------------------------------------------------------------------------------------------------
$Runtime = Join-Path $InstallRoot ('runtime-' + $Version)
$NewExe = Join-Path $Runtime 'Scripts\onecrew.exe'
$RuntimePython = Join-Path $Runtime 'Scripts\python.exe'

$BeforeText = '{}'
if (Test-Path -LiteralPath $Settings) {
    try { $BeforeText = (Read-Utf8 $Settings).Text; $null = ConvertFrom-Settings $BeforeText }
    catch { Stop-Upgrade ($Settings + ' cannot be read as a JSON settings file: ' + $_.Exception.Message) }
}
$Before = @(Get-Handlers (ConvertFrom-Settings $BeforeText))
$userHooks = @($Before | Where-Object { $_.Event -eq 'PreToolUse' -and $_.Args -eq $UserArgs -and (Test-OneCrewProgram $_.Command) })
if ($userHooks.Count -gt 1) { Stop-Upgrade ($Settings + ' has ' + $userHooks.Count + ' OneCrew user hooks; keep one, then run again.') }
$OldExe = ''
if ($userHooks.Count -eq 1) { $OldExe = $userHooks[0].Command }
$Observed = @($Before | Where-Object { Test-Observer $_ }).Count -gt 0
$MoveUser = (-not $OldExe) -or ((Get-Norm $OldExe) -ne (Get-Norm $NewExe))

# ---- the repositories ----------------------------------------------------------------------------------------------------------
$RepoChanges = @()
$RepoSkipped = @()
$seen = @{}
$roots = @($RepoRoots | ForEach-Object { $_ -split ';' } | Where-Object { $_.Trim() })
foreach ($root in $roots) {
    $rootFull = Get-FullPath $root.Trim()
    if (-not (Test-Path -LiteralPath $rootFull -PathType Container)) { Stop-Upgrade ('-RepoRoots folder not found: ' + $rootFull) 2 }
    $files = @(Get-ChildItem -LiteralPath $rootFull -Recurse -Depth 4 -Force -File -ErrorAction SilentlyContinue |
        Where-Object { ($_.Name -eq 'settings.json' -or $_.Name -eq 'settings.local.json') -and $_.Directory.Name -eq '.claude' })
    foreach ($item in $files) {
        $path = $item.FullName
        $key = Get-Norm $path
        if ($seen.ContainsKey($key)) { continue }
        $seen[$key] = $true
        if (@(@($Settings) + $ProfileFiles | Where-Object { (Get-Norm $_) -eq $key }).Count) { continue }
        try { $handlers = @(Get-Handlers (ConvertFrom-Settings (Read-Utf8 $path).Text)) }
        catch { $RepoSkipped += ($path + ' (cannot be read as JSON)'); continue }
        $ours = @($handlers | Where-Object { Test-OneCrewProgram $_.Command })
        if (-not $ours.Count) { continue }
        $old = @()
        if ($OldExe -and $MoveUser) { $old = @($ours | Where-Object { (Get-Norm $_.Command) -eq (Get-Norm $OldExe) }) }
        $other = @($ours | Where-Object { (Get-Norm $_.Command) -ne (Get-Norm $NewExe) -and (-not $OldExe -or (Get-Norm $_.Command) -ne (Get-Norm $OldExe)) } |
            ForEach-Object { $_.Command } | Sort-Object -Unique)
        if ($old.Count) { $RepoChanges += [pscustomobject]@{ Path = $path; Count = $old.Count } }
        if ($other.Count) { $RepoSkipped += ($path + ' (hooks that run another program stay: ' + ($other -join ', ') + ')') }
    }
}

# ---- the wheel -----------------------------------------------------------------------------------------------------------------
$WheelName = 'onecrew-' + $Version + '-py3-none-any.whl'
$ReleaseUrl = 'https://github.com/' + $Repository + '/releases/download/v' + $Version
if ($Sha256 -and $Sha256 -notmatch '^[0-9a-fA-F]{64}$') { Stop-Upgrade '-Sha256 must be 64 hexadecimal characters.' 2 }
$NeedRuntime = -not (Test-Path -LiteralPath $NewExe)
if ($WheelFile) {
    if (-not $Sha256) { Stop-Upgrade '-WheelFile needs -Sha256 (take it from the SHA256SUMS of the release).' 2 }
    $WheelFile = Get-FullPath $WheelFile
    if (-not (Test-Path -LiteralPath $WheelFile -PathType Leaf)) { Stop-Upgrade ('wheel not found: ' + $WheelFile) }
    if ((Get-Sha $WheelFile) -ne $Sha256.ToLowerInvariant()) { Stop-Upgrade ('SHA256 of ' + $WheelFile + ' is not the expected value. Do not install this file.') }
}

function Find-Python {
    if ($PythonExe) { $candidates = @(, @($PythonExe)) } else { $candidates = @(@('py', '-3'), @('python'), @('python3')) }
    foreach ($candidate in $candidates) {
        $program = @($candidate)[0]
        if (-not (Get-Command $program -ErrorAction SilentlyContinue)) { continue }
        $arguments = @($candidate | Select-Object -Skip 1) + @('-c', 'import sys; print(sys.version_info[0]); print(sys.version_info[1])')
        try { $result = Invoke-Program $program $arguments } catch { continue }
        $parts = @($result.Out -split '\s+' | Where-Object { $_ })
        if ($result.Code -eq 0 -and $parts.Count -ge 2 -and [int]$parts[0] -eq 3 -and [int]$parts[1] -ge 10) {
            return [pscustomobject]@{ Program = $program; Prefix = @($candidate | Select-Object -Skip 1) }
        }
    }
    return $null
}

$Python = $null
if ($NeedRuntime) {
    if (Test-Path -LiteralPath $Runtime) { Stop-Upgrade ($Runtime + ' exists but holds no onecrew.exe. Remove it or choose another -InstallRoot.') }
    $Python = Find-Python
    if ($null -eq $Python) { Stop-Upgrade 'Python 3.10 or later was not found. Install it, or pass -PythonExe <path to python.exe>.' }
} else {
    $reported = Invoke-Program $NewExe @('--version')
    if ($reported.Code -ne 0 -or -not (Test-VersionText $reported.Out)) { Stop-Upgrade ($NewExe + ' does not report ' + $Version + '; choose another -InstallRoot.') }
}

# ---- the plan ------------------------------------------------------------------------------------------------------------------
Write-Host ('OneCrew ' + $Version)
if ($OldExe) { Write-Host ('User hook now: ' + $OldExe) } else { Write-Host 'User hook now: none (a new install)' }
Write-Host ('User settings: ' + $Settings)
Write-Host 'Plan:'
if ($NeedRuntime) {
    if ($WheelFile) { Write-Host ('  runtime   create ' + $Runtime + ' from ' + $WheelFile + ' (SHA256 checked)') }
    else { Write-Host ('  runtime   download ' + $ReleaseUrl + '/' + $WheelName + ', check it against SHA256SUMS, create ' + $Runtime) }
} else { Write-Host ('  runtime   use the existing ' + $Runtime) }
if ($MoveUser) {
    $how = 'hook user install'
    if ($Observed) { $how += ' --observe' }
    Write-Host ('  user      ' + $how + ' with the new runtime')
} else { Write-Host '  user      already runs this version' }
foreach ($change in $RepoChanges) { Write-Host ('  repo      move ' + $change.Count + ' hook(s) of ' + $change.Path) }
foreach ($line in $RepoSkipped) { Write-Host ('  skipped   ' + $line) -ForegroundColor Yellow }
if (-not $roots.Count) { Write-Host '  repo      none searched (pass -RepoRoots <folder> to move repository hooks)' }
elseif (-not $OldExe) { Write-Host '  repo      there is no old user hook to match, so no repository hook is changed' }
Write-Host ('  backups   under ' + $BackupRoot + '; older runtimes are kept; no ledger is touched')

if (-not $Apply) { Write-Host 'TRIAL: nothing was changed. Run again with -Apply.' -ForegroundColor Green; exit 0 }
if (-not $MoveUser -and -not $RepoChanges.Count -and -not $NeedRuntime) { Write-Host 'DONE: nothing to change.' -ForegroundColor Green; exit 0 }

# ---- get the wheel (before anything is written outside TEMP) -----------------------------------------------------------------
if ($NeedRuntime -and -not $WheelFile) {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $download = Join-Path $env:TEMP ('onecrew-upgrade-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $download | Out-Null
    $WheelFile = Join-Path $download $WheelName
    $sums = Join-Path $download 'SHA256SUMS'
    try {
        Invoke-WebRequest -UseBasicParsing -Uri ($ReleaseUrl + '/' + $WheelName) -OutFile $WheelFile
        Invoke-WebRequest -UseBasicParsing -Uri ($ReleaseUrl + '/SHA256SUMS') -OutFile $sums
    } catch { Stop-Upgrade ('download failed (' + $_.Exception.Message + '). Download the two files yourself and use -WheelFile and -Sha256.') }
    $expected = $null
    foreach ($line in [IO.File]::ReadAllLines($sums)) {
        if ($line -match '^\s*([0-9a-fA-F]{64})\s+\*?(\S+)\s*$' -and $Matches[2] -eq $WheelName) { $expected = $Matches[1].ToLowerInvariant() }
    }
    if (-not $expected) { Stop-Upgrade ('SHA256SUMS of v' + $Version + ' does not list ' + $WheelName) }
    if ($Sha256 -and $Sha256.ToLowerInvariant() -ne $expected) { Stop-Upgrade '-Sha256 and SHA256SUMS of the release disagree.' }
    if ((Get-Sha $WheelFile) -ne $expected) { Stop-Upgrade 'the downloaded wheel does not match SHA256SUMS. Do not install it.' }
}

# ---- the new runtime -----------------------------------------------------------------------------------------------------------
if ($NeedRuntime) {
    if (-not (Test-Path -LiteralPath $InstallRoot)) { New-Item -ItemType Directory -Force -Path $InstallRoot | Out-Null }
    $made = Invoke-Program $Python.Program (@($Python.Prefix) + @('-m', 'venv', $Runtime))
    if ($made.Code -ne 0 -or -not (Test-Path -LiteralPath $RuntimePython)) { Stop-Upgrade ('could not create ' + $Runtime + ' (no settings file was changed).') }
    $installed = Invoke-Program $RuntimePython @('-m', 'pip', 'install', '--quiet', '--no-index', '--no-deps', $WheelFile)
    if ($installed.Code -ne 0) { Stop-Upgrade 'installing the wheel failed (no settings file was changed).' }
    $reported = Invoke-Program $NewExe @('--version')
    if ($reported.Code -ne 0 -or -not (Test-VersionText $reported.Out)) { Stop-Upgrade ('the new runtime does not report ' + $Version + ' (no settings file was changed).') }
    Write-Host ('New runtime: ' + $reported.Out)
}

# ---- backup --------------------------------------------------------------------------------------------------------------------
$Folder = Join-Path $BackupRoot (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
New-Item -ItemType Directory -Force -Path $Folder | Out-Null
$targets = @()
if ($MoveUser) { $targets += @($Settings, ($Settings + '.onecrew-observation-rules.json')) }
$targets += @($RepoChanges | ForEach-Object { $_.Path })
$records = @()
$number = 0
foreach ($path in $targets) {
    $number += 1
    $record = [ordered]@{ path = $path; existed = [bool](Test-Path -LiteralPath $path); copy = ('{0:d3}.orig' -f $number); sha_before = ''; sha_after = $null }
    if ($record.existed) {
        Copy-Item -LiteralPath $path -Destination (Join-Path $Folder $record.copy)
        $record.sha_before = Get-Sha (Join-Path $Folder $record.copy)
    }
    $records += [pscustomobject]$record
}
$Manifest = [pscustomobject]@{ version = $Version; old_program = $OldExe; new_program = $NewExe; settings = $Settings; files = @($records) }
Write-Utf8 (Join-Path $Folder 'manifest.json') ($Manifest | ConvertTo-Json -Depth 6)
Write-Host ('Backup: ' + $Folder)

# ---- the changes and their checks ------------------------------------------------------------------------------------------------
function Get-Rest([string]$Text) {          # the settings without hooks and permissions.deny, as one comparable string
    $data = ConvertFrom-Settings $Text
    $data.PSObject.Properties.Remove('hooks')
    if ($data.PSObject.Properties['permissions'] -and $null -ne $data.permissions) {
        $data.permissions.PSObject.Properties.Remove('deny')
        if (@($data.permissions.PSObject.Properties).Count -eq 0) { $data.PSObject.Properties.Remove('permissions') }
    }
    return ($data | ConvertTo-Json -Depth 100 -Compress)
}

function Get-Deny([string]$Text) {
    $data = ConvertFrom-Settings $Text
    if ($data.PSObject.Properties['permissions'] -and $null -ne $data.permissions -and $data.permissions.PSObject.Properties['deny']) { return @($data.permissions.deny) }
    return @()
}

function Get-HandlerKey($Item, [string]$Command) {
    if (-not $Command) { $Command = $Item.Command }
    return ($Item.Event + '|' + $Item.Matcher + '|' + (Get-Norm $Command) + '|' + $Item.Args)
}

# Throws unless the user settings changed only as `hook user install` should change them.
function Test-UserSettings([string]$AfterText) {
    if ((Get-Rest $AfterText) -ne (Get-Rest $BeforeText)) { throw 'something outside the hooks of the user settings changed' }
    $denyBefore = @(Get-Deny $BeforeText)
    $denyAfter = @(Get-Deny $AfterText)
    foreach ($rule in $denyBefore) { if ($denyAfter -notcontains $rule) { throw ('a deny rule was lost: ' + $rule) } }
    $declared = @(Get-InstallDeny)
    foreach ($rule in $denyAfter) { if ($denyBefore -notcontains $rule -and $declared -notcontains $rule) { throw ('an unexpected deny rule: ' + $rule) } }
    $after = @(Get-Handlers (ConvertFrom-Settings $AfterText))
    $afterKeys = @($after | ForEach-Object { Get-HandlerKey $_ })
    $beforeKeys = @($Before | ForEach-Object { Get-HandlerKey $_ })
    foreach ($item in $Before) {
        if ($item.Args -eq $UserArgs -and (Test-OneCrewProgram $item.Command)) { continue }
        if (Test-Observer $item) {
            $same = @($after | Where-Object { $_.Event -eq $item.Event -and (Get-Norm $_.Command) -eq (Get-Norm $NewExe) -and (Test-Observer $_) })
            if (-not $same.Count) { throw ('the observation entry of ' + $item.Event + ' was not replaced by the new runtime') }
            continue
        }
        if ($afterKeys -notcontains (Get-HandlerKey $item)) { throw ('a hook entry was lost: ' + $item.Event + ' ' + $item.Command) }
    }
    foreach ($item in $after) {
        if ($beforeKeys -contains (Get-HandlerKey $item)) { continue }
        $isNew = (Get-Norm $item.Command) -eq (Get-Norm $NewExe)
        if (-not ($isNew -and ($item.Args -eq $UserArgs -or ($Observed -and $item.Args -match '^hook observe --install-key \S+$')))) {
            throw ('an unexpected hook entry appeared: ' + $item.Event + ' ' + $item.Command)
        }
    }
    $user = @($after | Where-Object { $_.Args -eq $UserArgs -and (Test-OneCrewProgram $_.Command) })
    if ($user.Count -ne 1 -or (Get-Norm $user[0].Command) -ne (Get-Norm $NewExe)) { throw 'the user hook does not run the new runtime' }
}

# The deny rules the new runtime's `hook user install` writes into $Settings, asked from that runtime (hook_cli.user_deny_rules, the list the
# install itself uses): the upgrade keeps no list of its own, so a release that adds a deny rule does not make this check fail (#99).
function Get-InstallDeny {
    $code = 'import json, os, sys; from pathlib import Path; from onecrew.v2 import hook_cli; print(json.dumps(hook_cli.user_deny_rules(Path(os.path.realpath(sys.argv[1])))))'
    $asked = Invoke-Program $RuntimePython @('-I', '-c', $code, $Settings)
    if ($asked.Code -ne 0) { throw ('the new runtime did not list the deny rules of hook user install (exit ' + $asked.Code + ')') }
    $parsed = ConvertFrom-Json -InputObject $asked.Out
    $rules = @()
    foreach ($rule in $parsed) { $rules += [string]$rule }
    if (-not $rules.Count) { throw 'the new runtime listed no deny rule for hook user install' }
    return $rules
}

# Replaces the program of the hook entries that run $OldExe, in the text itself, so every other byte of the file stays.
function Move-RepoHooks([string]$Path) {
    $file = Read-Utf8 $Path
    $script:newJson = '"' + $NewExe.Replace('\', '\\') + '"'
    $evaluator = [System.Text.RegularExpressions.MatchEvaluator] {
        param($found)
        $value = ('{"v":' + $found.Groups[2].Value + '}' | ConvertFrom-Json).v
        if ((Get-Norm $value) -eq (Get-Norm $OldExe)) { return $found.Groups[1].Value + $script:newJson }
        return $found.Value
    }
    $text = [regex]::Replace($file.Text, '("command"\s*:\s*)("(?:[^"\\]|\\.)*")', $evaluator)
    $expected = ConvertFrom-Settings $file.Text
    foreach ($item in @(Get-Handlers $expected)) { if ((Get-Norm $item.Command) -eq (Get-Norm $OldExe)) { $item.Handler.command = $NewExe } }
    $actual = ConvertFrom-Settings $text
    if (($actual | ConvertTo-Json -Depth 100 -Compress) -ne ($expected | ConvertTo-Json -Depth 100 -Compress)) {
        throw ($Path + ': something other than the hook programs would change')
    }
    Write-Utf8 $Path $text $file.Bom
}

# The same read-only call through a hook program, in an empty folder no plan governs: its exit code.
function Get-HookDecision([string]$Program, [string]$Folder) {
    $call = @{ hook_event_name = 'PreToolUse'; session_id = 'onecrew-upgrade'; tool_use_id = ('upgrade-' + [guid]::NewGuid().ToString('N'));
        cwd = $Folder; tool_name = 'Bash'; tool_input = @{ command = 'git status' } } | ConvertTo-Json -Compress
    $project = $env:CLAUDE_PROJECT_DIR
    $env:CLAUDE_PROJECT_DIR = $null
    try {
        $ErrorActionPreference = 'Continue'
        $call | & $Program hook check --scope user | Out-Null
        return $LASTEXITCODE
    } finally { $env:CLAUDE_PROJECT_DIR = $project }
}

try {
    if ($MoveUser) {
        $arguments = @('hook', 'user', 'install', '--settings-file', $Settings)
        if ($Observed) { $arguments += '--observe' }
        $settingsFolder = Split-Path -Parent $Settings
        if (-not (Test-Path -LiteralPath $settingsFolder)) { New-Item -ItemType Directory -Force -Path $settingsFolder | Out-Null }
        $result = Invoke-Program $NewExe $arguments
        if ($result.Out) { Write-Host $result.Out }
        if ($result.Code -ne 0) { throw ('hook user install refused (exit ' + $result.Code + ')') }
        Test-UserSettings (Read-Utf8 $Settings).Text
    }
    foreach ($change in $RepoChanges) { Move-RepoHooks $change.Path }

    $reported = Invoke-Program $NewExe @('--version')
    if ($reported.Code -ne 0 -or -not (Test-VersionText $reported.Out)) { throw 'the new runtime does not report its version' }
    if ($MoveUser) {
        $status = Invoke-Program $NewExe @('hook', 'user', 'status', '--settings-file', $Settings)
        $state = $status.Out | ConvertFrom-Json
        if ($status.Code -ne 0 -or -not $state.configured -or -not $state.program_found -or (Get-Norm $state.program) -ne (Get-Norm $NewExe)) {
            throw ('hook user status does not show the new runtime: ' + $status.Out)
        }
    }
    $probe = Join-Path $env:TEMP ('onecrew-probe-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $probe | Out-Null
    $newDecision = Get-HookDecision $NewExe $probe
    if ($OldExe -and (Test-Path -LiteralPath $OldExe)) {
        $oldDecision = Get-HookDecision $OldExe $probe
        if ($oldDecision -ne $newDecision) { throw ('the old and the new hook decide differently (' + $oldDecision + ' / ' + $newDecision + ')') }
    } elseif ($newDecision -ne 0) { throw ('the new hook refuses a read-only call (exit ' + $newDecision + ')') }
    if ($SimulateFailure) { throw 'simulated failure (-SimulateFailure)' }
} catch {
    Write-Host ('Check failed: ' + $_.Exception.Message) -ForegroundColor Yellow
    Write-Host 'Putting every file back...'
    $failed = @(Restore-Files $Manifest $Folder)
    if ($failed.Count) { Stop-Upgrade ('these files could not be put back, copy them from ' + $Folder + ': ' + ($failed -join ', ')) }
    Rename-Item -LiteralPath (Join-Path $Folder 'manifest.json') -NewName 'manifest.restored.json'
    Stop-Upgrade 'the upgrade was undone: every file is as it was before.'
}

foreach ($record in @($Manifest.files)) { if (Test-Path -LiteralPath $record.path) { $record.sha_after = Get-Sha $record.path } else { $record.sha_after = '' } }
Write-Utf8 (Join-Path $Folder 'manifest.json') ($Manifest | ConvertTo-Json -Depth 6)
Write-Host ''
Write-Host ('DONE: OneCrew ' + $Version + ' is at ' + $NewExe) -ForegroundColor Green
Write-Host 'Open new Claude Code sessions to use it. To go back: run this script again with the same -InstallRoot and -Rollback -Apply.'
exit 0
