<a id="hồ-sơ-phát-hành-onecrew-250dev10sol64-06112026"></a>

# Release records OneCrew 2.5.0.dev10+sol6.4, 06/11/2026

Released under the supervised beta test label: <https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev10-sol6.4-beta>. This is a prerelease, not latest; no actual pre - acceptance testing.

| Item | Value |
|---|---|
| Tag | `v2.5.0.dev10-sol6.4-beta` (annotated `cfa907d`) → reviewed code `16b47d7453aa5a59d7a9986c737d4e579b4d7ef9` |
| Test-only commit | `c0404506d6989d1094f470ea8fde881eb62859ed` |
| Records reviewed | `af7a2665fd1b58b3f996dc2687edc6022f8b5932` |
| Instructions in the package | `fdc04e9d25b4f3b25e91cf455ba1ea21cd647188` |
| Remote branch | `claude/sol6-close-s5`, create new; no force, no merge to other branch |
| Wheel | `onecrew-2.5.0.dev10+sol6.4-py3-none-any.whl`, SHA256 `4f25c3991dc503aaa61ab31573fa99e948670b66e591e0e2bf68dbecd024a64f`; correct bytes of the packet frozen `final4`, no reconstruction |
| Package | `onecrew-2.5.0.dev10-sol6.4-beta.zip`, SHA256 `e105203efef9fce2d8fc4d04162e77cf1b26ec41b26d2b23f97ee8efd21fe48e`, 20 files; `SHA256SUMS` inside covers the remaining 19 files, including instructions and scripts |
| Checksum | `SHA256SUMS-release.txt`, SHA256 `6661a9bf4308857bb72469e774406e483e7bc6a222dac69a723e7d319a0e9ce0` |

<a id="đã-kiểm-khi-phát-hành"></a>

## Checked upon release

Check only integrity, delivery and instructions; do not rerun the regression because the code and wheel remain the same.

- Scanned before push, 49 new commits against tag `v2.5.0.dev10` and the whole package: 0 key, 0 username, email or host in content, 0 log or window file. Commit identifier remains `NUC@DESKTOP-7IJQ3JC`, as commits are on remote. The remaining path is just the lab directory.
- Instructional exercise: 57/57 on the build test package, 57/57 on the file downloaded from the draft. First attempt 47/57 has two causes: the lab profile PowerShell corrupted the pipe character in `init`, and the instructions for `--author` are not model code (corrected instructions).
- Reload: Draft and published versions match each byte with the built file. No login, the download command in the manual goes through URL public for `DAT`; `kiem-goi.ps1` reaches 19 files; wheel correct SHA256.
- Codex proof: Two files `read-fault-result.json` in the package in the correct bytes with the original.
- **Remote:** The tag points to the correct code that has been reviewed. The tag `v2.5.0.dev10` remains unchanged.

<a id="không-làm"></a>

## Do Not Do

No runtime lifting, no changing of hooks, registers or real registers; no SignSDK or MEP hitting. Registry, hook and config SignSDK keep the right hash. Packages `final3`, `final4` match their `SHA256SUMS`.

Unique entry point for user: [Start using](GETTING-STARTED.en.md).
