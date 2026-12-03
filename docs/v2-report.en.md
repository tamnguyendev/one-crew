<a id="v2-việc-4-báo-cáo-một-trang-từ-sổ-plan-report-plan-digest"></a>

# One-page reports from the ledger in v2 task 4 (`plan report`, `plan digest`)

The owner asks three questions: **where to, why, and what remains**. The following two commands answer with a single text page, generated from the ledger, without calling a model or network.

```
onecrew --state-root <state-root> plan report <tên> [--revision N] [--out FILE]
onecrew --state-root <state-root> plan digest [--out FILE]
```

- **Read-only.** The ledger opened with sqlite `mode=ro`; no command writes events, requests, or files to the state root (including `sync_refusals`, which writes to the ledger, does not run here). The only thing written is `--out`, and `--out` in the state root is rejected.
- Find the plan by name in both the root state; the directory of the receipt (not `--project`) indicates where the hook and repo logs are located.
- Vietnamese label. Text taken verbatim from the ledger/contract within «…»; **no truncation**, long lines wrap at 110 characters. Time is this machine's clock, format `2026-10-18 22:54`. If source is missing, print "no data" / "no hook log", do not guess.

<a id="bốn-dòng-kết-luận-đầu-trang-trước-mục-1"></a>

## Four lines of conclusion (header, before entry 1)

Infer solely from the ledger: `Kết luận: XONG | HỎNG | DỪNG | ĐANG CHỜ` (accepted → DONE; a milestone fails all fix attempts → BROKEN; plan stopped → STOPPED; otherwise PENDING); `Vì sao:` failed milestone + exit line/reason from the receipt (exit code, timeout, last line of stderr/stdout, or reviewer conclusion), or "all milestones passed"; `Còn gì:` unmet output, missing passed milestone in should, unknown still open, or "nothing remains"; `Bạn cần làm:` accept | approve version N | answer question | none (plan stopped with no open questions: "decision to stop work").

<a id="bảy-mục-đúng-thứ-tự-thường-dưới-60-dòng"></a>

## Seven items (in the right order, usually less than 60 lines)

| # | Item | Read from where |
|---|-----|-----------|
| 1 | What is the level of output achieved? | The contract has `presentation` (request, user_sees, acceptance_steps) then print the Vietnamese words of the owner and the line `Tiến độ`; without the `output` (English) print the entire coated and verdict end. DAT when all coated it is `passed`. |
| 2 | Milestones and verdicts | Each marker: result, `by`, sha artifact (7 characters), number of edits used/`max_repairs`. |
| 3 | Budget minutes | From the first to the last event of the plan (all copies) compared to `budget.time`; line `Lệnh: chưa đếm được`. |
| 4 | A stopover | `<thư mục biên nhận>/.onecrew/violations.jsonl`, filter as planned: *wait for test* (reason starts with "Milestone" or has "stop block cap"), *out of range* (remind scope/owned/outside/refused; print 3 most recent reasons), *other*. |
| 5 | Questions | All `requests` of the plan: open/open answers, questions and verbatim answers; used limits. |
| 6 | Running outside of control | `git log HEAD` In the repository, the number of items that can be reviewed is around *times. Start → End Event*; Commit has an inconsistent tree structure `artifact_sha` The acknowledgment that is printed is marked as **suspicious** (short text + title). |
| 7 | Parking areas | Item *should* has no landmark covered it, number of times `attention.exceeded`, unknown open (closed by event `unknown.closed`). |

## `plan digest`

One line per plan: name, status, milestone reached/total (latest build), `cần bạn làm gì:` (acceptance | approve build N | answer question | none; if a stopped plan has no open questions, "decision made on stop"). Open plans come first, newest event first, max 10 lines (if more, one line "N more open items"). Closed plans merge into one line: `N việc đã đóng: a nghiệm thu, b dừng, c hỏng`; *failed* = currently `approved` but a milestone failed and fix attempts exhausted.

"What needs to be done" is inferred from the status, pending approval, open question, and owner-manual milestone; AI-fix or command/reviewer milestones that have not run are "nothing" (the ledger does not know if AI is still working).

<a id="giới-hạn-đã-biết"></a>

## Known limits

- Uncounted orders (no calls in the log); no token count.
- **Out-of-control run is an approximation**: only `HEAD` branch, measured by commit time between first review → last event (seconds); valid commits after the final verdict, or working trees differing from the commit tree, may be flagged as suspicious; `.onecrew/` is not in the artifact but may be in the commit tree. No receipt directory or git read error prints "no data".
- Section 3 includes revisions of the plan, which may be longer than the actual working time.
- "Why" only says the recorded receipt condition (exit code, end of output); does not explain the cause.
- If the contract cannot be read (file has changed), items 1, 2, 7 and the Remaining/Why lines print "no data" while ledger items still output.
