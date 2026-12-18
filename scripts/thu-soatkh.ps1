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
    $names += $name
}
Write-Host ''
Write-Host "Nhờ người soát soát kế hoạch $($names[0]) (một lần gọi thật, có thể mất vài phút)"
onecrew plan advise $names[0]
Write-Host ''
Write-Host "Lời soát và biên lai của $($names[0]) đọc từ sổ"
onecrew plan show $names[0]
