<a id="timeline-dev5--đóng-3-p2-và-2-p3-của-review-dev4"></a>

# Timeline dev5 — closing three P2 and two P3 findings from the dev4 review

Source: review and user request dated 04/11/2026; baseline525c361. Scope UI on OBS-2A/B, reusable tracking/evidence, snapshot/restore and existing wheel builder/checker. No permissions change, ledger, engine, real runtime; no full gate, push/tag or takeover.

| ID | Issue / expected output | Negative control |
|---|---|---|
| U5-1 | Poll does not close source/timestamp disclosure read, same task/time | API trial enable extends_to_now through fetch test; open disclosure and wait for real poll; keep open |
| U5-2 | Grid lines and labels use the same time ticks | Use intervals that do not divide evenly (21/111 ms). Compare the relative tick positions in every row. |
| U5-3 | Gantt Progress tab; reduced technical details | Check viewport1280x720/390x844 after click, no test-scroll; table folded by turn |
| U5-4 | Whole history opens in turn the old; About the current speaks right effect | Select all with old rows; return collapsed old rows, return to current window |
| U5-5 | Priority details name/result/duration/output; keep the whole provenance | The artifacts involve two events with only one output. current/old/inheritance is not mixed together; the results are unified. |

No rebuilding of evidence system. Gom artifact only in the presentation of the node/pass filtered range; keep source, role, generation and read-only open door. ID/technical status can still be found in disclosure.

Check source before wheel:49 unit,70 assertion per screen size, regression OBS-1 Gantt/clock/evidence/slow25/switch by range. Handover and coverage recorded snapshot/receipt last; this document does not self-certify the takeover.
