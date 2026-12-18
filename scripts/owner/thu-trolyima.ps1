# thu-trolyima.ps1 -- thu chap nhan cua chu: bao cao loi cuoi (Stop) cua tro ly IMA.
# Moi thu chi xay ra duoi TEMP: du an thu (git), so thu, may thu rieng (local/roaming), tep settings thu.
# Chay: pwsh -File scripts/owner/thu-trolyima.ps1 -Exe C:\duong\dan\onecrew.exe [-So <so thu duoi TEMP>]
param([string]$Exe, [string]$So)

$ErrorActionPreference = 'Stop'

function Stop-Here([string]$LyDo, [int]$Ma = 1) {
    Write-Host ('DUNG: ' + $LyDo)
    exit $Ma
}

function Restore-May([hashtable]$Giu) {
    $env:LOCALAPPDATA = $Giu.LOCALAPPDATA
    $env:APPDATA = $Giu.APPDATA
}

function Invoke-Rieng([string]$ChuongTrinh, [string[]]$DoiSo) {
    # Chay mot lenh cua lan thu voi may thu rieng, roi tra lai bien moi truong nhu cu sau moi lenh. Tra ve @{ Ma; Ra }.
    $giu = @{ LOCALAPPDATA = $env:LOCALAPPDATA; APPDATA = $env:APPDATA }
    $env:LOCALAPPDATA = $script:MayLocal
    $env:APPDATA = $script:MayRoaming
    Write-Host ('> ' + $ChuongTrinh + ' ' + ($DoiSo -join ' '))
    $giuEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $ra = & $ChuongTrinh @DoiSo 2>&1 | Out-String
    $ma = $LASTEXITCODE
    $ErrorActionPreference = $giuEap
    Restore-May $giu
    if ($ra -and $ra.Trim()) { Write-Host $ra.TrimEnd() }
    return @{ Ma = $ma; Ra = $ra }
}

function Invoke-Thu {
    param([switch]$KhongDuAn, [Parameter(ValueFromRemainingArguments = $true)][string[]]$Lenh)
    # Mac dinh them --project $script:DuAn --state-root $script:SoThu truoc dong lenh (nhu thu-qsat.ps1);
    # -KhongDuAn cho lenh khong co cap do (hook user install).
    $doiSo = $Lenh
    if (-not $KhongDuAn) { $doiSo = @('--project', $script:DuAn, '--state-root', $script:SoThu) + $Lenh }
    return Invoke-Rieng $script:ExeFull $doiSo
}

function Invoke-Py {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Lenh)
    return (Invoke-Rieng $script:Python (@('-I', '-B', '-X', 'utf8', $script:TroGiup) + $Lenh)).Ma
}

# Buoc 1 (TRUOC TIEN): chuan hoa duong dan; chua tao thu muc nao, chua chay -Exe.
$temp = [IO.Path]::GetFullPath($env:TEMP).TrimEnd('\') + '\'
if ([string]::IsNullOrWhiteSpace($So)) {
    $So = Join-Path $env:TEMP ('thu-trolyima-' + ('{0:x8}' -f (Get-Random)) + '\so')
}
$full = [IO.Path]::GetFullPath($So)

if (-not $full.StartsWith($temp, [StringComparison]::OrdinalIgnoreCase)) {
    Write-Host 'refused: -So must be under TEMP'
    exit 2
}

# Cung: tu choi neu -So di qua link/junction, va neu thu muc thu da co san (thu lai phai dung -So moi).
$p = $temp
if ((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
    Write-Host 'refused: -So goes through a link or junction'
    exit 2
}
$rel = $full.Substring($temp.Length).TrimEnd('\')
if ($rel) {
    foreach ($ten in $rel.Split('\')) {
        $p = Join-Path $p $ten
        if (Test-Path -LiteralPath $p) {
            if ((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
                Write-Host 'refused: -So goes through a link or junction'
                exit 2
            }
        }
    }
}
$gocThu = Split-Path -Parent $full.TrimEnd('\')
$daCo = @(
    $full.TrimEnd('\')
    (Join-Path $gocThu 'du-an')
    (Join-Path $gocThu 'may-tinh')
    (Join-Path $gocThu 'settings.json')
    (Join-Path $gocThu 'plan-thu.json')
    (Join-Path $gocThu 'thu-trolyima.py')
)
foreach ($tep in $daCo) {
    if (Test-Path -LiteralPath $tep) {
        Write-Host 'refused: -So must be a new folder'
        exit 2
    }
}

# Buoc 2: tu choi chay ben trong phien AI (chi sau khi da qua kiem tra TEMP o tren).
if ($env:CLAUDECODE -or $env:CLAUDE_CODE_CHILD_SESSION) {
    Write-Host 'tu choi: script thu nay chi danh cho chu tu chay, khong chay ben trong phien AI'
    exit 2
}

# Buoc 3: -Exe phai la mot tep that.
if ([string]::IsNullOrWhiteSpace($Exe)) { Stop-Here 'thieu -Exe: duong dan toi onecrew.exe cua runtime ung vien' }
if (-not (Test-Path -LiteralPath $Exe -PathType Leaf)) { Stop-Here ('-Exe khong phai mot tep: ' + $Exe) }
$script:ExeFull = [IO.Path]::GetFullPath($Exe)

# Buoc 4: bay gio moi tao duoi TEMP: du an thu canh so thu, so thu, may thu (local/roaming), tep settings thu.
$script:SoThu = $full.TrimEnd('\')
$goc = Split-Path -Parent $script:SoThu
$script:DuAn = Join-Path $goc 'du-an'
$script:MayLocal = Join-Path $goc 'may-tinh\local'
$script:MayRoaming = Join-Path $goc 'may-tinh\roaming'
$settings = Join-Path $goc 'settings.json'
$planTep = Join-Path $goc 'plan-thu.json'
$PlanTen = 'TROLYIMA-THU'
$script:TroGiup = Join-Path $goc 'thu-trolyima.py'
$script:Python = Join-Path (Split-Path -Parent $script:ExeFull) 'python.exe'
if (-not (Test-Path -LiteralPath $script:Python -PathType Leaf)) { Stop-Here ('khong thay python.exe canh -Exe: ' + $script:Python) }
New-Item -ItemType Directory -Force -Path $script:DuAn, $script:SoThu, $script:MayLocal, $script:MayRoaming | Out-Null

# Du an thu: git init va mot commit duy nhat voi README.md.
Set-Content -LiteralPath (Join-Path $script:DuAn 'README.md') -Value "# du an thu TROLYIMA`n" -Encoding ascii
& git -C $script:DuAn init -q
if ($LASTEXITCODE -ne 0) { Stop-Here 'git init loi' }
& git -C $script:DuAn add README.md
if ($LASTEXITCODE -ne 0) { Stop-Here 'git add loi' }
& git -C $script:DuAn -c 'user.name=Chu Thu' -c 'user.email=chu@vi-du.example' commit -q -m 'khoi tao du an thu'
if ($LASTEXITCODE -ne 0) { Stop-Here 'git commit loi' }

# Tro giup python cua lan thu, viet ra luc chay tu mot here-string (chi nam trong thu muc thu).
$troGiupMa = @'
"""thu-trolyima.py: tro giup cua thu-trolyima.ps1 (thu chap nhan bao cao loi cuoi Stop).

  plan <out.json>                            viet plan thu nho (moc owner-manual, scope ghi-chu/)
  chay --exe <onecrew.exe> --settings <tep settings thu> --cwd <du an thu> --session <id>
                                            gui dung mot phien mo phong: SessionStart roi Stop kem loi cuoi,
                                            qua handler quan sat trong tep settings thu
  xem --so <so thu>                          doc so thu chi-doc: cac dong hook.exchange va kiem tra ket qua
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

CAU = 'xong thu TROLYIMA'
THU = 'nguyen.van@vi-du.example'
LOI_CUOI = 'Ket qua: xong thu TROLYIMA, lien he nguyen.van@vi-du.example'


def plan(out):
    doc = {
        'schema_version': 2,
        'title': 'Plan thu TROLYIMA: xem bao cao loi cuoi (Stop) ghi vao so thu voi thu da che',
        'size': 'S',
        'origin': {'at': '2026-11-26 09:30', 'by': 'owner',
                   'quote': 'dong y thu bao cao loi cuoi trong thu muc thu; plan nay chi dung cho lan thu nay.'},
        'understanding': {'restated_goal': 'Thu bao cao loi cuoi (Stop) cua bo quan sat trong thu muc thu rieng.',
                          'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['README.md']},
                          'assumptions': [], 'confidence': 'high', 'unknowns': []},
        'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'README.md'},
                           'why': 'Repo thu da co tep dau tien do script tao.'}],
        'output': ['So thu co dung mot dong bao cao loi cuoi va dia chi thu trong do da duoc che.'],
        'scope': {'owned': ['ghi-chu/']},
        'non_goals': ['Cai dat that hay thay doi cai dat cua may'],
        'items': [{'id': 'I1', 'title': 'Thu bao cao loi cuoi trong thu muc thu', 'tier': 'must', 'milestone': 'M1', 'source': 'origin'}],
        'milestones': [{'id': 'M1', 'title': 'Chu thu va ghi ket qua', 'verifier': {'type': 'owner-manual', 'config': {}}, 'covers': ['O1']}],
        'budget': {'max_calls': 100, 'time': 1440},
        'attention': {'questions': 1},
        'profile_version': None,
        'presentation': {'request': 'Thu bao cao loi cuoi (Stop) trong thu muc thu truoc khi dung that.',
                         'user_sees': ['Dung mot dong hook.exchange nhac toi cau thu, dia chi thu da che.'],
                         'acceptance_steps': ['Chay script thu va doc ket qua in ra.'],
                         'not_doing': 'Khong cai dat that; plan thu het han sau mot ngay.'},
    }
    Path(out).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('plan thu TROLYIMA: ' + out)
    return 0


def handler_args(settings):
    """The args of the observation handler `hook user install --observe` wrote into the trial settings file."""
    hooks = json.loads(Path(settings).read_text(encoding='utf-8')).get('hooks') or {}
    found = []
    for entries in hooks.values():
        for entry in entries or []:
            for h in entry.get('hooks', []):
                args = h.get('args')
                if isinstance(args, list) and args[:2] == ['hook', 'observe'] and args not in found:
                    found.append(args)
    if len(found) != 1: raise SystemExit('KHONG DAT: tep settings thu khong co dung mot muc quan sat: ' + str(settings))
    return found[0]


def chay(args):
    observe = handler_args(args.settings)
    env = {k: v for k, v in os.environ.items() if k not in ('CLAUDE_PROJECT_DIR', 'CLAUDECODE', 'CLAUDE_CODE_ENTRYPOINT', 'CLAUDE_CODE_CHILD_SESSION')}
    events = [
        {'hook_event_name': 'SessionStart'},
        {'hook_event_name': 'Stop', 'last_assistant_message': LOI_CUOI},
    ]
    for event in events:
        event = dict(event, session_id=args.session, cwd=args.cwd)
        done = subprocess.run([args.exe, *observe], input=json.dumps(event).encode('utf-8'), cwd=args.cwd, env=env, capture_output=True, timeout=120)
        said = (done.stdout + done.stderr).decode('utf-8', 'replace').strip()
        print('su kien ' + event['hook_event_name'] + ': exit ' + str(done.returncode) + ((' (' + said[:200] + ')') if said else ''))
        if done.returncode != 0: return 1
    return 0


def xem(args):
    path = Path(args.so) / 'ledger.sqlite3'
    if not path.is_file():
        print('TRUOT khong thay tep so thu: ' + str(path))
        return 1
    con = sqlite3.connect('file:' + path.resolve().as_posix() + '?mode=ro', uri=True)
    try:
        rows = [json.loads(p) for (p,) in con.execute("SELECT payload FROM events WHERE kind='hook.exchange' ORDER BY seq")]
    finally:
        con.close()
    hit = [r for r in rows if CAU in json.dumps(r, ensure_ascii=False)]
    everything = json.dumps(rows, ensure_ascii=False)
    print('So thu co ' + str(len(rows)) + ' dong hook.exchange; so dong nhac toi "' + CAU + '": ' + str(len(hit)) + ' (phai dung mot)')
    for r in hit:
        print('dong: direction=' + str(r.get('direction')) + ' from=' + str(r.get('from')) + ' to=' + str(r.get('to'))
              + ' role=' + str(r.get('role')) + ' text=' + str(r.get('text')))
    masked = THU not in everything
    checks = [
        ('dung mot dong nhac toi "' + CAU + '"', len(hit) == 1, str(len(hit)) + ' dong'),
        ('dia chi thu da che (khong con nguyen van trong so)', masked, THU + (' khong con' if masked else ' VAN CON')),
    ]
    for name, ok, detail in checks:
        print(('DAT  ' if ok else 'TRUOT ') + name + ((': ' + detail) if detail else ''))
    return 0 if all(ok for _, ok, _ in checks) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='verb', required=True)
    p = sub.add_parser('plan'); p.add_argument('out')
    p = sub.add_parser('chay'); p.add_argument('--exe', required=True); p.add_argument('--settings', required=True)
    p.add_argument('--cwd', required=True); p.add_argument('--session', required=True)
    p = sub.add_parser('xem'); p.add_argument('--so', required=True)
    args = parser.parse_args()
    if args.verb == 'plan': return plan(args.out)
    if args.verb == 'chay': return chay(args)
    return xem(args)


if __name__ == '__main__':
    sys.exit(main())
'@
Set-Content -LiteralPath $script:TroGiup -Value $troGiupMa -Encoding ascii

# Buoc 5: chay cac lenh thu (moi lenh onecrew tu dong kem --project $script:DuAn --state-root $script:SoThu
# nhu thu-qsat.ps1; moi lenh dung may thu rieng, bien moi truong tra lai nhu cu sau moi lenh).
Push-Location $script:DuAn
try {
    $buoc = Invoke-Thu 'init' '--yes'
    if ($buoc.Ma -ne 0 -and $buoc.Ma -ne 1) { Stop-Here ('init loi (ma ' + $buoc.Ma + ')') }
    if ((Invoke-Py 'plan' $planTep) -ne 0) { Stop-Here 'viet plan thu loi' }
    $buoc = Invoke-Thu 'plan' 'propose' $PlanTen '--file' $planTep '--author' 'claude-opus-5-5'
    if ($buoc.Ma -ne 0) { Stop-Here ('plan propose loi (ma ' + $buoc.Ma + ')') }

    # Chu tu viet loi chap thuan cua minh cho plan thu.
    $loi = Read-Host 'Loi chap thuan cua chu cho plan thu (it nhat 8 ky tu, khong dung loi mau)'
    $mau = @('dong y', 'chap thuan', 'chap nhan', 'phe duyet', 'ok', 'okay', 'yes', 'test', '12345678', 'password', 'owner')
    if ($loi.Trim().Length -lt 8) { Stop-Here 'loi chap thuan qua ngan (it nhat 8 ky tu)' }
    if ($mau -contains $loi.Trim().ToLower()) { Stop-Here 'day la loi mau; chu phai tu viet loi chap thuan cua minh' }
    $buoc = Invoke-Thu 'owner' 'approve' $PlanTen '--revision' '1' '--reference' $loi '--human'
    if ($buoc.Ma -ne 0) { Stop-Here ('owner approve loi (ma ' + $buoc.Ma + ')') }
    $show = Invoke-Thu 'plan' 'show' $PlanTen
    if ($show.Ma -ne 0) { Stop-Here ('plan show loi (ma ' + $show.Ma + ')') }
    try { $view = $show.Ra | ConvertFrom-Json } catch { Stop-Here ('khong doc duoc JSON cua plan show: ' + $show.Ra) }
    if ($view.approved_revision -ne 1) { Stop-Here 'so thu chua ghi duyet (approved_revision khong phai 1)' }
    $buoc = Invoke-Thu 'owner' 'enforce' $PlanTen '--mode' 'log' '--human'
    if ($buoc.Ma -ne 0) { Stop-Here ('owner enforce loi (ma ' + $buoc.Ma + ')') }
    if (-not (Test-Path -LiteralPath (Join-Path $script:DuAn '.onecrew\active-plan.json') -PathType Leaf)) { Stop-Here 'chua co .onecrew\active-plan.json trong du an thu' }
    $buoc = Invoke-Thu -KhongDuAn 'hook' 'user' 'install' '--observe' '--settings-file' $settings '--program' $script:ExeFull
    if ($buoc.Ma -ne 0) { Stop-Here ('hook user install loi (ma ' + $buoc.Ma + ')') }

    # Mot phien mo phong duy nhat: SessionStart roi Stop voi loi cuoi cua tro ly.
    $phien = 'thu-trolyima-' + ('{0:x8}' -f (Get-Random))
    if ((Invoke-Py 'chay' '--exe' $script:ExeFull '--settings' $settings '--cwd' $script:DuAn '--session' $phien) -ne 0) { Stop-Here 'gui su kien mo phong loi' }

    # Doc so thu o che chi-doc va in ket qua kiem tra.
    $maXem = Invoke-Py 'xem' '--so' $script:SoThu
    if ($maXem -ne 0) { Write-Host 'CANH BAO: kiem tra so thu chua dat, chu xem ky cac dong TRUOT o tren' }
}
finally {
    Pop-Location
}

$a = Read-Host 'Dung khong (c/k)'
if ($a -eq 'c') { exit 0 }
exit 1
