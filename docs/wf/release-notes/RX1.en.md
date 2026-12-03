<a id="rx1--release-notes-development-chưa-giao"></a>

# RX1 — release notes (development, not yet delivered)

Commit: `4b1b7b1`. Program-precedented commit: R00 (parallel M1) — **no real commits have been recorded** (release_check not inferred from d3120c6).

## Usable outcomes

What this build does, according to the release task (shortened from 04; state taken from registry):

- **W22** — Adapter checks for v2 verifier document output (source, structure, link/ID); core blocks adapter override; no R04 engine needed _(testcase: T14a complete, T23 complete)_

## Limits

- Status `partial` = has regression but the full acceptance matrix of the testcase has not been certified separately; `blocked` = needs real provider, pilot or owner.
- All tests automatically use pseudo CLI; development does not call paid providers. The real provider matrix W45 has been run ONE time on wheel `6366137` (claude 2/2 and kiro 2/2 cells pass, codex 0/2 because CLI has no → subset 4/6; only proofs that the cells run, not review quality). That is NOT the wheel of this build: no matrix or comparison for the current wheel, the real command of the codex is UNCERTIFIED (W45/T40b).
- Do not promise exactly-once for external impact; do not undo external impact that has occurred (HD-26).
- No owner acceptance; no real pilot (PL-A/PL-B).

## Install

- Wheel once from clean commit: `python -m build` (gate development build and write sha256 in `build.json`); installed on venv offline; `onecrew --version`/`control` from checkout denied (check gate's installation).
- Installment check: registry checks `installed: true` consume the right wheel (`wheel_used`).
- Hooks OneCrew for Claude Code: `onecrew hook install` by docs; heartbeat chat not enabled.

## Rollback

- Before rollback to R00 (parallel M1): run `onecrew compat scan` (W46) on the window clone; rollback only when condition 0 is blocked (B1–B4); class A events of this release are ignored silently by the older version, class B events are only on root `plan-ns:` that the older version does not see.
- Maneuver: `python -m wfkit.upgrade_drill` (fixture generation, not using real windows). Rollback does not rewind the window (no event deletion/fixing).
- Roll-forward: reconcile unknown intent (`verdict status` → `held`, `verdict release-run` is the decision to record) before root continues.

## Evidence status

- Registry RX1: complete 2, partial 1, blocked 0 (`python -m wfkit.development_gate list`).
- Gate development on a wheel: 268/268 check has a receipt, 0 red, 0 skip; snapshot intact; refused because acceptance 14 partial / 10 blocked.
- Real T54 bundle (`wfkit.release_bundle`, result `release_check`: **pass**; bundle `C:\Users\NUC\AppData\Local\Temp\wf-bundles-4b1b7b1\RX1\bundle.json`):
  - INPUTS(bootstrap) — first delivery, baseline compat pin: reached (true recognition)
  - T54.1 — script running from installation: reached (true recognition)
  - T54.2 — upgrade to ID/budget/evidence/attempt holding: reached (true confirmation)
  - T54.3 — event class, S/G/C old version: reached (true recognition)
  - T54.4 — rollback of refusal/allowance, roll-forward: reached (true confirmation)
  - T54.5 — four-state notes: reached (true recognition)
  - INPUTS rule applied: `INPUTS(bootstrap)`; first_release: true.
  - First delivery: the previous baseline is pinned d3120c6 (wheel sha256 `530189bf90d8b440bc523e0d38f0f86bab4e0cf6df3a06b5d569b241e44e5f72`), the baseline where `compat scan` models and rehearsals were installed — NOT the delivered version, not yet accepted; INPUTS(bootstrap) are not the delivery gate history.
- Do not write "already delivered", "Codex reviewed" or "owner accepted".

Four proof states (format of `release_check` T54.5, one state per line):

Code: present Fixture checks: passed Real checks: not-run Acceptance: not-requested
