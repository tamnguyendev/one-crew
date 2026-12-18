# thu-soatso.ps1 - nghiem thu SOATSO (muc I12): chu chay MOT LAN trong terminal cua minh.
# Ghi chi duoi mot thu muc 't....' moi trong $env:TEMP; suot lan thu APPDATA, LOCALAPPDATA va HOME cung tro vao thu muc do. Mac dinh khong mo trinh duyet.
param(
  [string]$Py = 'D:\OneCrewRuns\runtime-dev43b\Scripts\python.exe',
  [switch]$MoTrang,
  [switch]$KhongMoTrang
)
# -KhongMoTrang giu cho lenh cu: mac dinh da khong mo trang; -MoTrang moi mo trang theo doi trong trinh duyet.
trap { Write-Host ('KHONG DAT: loi bat ngo: ' + $_.Exception.Message) -ForegroundColor Red; exit 1 }
$ErrorActionPreference = 'Continue'
function Stop-Here([string]$why) { Write-Host ('KHONG DAT: ' + $why) -ForegroundColor Red; exit 1 }

Write-Host 'Script nay thu hop dong SOATSO: de xuat ky nang soat-khac-hang, ban go loi duyet cua minh,'
Write-Host 'mot viec mau gan ky nang do, Kiro that su soat mot ban va nho, roi in trang viec mau.'
Write-Host 'Chi ghi duoi mot thu muc moi trong TEMP (tru dang nhap cua Kiro trong ho so that); co mot loi goi Kiro that; mat khoang 2-5 phut.'
Write-Host 'Mac dinh khong mo trinh duyet: script in duong dan tep trang viec mau de ban tu mo; them -MoTrang neu muon mo trang theo doi.'

$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$env:PYTHONPATH = $Repo
$env:PYTHONDONTWRITEBYTECODE = '1'
if (-not (Test-Path -LiteralPath $Py)) { Stop-Here ('khong thay python: ' + $Py) }
$skill = Join-Path $Repo 'docs\skills\soat-khac-hang\SKILL.md'
if (-not (Test-Path -LiteralPath $skill)) { Stop-Here ('khong thay ' + $skill) }
$tmp = $null
for ($i = 0; $i -lt 20; $i++) {
  $tmp = Join-Path $env:TEMP ('t' + ('{0:x4}' -f (Get-Random -Maximum 65536)))
  try {
    New-Item -ItemType Directory -Path $tmp -ErrorAction Stop | Out-Null
    break
  } catch {
    $tmp = $null
  }
}
if (-not $tmp) { Stop-Here 'khong tao duoc thu muc tam.' }
$P = Join-Path $tmp 'p'
$S = Join-Path $tmp 's'
try { New-Item -ItemType Directory -Path $P, $S -ErrorAction Stop | Out-Null } catch { Stop-Here ('khong tao duoc thu muc lam viec: ' + $_.Exception.Message) }
# Kiro duoc tim theo PATH roi %LOCALAPPDATA%\Kiro-Cli: tim truoc khi chuyen LOCALAPPDATA (ONECREW_KIRO_CLI da dat thi giu nguyen).
if (-not $env:ONECREW_KIRO_CLI) {
  $kiro = Get-Command kiro-cli -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($kiro) { $env:ONECREW_KIRO_CLI = $kiro.Source }
  elseif ($env:LOCALAPPDATA -and (Test-Path -LiteralPath (Join-Path $env:LOCALAPPDATA 'Kiro-Cli\kiro-cli.exe'))) { $env:ONECREW_KIRO_CLI = Join-Path $env:LOCALAPPDATA 'Kiro-Cli\kiro-cli.exe' }
}
# Suot lan thu, cac thu muc ghi duoc cua ho so tro vao thu muc tam moi: TEMP, TMP, APPDATA, LOCALAPPDATA, HOME (da thu voi Kiro that 18/12: van chay).
# USERPROFILE giu nguyen: chuyen no thi kiro-cli dung voi 'home directory not found' (dang nhap Kiro nam trong ho so that).
# Bien chi doi trong tien trinh nay; Restore-Profile tra lai nhu cu truoc khi hoi c/k (thoat som thi tien trinh ket thuc cung bien cua no).
$saved = @{}
foreach ($n in 'TEMP', 'TMP', 'APPDATA', 'LOCALAPPDATA', 'HOME') { $saved[$n] = [Environment]::GetEnvironmentVariable($n, 'Process') }
$H = Join-Path $tmp 'h'
try { New-Item -ItemType Directory -Path (Join-Path $H 'roam'), (Join-Path $H 'local') -ErrorAction Stop | Out-Null } catch { Stop-Here ('khong tao duoc thu muc ho so tam: ' + $_.Exception.Message) }
$env:TEMP = $tmp
$env:TMP = $tmp
$env:APPDATA = Join-Path $H 'roam'
$env:LOCALAPPDATA = Join-Path $H 'local'
$env:HOME = $H
function Restore-Profile { foreach ($n in $saved.Keys) { [Environment]::SetEnvironmentVariable($n, $saved[$n], 'Process') } }

function G {
  param([string[]]$A)
  & git -C $P @A 2>&1 | Out-Null
  if ($LASTEXITCODE -ne 0) { Stop-Here ('git ' + ($A -join ' ') + ' loi.') }
}
G @('init', '-q')
G @('config', 'user.name', 'thu')
G @('config', 'user.email', 'thu@localhost')
G @('config', 'core.autocrlf', 'false')
try { [IO.File]::WriteAllText((Join-Path $P 'a.txt'), "mot`n") } catch { Stop-Here 'khong ghi duoc a.txt.' }
G @('add', '-A')
G @('commit', '-qm', 'mot')
try { [IO.File]::WriteAllText((Join-Path $P 'a.txt'), "hai`n") } catch { Stop-Here 'khong ghi duoc a.txt.' }
G @('add', '-A')
G @('commit', '-qm', 'hai')

function OC {
  param([string[]]$A)
  & $Py -B -m onecrew --project $P --state-root $S @A
}

$out = OC @('skills', 'propose-file', 'soat-khac-hang', '--file', $skill) | Out-String
if ($LASTEXITCODE -ne 0) { Write-Host $out; Stop-Here 'de xuat ky nang loi (xem dong tren).' }
try { $rev = ($out | ConvertFrom-Json).revision } catch { Stop-Here ('de xuat khong tra JSON: ' + $out) }
if (-not $rev) { Stop-Here 'de xuat khong co revision.' }

Write-Host ('Ky nang soat-khac-hang ban ' + $rev + '. Ban dang duyet TOAN BO thang diem trong SKILL.md:')
Write-Host '  muc BLOCKER, SHOULD, NIT; ket luan DAT chi khi khong con BLOCKER.'
Write-Host 'Khong co gi duoc duyet mac dinh; de trong (bam Enter) thi script dung, khong duyet gi.'
$loi = Read-Host 'Go loi duyet ky nang cua ban'
if ([string]::IsNullOrWhiteSpace($loi)) { Stop-Here 'loi duyet trong; khong duyet gi.' }
if ($loi.Contains('"')) { Stop-Here 'loi duyet chua dau ngoac kep: PowerShell 5.1 bo ky tu nay khi truyen tham so, loi se khong duoc giu nguyen.' }
if ($loi.EndsWith('\')) { Stop-Here 'loi duyet ket thuc bang dau gach cheo: PowerShell 5.1 bien no thanh dau ngoac kep khi truyen tham so, loi se khong duoc giu nguyen.' }
$apOut = OC @('skills', 'approve', 'soat-khac-hang', '--revision', $rev, '--reference', $loi) | Out-String
if ($LASTEXITCODE -ne 0) { Write-Host $apOut; Stop-Here 'duyet ky nang loi (xem dong tren).' }

$helper = Join-Path $tmp 'mau.py'
$helperText = @'
import json, sys
from onecrew.ledger import Ledger
from onecrew.v2 import plan as plans, tracking_rounds
from tests.v2_fixture import AUTHOR, DECISION, plan_json, sourced
root, state, rev, what = sys.argv[1:5]
led = Ledger(root, state)
if what == 'plan':
    value = sourced(plan_json(), decisions=[DECISION]); value['scope'] = {'owned': ['a.txt']}
    role = {'name': 'soat', 'description': 'Kiro soat ban va', 'prompt': 'Ban soat ban va.', 'engine': 'kiro',
            'model': 'gpt-5.6-sol', 'tools': ['Read'], 'skill': 'soat-khac-hang', 'skill_revision': rev}
    value['assignment'] = {'guide': 'Viec mau.\n', 'roles': [role]}
    plans.propose(led, 'THUSOAT', value, AUTHOR)
    with led.transaction(write=True) as conn:
        st = plans.derive(led, conn, 'THUSOAT')
        plans.emit(led, conn, st['task_id'], 'plan.approved', {'plan': 'THUSOAT', 'revision': st['latest'],
                   'sha': st['revisions'][st['latest']]['sha'], 'by': 'owner', 'ticked': [], 'chosen': None,
                   'base_artifact': None, 'reference': 'viec mau trong so tam (ghi thang nhu test)'})
else:
    story = tracking_rounds.story(state, 'THUSOAT')
    found = []
    def walk(x):
        if isinstance(x, dict):
            t = x.get('text'); t = t.get('text') if isinstance(t, dict) else t
            if x.get('kind') == 'reply' and isinstance(t, str) and t: found.append(t)
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(story)
    if not found: found.append('(khong thay loi soat)')
    for t in found: print('Trang viec mau, lan soat: ' + t)
    with open(sys.argv[5], 'w', encoding='utf-8') as f:
        json.dump(story, f, ensure_ascii=False, indent=1, default=str)
'@
try { [IO.File]::WriteAllText($helper, $helperText) } catch { Stop-Here 'khong ghi duoc mau.py.' }
& $Py -B $helper $P $S $rev plan
if ($LASTEXITCODE -ne 0) { Stop-Here 'ghi viec mau THUSOAT vao so tam loi.' }
Write-Host 'Viec mau THUSOAT la test fixture ghi thang vao so tam (da approved san), KHONG phai loi duyet cua chu.'

$diffFile = Join-Path $tmp 'ban-va.diff'
& git -C $P diff --output=$diffFile HEAD~1 HEAD
if ($LASTEXITCODE -ne 0) { Stop-Here 'git diff loi.' }
if (-not (Test-Path -LiteralPath $diffFile)) { Stop-Here 'git diff khong tao file.' }
OC @('engine-role', 'run', 'THUSOAT', '--role', 'soat', '--ask', 'Soat ban va nay theo ky nang soat-khac-hang.', '--diff-file', $diffFile) | Out-Host
$rc = $LASTEXITCODE
if ($rc -ne 0) { Stop-Here ('Kiro loi hoac tu choi, ma ' + $rc + ' (xem dong tren).') }

$page = Join-Path $tmp 'trang-viec-mau.json'
& $Py -B $helper $P $S $rev page $page
if ($LASTEXITCODE -ne 0) { Stop-Here 'doc trang viec mau loi.' }
Write-Host ('Trang viec mau (ban tu mo de xem): ' + $page)
if ($MoTrang) {
  OC @('track', 'open', '--plan', 'THUSOAT') | Out-Host
  if ($LASTEXITCODE -ne 0) { Stop-Here 'mo trang viec mau loi.' }
}
Restore-Profile

Write-Host 'Co the bam Ctrl+C de rut lui.'
$tra = Read-Host 'Trang co ghi ban va va ky nang khong? (c/k)'
if ($tra -ceq 'c') { Write-Host 'DAT.' -ForegroundColor Green; exit 0 }
exit 1
