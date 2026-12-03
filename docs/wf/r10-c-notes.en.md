<a id="lượt-10--agent-c-console-utf-8-lệnh-powershell-readmema-trận-audit-92"></a>

# Round 10, agent C — UTF-8 console, PowerShell commands, README/matrix and AUDIT-92

## 1. Console cp1252

- Re-create (wheel dev9 preset `D:\OneCrewRuns\sdk-trial\venv dev9`, not PYTHONUTF8, `PYTHONIOENCODING=cp1252`, `ONECREW_LANG=vi`): `onecrew.exe --help` exit 1: `File "...\onecrew\v2\cli.py", line 106, in main` (`print(... help_lines() ...)`) then `UnicodeEncodeError: 'charmap' codec can't encode character '\u1ed9' in position 1632: character maps to <undefined>`. (Some verbs like `plan present` have re-configured the stream itself so there are no errors; errors are exposed in `--help` Vietnamese and verbs printed with `print` are usually.)
- Fixed: `onecrew/console.py` (`force_utf8` + `main`): `reconfigure(encoding='utf-8', errors='replace')` for `sys.stdout`/`sys.stderr` once at the beginning of the console script and call `onecrew.v2.cli.main`; `pyproject.toml`: `onecrew = "onecrew.console:main"` and module `onecrew.console` in `py-modules`; `onecrew/__main__.py` (checkout) call `force_utf8` before `onecrew.cli.main`; `tests/test_g1_core.py` change the entry script pin line. No file encoding changed; under `PYTHONUTF8=1` the output is the same as each byte (with test).
- Red front: `tests.test_wf_r10_console_utf8` — `Ran 6 tests ... FAILED (failures=3, errors=1)` (no `onecrew.console`; `python -m onecrew --help` crash). Green back: `Ran 6 tests ... OK`.
- Registry: `check.r10_console_utf8` (R02, `installed: false`).
- Test on real wheel: build wheel from worktree copy into `D:\OneCrewRuns\r10c-tmp\wheel`, install venv NEW `D:\OneCrewRuns\r10c-tmp\venv` (no touch `venv dev9`): `--help` with cp1252 + vi exit 0 (dev9: exit 1); `plan show/present/report` on VERSION SAO window `state-sdk-trial` exit 0.
- In addition to the scope of C: `tests.test_g1_core`, there are also 2 additional “red” tests that are not due to changes in this scope. These are `test_every_v2_module_is_shipped` (`onecrew.v2.verifiers.output_refs` was added by another agent; `py-modules` has not yet been entered). And `test_the_model_id_is_written_in_one_module_only` (`docs/wf/TAKEOVER-CLAUDE-2026-10-24.md` still has its ID; BAO-CAO has had its ID removed in this round; TAKEOVER is historical data and does not belong to the scope of C).

<a id="2-lệnh-powershell-windows-powershell-51-powershell--noprofile--file"></a>

## 2. Command PowerShell (Windows PowerShell 5.1, `powershell -NoProfile -File`)

Scan control bytes in `docs/wf/**` and `README.md`: correct 2 TAB characters in `...\wf-dev-logs\t28-e1-before-split` path (TAKEOVER, AUDIT-92.md) and 2 escape `\t` in JSON (audit-92.json, overrides.json) as directory to `wf-dev-logs<TAB>28-e1...`; edited to `\t28-e1-before-split`. No other `\v` or bytes < 0x20. Re-scan: clean.

The command blocks in BAO-CAO entry 2 and entry 6 were bash (path `D:/...`, `sha256sum`, quotes at the top of the line — PowerShell interpreted as expressions, so not running). Rewritten as powershell block: `$py` full path (not using `python` bare), `& "..."` for all paths with spaces, `Get-FileHash`, `Set-Location`, `$env:PYTHONUTF8 = "1"` for wheel dev8/dev9. README with wheel construct and try (PowerShell).

| # | Order (shortened) | Exit code | Notes |
|---|---|---|---|
| A1 | `Get-FileHash -Algorithm SHA256 $pkg\wheel\onecrew-2.2.0.dev8-py3-none-any.whl` | 0 | `C3692AA11D71D6E8...` matching report |
| A2 | `& $py -m venv "...\r10c-tmp\venv wf 4b1b7b1"` (path with spaces, temporary venv `D:\OneCrewRuns\venv wf 4b1b7b1`) | 0 | |
| A3 | `& "$venv\Scripts\python.exe" -m pip install --no-index --no-build-isolation $whl` | 0 | |
| A4 | `& "$venv\Scripts\onecrew.exe" --help` (`PYTHONUTF8=1`) | 0 | |
| A5 | `& $py -I "$pkg\verify\verify_package.py"` (No parameters = usage) | 2 | Usage, as designed |
| A6 | `& $py -I "$pkg\verify\legacy_continuation.py"` (no parameters) | 2 | Usage, as designed |
| A7 | `& $py -I "$pkg\verify\verify_package.py" --self-check-only` | 0 | `self-check-ok` |
| A8 | `& $py -I "$pkg\verify\legacy_continuation.py" --self-check-only` | 0 | `self-check-ok` |
| B1 | new wheel: `onecrew.exe --help` (cp1252, `ONECREW_LANG=vi`, no PYTHONUTF8) | 0 | dev9: 1 |
| B2 | `onecrew.exe --project ...\vn-sign-sdk --state-root ...\state-sdk-trial plan show sdk-trial-vn-sign-sdk-20261026-engine` | 0 | ledger COPY |
| B3 | `... plan present <plan>` | 0 | |
| B4 | `... plan report <plan>` | 0 | |
| B5 | `... plan lint --file examples\v2-plan-l1.json` | 1 | red lint intentionally (fixture), no crash |
| B6 | `... plan show --help` | 0 | |
| R1-R4 | README: `pip wheel . --no-deps -w $out`, `venv`, `pip install`, `onecrew --help` (run in worktree copy) | 0, 0, 0, 0 | |
| - | `plan approve ... --state-root D:\TamNT\Workspace\11.OneCrew\state-v2-real` (BAO-CAO item 6, two commands) | Not run | not executed (writes the live ledger) |
| - | `verify_package.py <pkg> <work dir mới>` and `legacy_continuation.py <pkg> <work dir mới>` full (BAO-CAO section 2) | Not run | run long, create venv and temporary window; syntax checks only with usage and `--self-check-only` |

(Exit code -1 when concatenating `| Select-Object -First n` is due to PowerShell closing pipe, not command error; table re-measurement is equal to `| Out-Null`.)

<a id="3-readme--ma-trận-provider--so-sánh-w45"></a>

## 3. README / matrix provider / comparison W45

Facts (log `D:\OneCrewRuns\wf-dev-logs\w45-matrix-6366137.txt`, `w45-matrix.txt`, `D:\OneCrewRuns\wf-w45-matrix-6366137\matrix.md`): W45 matrix has been run twice — on wheel `ceb46c6` and on wheel `6366137` (25/10 02:22Z) — same result 4/6 (claude reviewer/advisor reached, kiro reviewer/advisor reached, codex 2 cells "unverified" because CLI does not have). No matrix or comparison for wheel dev8 (`4b1b7b1`) or dev9 (`da96db8`); bundle RP in `4b1b7b1` rejected T54.5 "comparison missing". No new provider running, no comparison fabricated.

Fixed:
- `docs/wf/release-notes/` (11 release files): line "Actual command form of codex/kiro NOT VERIFIED" contradicts actual run by claude/kiro → state correct wheel `6366137`, 4/6, not this build's wheel, codex not verified; line RP "Six cells ... only via fake CLI" → 4/6 ran real CLI on `6366137`, no comparison with current wheel, T54.5 "comparison missing". `tools/gen_release_notes.py` fixes both sentences. Do not rerun generator: round 8 parameter (gate, bundle index in %TEMP%) is not recorded anywhere; rerun would change commit/gate/bundle; replace two strings in 11 output files, equivalent to one regeneration with same input.
- `README.md` adds “Shared workflow test build (2.2.0.dev9)” with its development status, the PowerShell commands to build and install the wheel, the UTF-8 notes, and the precise scope of the W45 matrix.
- BAO-CAO item 5 (bullet W45): specify matrix belonging to `6366137` (and previous `ceb46c6`), not for dev8/dev9. item 6 point 5 (cp1252) error: from "unfixed" to "fixed in source code, not in wheel dev8/dev9 installed". Remove model review id from report (test g1 prohibits model id outside `claude_cli.py`).
- `wfkit/provider_evidence.py`: not edited (no matrix/README deviation in code).

## 4. AUDIT-92

Path of generation: `overrides.json` -> `tools/audit_merge.py 4b1b7b1 D:/OneCrewRuns/wf-handover-4b1b7b1/gate D:/OneCrewRuns/wf-handover-4b1b7b1` -> `AUDIT-92.md` + `audit-92.json`. Restart audit_merge on the old input for byte-like commit results (check before editing). Data is unchanged: 92 ID, Done 62, Partial 26, Blocked 4; no state changes, no Partial is raised to Done.

| Series | Change | Reason |
|---|---|---|
| W32a (Done) | `missing` "E17 'ETA delay' has no private test" -> none + reference `tests.test_wf_exceptions...test_approved_upper_bound_same_cause_dedup_and_six_hours_quiet`; type D | registry T36b E17 extracted the correct test (exists in tests/); Done can not include "failed test" |
| W33b (Done) | "race 'held' once, need to see more" -> none + `tests.test_wf_w33b_evidence` (`test_t15c_e8_an_attempt_admitted_by_another_caller_is_never_dispatched_again`); type D | race modified turn 6b (DEV-LOG 25/10; BAO-CAO section 3) |
| W07, W08, W09, W18 (Done) | `missing` "Registry Txx: partial -> complete" -> none + "registry Txx complete" (checked: T06, T22, T31, T17b = complete); type D | The work is done. |
| W17 (Done) | `missing` "Registry T28: partial -> complete" -> clarify: DoD W17 done; T28 acceptance partial-by-construction (E1 run manually 114/114, not check gate); type D | registry T28 remains partial; conflicts with WK05a |
| WK01...WKX2 (13 Partial lines) | `evidence` rewrite from current registry and `release-check.json` real in bundle; `missing`/`next` add bundle result; fix sentences "Run bundle on last artifact" (runned), "E5/E16 not done turn 7" (WK04b, done), "Record E1 to registry" (WK05a, written) | old note conflicts with `missing` same line and with checked package |
| W40-R01...RX2 (11 lines Partial) | `evidence` from `release-check.json` true (10 pass, RP refused T54.5), remove INPUTS false from 6366137 | INPUTS(bootstrap) reached from 4b1b7b1 |
| Type of cause | line missing review/experiment only thu/giao: C -> E (25 lines); C holds at WK04a, WK05a, WKP, W40-RP, WKPL | BAO-CAO says "E: full 30, C: 0" and JSON says C; unified C 5 lines, E 30 |
| W40-RP, WKP | Added: no comparison W45 for current wheel (T54.5) | release-notes match and README |
| "ROUND6-PENDING" | not in md/json/overrides/fill (only the usual `pending` string in test name) | - |
| "full local done" | not found in AUDIT-92; BAO-CAO describes C/E properly | - |

Classification of missing sections of lines not yet Done (after editing): A 0, B 0, C 5, D 0, E 30. Eighteen Done lines labeled D are edited notes (7 lines this turn edit).

Do not do: do not edit `wfkit/development-manifest.json` (files I change will deflect pins until manifest owner freezes); do not edit `TAKEOVER-CLAUDE-2026-10-24.md` in addition to the character TAB in the path.
