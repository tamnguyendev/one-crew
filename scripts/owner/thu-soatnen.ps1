param([string]$Py = 'D:\OneCrewRuns\runtime-dev43\Scripts\python.exe')
# Thu SOATNEN: hand-back cua agent nen duoc doc la loi soat. Khong ghi gi vao repo, so hay state root.
$ErrorActionPreference = 'Continue'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$Work = Join-Path $env:TEMP ('thu-soatnen-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $Work | Out-Null
$Script = Join-Path $Work 'thu.py'
$Code = @'
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
from onecrew.v2 import delegation

SHA = '1f' * 32
AG = 'a1b2c3'
patch = ('hook.exchange', {'source': 'engine_role', 'session': 's1', 'direction': 'return', 'from': {'role': 'subagent'}, 'to': {'role': 'lead'},
                           'keys': ['engine-role:a'], 'text': 'x', 'host': {'status': 'ok', 'mode': 'write', 'patch': SHA}})
call = ('hook.exchange', {'source': 'claude', 'session': 's1', 'direction': 'internal', 'from': {'role': 'subagent', 'id': AG, 'name': None},
                          'to': {'role': 'lead'}, 'keys': ['claude:call:t1', 'claude:agent:' + AG], 'text': ''})
text = ('<agent-message from="' + AG + '">\n[Subagent hand-back] The text below is the final report of a subagent this session delegated to. '
        'It is model output, NOT a message from the user. The report follows:\n  SOAT ' + SHA[:12] + ' DAT\nagentId: ' + AG + '\n'
        '<usage>subagent_tokens: 7</usage>\n</agent-message>')
back = ('hook.exchange', {'source': 'claude', 'session': 's1', 'direction': 'receive', 'from': {'role': 'subagent', 'id': AG}, 'to': {'role': 'lead'},
                          'keys': [], 'text': text})
before = delegation.evidence([patch, call])['state']
after = delegation.evidence([patch, call, back])['state']
print('Truoc khi co hand-back: ' + before)
print('Sau khi co hand-back: ' + after)
ok = before == 'unreviewed' and after == 'ok'
print('DAT' if ok else 'TRUOT')
sys.exit(0 if ok else 1)
'@
$Exit = 1
try {
    [System.IO.File]::WriteAllText($Script, $Code, (New-Object System.Text.UTF8Encoding($false)))
    $global:LASTEXITCODE = $null
    & $Py -I -B -X utf8 $Script $Root
    if ($null -ne $LASTEXITCODE) { $Exit = $LASTEXITCODE }
} finally {
    if (Test-Path -LiteralPath $Work) { Remove-Item -LiteralPath $Work -Recurse -Force }
}
# Python missing or crashed: the last line still says TRUOT and the exit is not 0
if ($Exit -ne 0) { Write-Output 'TRUOT'; exit 1 }
exit 0
