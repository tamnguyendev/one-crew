<#
.SYNOPSIS
  LFIX: chủ kiểm tra chấp nhận. Sao chép dự án sang thư mục tạm, chạy init (không --shared) rồi doctor.
  Đạt khi dòng "hook in Claude Code settings" bắt đầu bằng PASS. Thoát 0 đạt, 1 chưa đạt, 2 lỗi dừng.
.DESCRIPTION
  Chỉ đọc -DuAn. Không ghi, không chuyển, không xóa gì trong dự án thật hay gốc trạng thái OneCrew thật.
  Trong lúc chạy, LOCALAPPDATA và APPDATA trỏ vào thư mục tạm rồi được trả lại như cũ.
  Không đổi CLAUDE_CONFIG_DIR, USERPROFILE hay CLAUDECODE. Không xóa thư mục tạm.
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\owner\thu-lfix.ps1 -DuAn C:\du-an -Exe C:\ban-thu\onecrew.exe
#>
param(
    [Parameter(Mandatory = $true)][string]$DuAn,
    [Parameter(Mandatory = $true)][string]$Exe
)
$ErrorActionPreference = 'Stop'
$savedEncoding = [Console]::OutputEncoding
$savedOutputEncoding = $OutputEncoding
$savedLocal = $env:LOCALAPPDATA
$savedApp = $env:APPDATA
$savedLang = $env:ONECREW_LANG
try {
    try { $Host.UI.RawUI.WindowTitle = 'OneCrew LFIX - thu' } catch { }
    $utf8 = New-Object System.Text.UTF8Encoding $false
    [Console]::OutputEncoding = $utf8
    $OutputEncoding = $utf8

    if (-not (Test-Path -LiteralPath $DuAn -PathType Container)) {
        Write-Host 'Không thấy thư mục dự án. Kiểm tra -DuAn rồi chạy lại.'
        exit 2
    }
    if (-not (Test-Path -LiteralPath $Exe -PathType Leaf)) {
        Write-Host 'Không thấy tệp OneCrew của bản thử. Kiểm tra -Exe rồi chạy lại.'
        exit 2
    }

    $tmp = Join-Path $env:TEMP ('thu-lfix-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
    $copy = Join-Path $tmp 'du-an'
    $state = Join-Path $tmp 'so'
    $localDir = Join-Path $tmp 'local'
    $roamingDir = Join-Path $tmp 'roaming'

    $duAnFull = [IO.Path]::GetFullPath($DuAn).TrimEnd([char]92)
    $copyFull = [IO.Path]::GetFullPath($copy).TrimEnd([char]92)
    $same = $copyFull.Equals($duAnFull, [StringComparison]::OrdinalIgnoreCase)
    $nested = $copyFull.StartsWith($duAnFull + '\', [StringComparison]::OrdinalIgnoreCase)
    if ($same -or $nested) {
        Write-Host 'Từ chối: bản sao tạm sẽ nằm trong thư mục dự án. Không sao chép và không ghi gì.'
        exit 2
    }

    Write-Host 'Việc này chỉ sao chép cả dự án, kể cả thư mục ẩn .git và .claude, sang một thư mục tạm mới.'
    Write-Host 'Dự án thật không bị đụng tới: không ghi, không chuyển, không xóa gì trong thư mục -DuAn hay trong gốc trạng thái OneCrew thật.'
    Write-Host 'Trên bản sao, init chạy đúng một lần và không có --shared, với --yes --box on.'
    Write-Host 'Ngay sau đó doctor chạy đúng một lần trên cùng bản sao.'
    Write-Host 'Đạt khi dòng doctor "hook in Claude Code settings" bắt đầu bằng PASS.'

    New-Item -ItemType Directory -Path $copy, $state, $localDir, $roamingDir -Force | Out-Null
    Get-ChildItem -LiteralPath $DuAn -Force | Copy-Item -Destination $copy -Recurse -Force

    $env:LOCALAPPDATA = $localDir
    $env:APPDATA = $roamingDir
    $env:ONECREW_LANG = 'en'      # the script reads the English doctor label

    & $Exe --project $copy --state-root $state init --yes --box on
    $rc = $LASTEXITCODE
    Write-Host ('Mã thoát của init: ' + $rc)
    if ($rc -ne 0 -and $rc -ne 1) {
        Write-Host 'init lỗi nên không chạy doctor. Chỉ mã 0 hoặc 1 được đi tiếp; mã 1 nghĩa là thiếu Claude hoặc chưa đăng nhập, nhưng bản sao đã được ghi.'
        Write-Host ('Thư mục tạm: ' + $tmp)
        Write-Host 'Thư mục tạm không bị xóa; xem xong thì xóa bằng tay.'
        exit 2
    }

    $out = & $Exe --project $copy --state-root $state doctor
    $line = @($out | Where-Object { $_ -match 'hook in Claude Code settings' })[0]
    Write-Host $line
    if ($line -and $line.StartsWith('PASS')) {
        Write-Host 'KẾT QUẢ: ĐẠT'
        Write-Host ('Thư mục tạm: ' + $tmp)
        Write-Host 'Thư mục tạm không bị xóa; xem xong thì xóa bằng tay.'
        exit 0
    }
    Write-Host 'KẾT QUẢ: CHƯA ĐẠT'
    Write-Host ('Thư mục tạm: ' + $tmp)
    Write-Host 'Thư mục tạm không bị xóa; xem xong thì xóa bằng tay.'
    exit 1
} finally {
    if ($null -eq $savedLocal) {
        Remove-Item -Path 'Env:\LOCALAPPDATA' -ErrorAction SilentlyContinue
    } else {
        $env:LOCALAPPDATA = $savedLocal
    }
    if ($null -eq $savedApp) {
        Remove-Item -Path 'Env:\APPDATA' -ErrorAction SilentlyContinue
    } else {
        $env:APPDATA = $savedApp
    }
    if ($null -eq $savedLang) { Remove-Item -Path 'Env:\ONECREW_LANG' -ErrorAction SilentlyContinue } else { $env:ONECREW_LANG = $savedLang }
    [Console]::OutputEncoding = $savedEncoding
    $OutputEncoding = $savedOutputEncoding
}
