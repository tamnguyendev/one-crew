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
Write-Host "Nhờ người soát soát kế hoạch $($names[0]) (một lần gọi thật, có thể mất vài phút)"
# The reviewer is pinned here: the sample plans are written by a Claude model, so the default (Claude) reviewer would be refused as the author.
onecrew plan advise $names[0] --provider kiro --model gpt-5.6-sol
if ($LASTEXITCODE -ne 0) { Write-Host "LOI: onecrew plan advise $($names[0]) that bai (ma $LASTEXITCODE). Dung lai, khong doc so."; exit 1 }
Write-Host ''
Write-Host "Lời soát và biên lai của $($names[0]) đọc từ sổ"
onecrew plan show $names[0]
exit $LASTEXITCODE
