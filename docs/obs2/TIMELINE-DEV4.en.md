<a id="timeline-dev4--triển-khai-review-0411"></a>

# Timeline dev4 — implementing the 4 November review findings

Baseline HEAD20b5baa, productff81554. Server for timeline editing, existing reuse, wheel check; no full gate, no step - by - step approval, no real runtime change.

| ID | Requirement | Check |
|---|---|---|
| TL1 | Call the correct execution interval/pre-start/wait/from output to test result; do not deduce CPU or runtime verifier | production→verification long but not checker-start; unknown |
| TL2 | Adaptive relative axis ms/sec/min/hr, no iterative label; window other duration | <1s, seconds, hours, offset/zero/missing |
| TL3 | Each job a main line clearly name/status/duration; turns and history open as needed | long name, pending, produced unverified, retry, parallel |
| TL4 | Select open line with actor/proof by source; do not keep blank; desktop/mobile readable | keyboard, source boundary, 1280/390, select/change task |
| TL5 | Medium frame/Constant/Whole history; poll not pull frame history; stale/slow hold guard | poll, switch, frozen history, current live |
| TL6 | Source checks + fixed wheel/browser/lifecycle + table giao/wiki | isolated state/project/env, registry stable, no full gate |

Cycle4: TL1–TL5 renderer/source validation, commit; TL6 wheel+docs commit. Expected commit feat(obs2): clarify task timeline with adaptive time scale. No feature OBS-2C/MR-R/CP-1/RD-A. Default to see the current turn of each step; history is still visible. Interval matching only where markers are used, no space filling or parallel double-combining. Missing data keeps unknown.
