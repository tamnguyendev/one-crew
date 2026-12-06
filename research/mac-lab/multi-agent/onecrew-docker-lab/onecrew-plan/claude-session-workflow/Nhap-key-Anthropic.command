#!/bin/bash
set -eu
printf '%s\n' 'Dán API key trực tiếp của Anthropic khi Keychain hỏi mật khẩu, rồi nhấn Enter. Ký tự sẽ được ẩn. Nếu được hỏi lần nữa, dán lại cùng key.'
/usr/bin/security add-generic-password -U -a sandbox -s 'OneCrew Mac Lab - Anthropic API' -w
printf '%s\n' 'Đã lưu trong Keychain. Trong /onecrew, chọn “Chạy bằng API key (tính phí)” để chạy bản 2.'
exec "$(dirname "$0")/Tiep-tuc-luot-thu.command"
