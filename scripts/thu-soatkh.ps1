# Thử người soát kế hoạch (SOATKH): đề xuất các kế hoạch của tệp mẫu, soát kế hoạch thứ nhất bằng người soát thật,
# rồi in lời soát và biên lai (hãng, model, sha bản) đọc từ sổ. Script không tự viết lời soát.
# Chạy trong thư mục của dự án cần thử; lệnh onecrew lấy từ PATH.
$ErrorActionPreference = 'Stop'
$sample = Get-Content -Raw -Encoding UTF8 "$PSScriptRoot\..\examples\soatkh-ke-hoach-mau.json" | ConvertFrom-Json
$dir = Join-Path $env:TEMP ('soatkh-' + [guid]::NewGuid())
New-Item -ItemType Directory $dir | Out-Null
$stamp = Get-Date -Format 'MMdd-HHmmss'
$names = @()
$i = 0
foreach ($plan in $sample.plans) {
    $i++
    $name = "SOATKH-MAU-$stamp-$i"
    $file = Join-Path $dir "p$i.json"
    $plan | ConvertTo-Json -Depth 30 | Set-Content -Encoding UTF8 $file
    Write-Host "Đề xuất kế hoạch $name ($($plan.title))"
    onecrew plan propose $name --file $file --author claude-opus-5-5
    if ($LASTEXITCODE -ne 0) { Write-Host "LOI: onecrew plan propose $name that bai (ma $LASTEXITCODE). Dung lai."; exit 1 }
    $names += $name
}
Write-Host ''
# Without an owner-rules file in the ledger's state root, advise records "inconclusive: no owner-rules file" and never calls the reviewer.
# `plan rules init` copies the repository's own sample rules (examples/owner-rules.*.md) there and never overwrites an existing file.
Write-Host 'Dat file luat cua chu (onecrew plan rules init: chep mau examples/owner-rules.vi.md vao so neu chua co, khong ghi de):'
onecrew plan rules init
if ($LASTEXITCODE -ne 0) { Write-Host "LOI: onecrew plan rules init that bai (ma $LASTEXITCODE). Dung lai, chua soat."; exit 1 }
Write-Host ''
Write-Host "Nhờ người soát soát kế hoạch $($names[0]) (một lần gọi thật, có thể mất vài phút)"
# The reviewer is pinned here: the sample plans are written by a Claude model, so the default (Claude) reviewer would be refused as the author.
onecrew plan advise $names[0] --provider kiro --model gpt-5.6-sol
if ($LASTEXITCODE -ne 0) { Write-Host "LOI: onecrew plan advise $($names[0]) that bai (ma $LASTEXITCODE). Dung lai, khong doc so."; exit 1 }
Write-Host ''
Write-Host "Lời soát và biên lai của $($names[0]) đọc từ sổ"
$shown = (onecrew plan show $names[0] | Out-String)
$code = $LASTEXITCODE
Write-Host $shown
if ($code -ne 0) { Write-Host "LOI: onecrew plan show $($names[0]) that bai (ma $code)."; exit 1 }
# The owner must never judge a review that did not happen: stop unless the advice is usable and carries a gaps part.
try { $advice = ($shown | ConvertFrom-Json).advice } catch { $advice = $null }
if ($null -eq $advice) { Write-Host 'LOI: khong doc duoc loi soat tu plan show. Khong co lan soat that, dung lai.'; exit 1 }
if (-not $advice.usable -or $null -eq $advice.gaps) {
    Write-Host 'LOI: lan soat nay khong dung duoc (usable=false hoac khong co phan cho thieu). Khong co lan soat that, khong tra loi cau nghiem thu.'
    foreach ($a in $advice.answers) { Write-Host ("  " + $a.id + ": " + $a.verdict + " - " + $a.note) }
    exit 1
}
Write-Host 'OK: da co mot lan soat that va dung duoc.'
exit 0
