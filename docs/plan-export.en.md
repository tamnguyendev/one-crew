<a id="bản-xuất-kế-hoạch-cho-hook-phải-khớp-sổ"></a>

# Keeping the plan export used by hooks in sync with the ledger

The hook does not read the ledger when evaluating a normal command. It reads the **export** `active-plan.json`, which has two identical copies: one in the `.onecrew/` directory of the repo and one in the ledger folder. When the two copies differ, the hook follows the one in the ledger folder. The ledger is the authority; the export is merely a copy.

<a id="vì-sao-từng-có-repo-bị-khóa"></a>

## Why were some repos locked?

Before dev33, acceptance could leave the exported plan marked approved. After expiry the hook could block operations while the ledger already showed acceptance.

<a id="bản-xuất-khớp-sổ-ở-mỗi-đường-kết-thúc"></a>

## Ledger reconciliation output at each endpoint

| The occurrence of this event | Printed version |
|---|---|
| Evaluation results, including both the evaluation itself and the resulting outcomes. | `accepted` |
| The person who is in charge of doing this (`owner close`) | `closed` – Marked by the owner. Just a hook for holding. |
| No reports have been received yet. | `stopped_with_report`; hook is still retained |
| Proofread and corrected the text. | The new version, `approved` |

Acceptance of job X while job Y is holding repo does not change the output of Y.

<a id="doctor-báo-gì"></a>

## What does the doctor report?

`onecrew doctor`, item “plan is open”:

- **FAIL** (mode `log`: WARN) when the file for the hook still holds the repo whose log is accepted or the host is closed. The message states what is done, what is file, what is time, what is log and the correction command.
- WARN When the two versions of the state records differ from each other.
- PASS when the output matches the ledger.
- The item is still open, and its expiration date has not passed yet. It remains FAIL as it was before.

`doctor` It simply reads the records, without any actual recording being made.

<a id="cách-sửa"></a>

## Fix approach

```
onecrew --project <repo> --state-root <sổ> hook export <plan>
```

The command regenerates the project and ledger copies of the active plan export from the ledger.

<a id="hook-tự-thả-bản-xuất-hết-hạn"></a>

## Hook released its entire stock of products after the expiration date.

Only if the output has expired and the hook is about to block it, `hook check` opens a read-only window. It passes the command when the window that says it (same job code and same contract code) is accepted or the master is closed. The hook does not log the output and does not record it.

All other cases remain blocked as before.

- The process is still open. There have been no reports regarding it, or it has been closed with the response “closed”.
- ledger missing, unreadable, or locked for too long;
- The printed version of the contract is different from the version that was actually accepted and approved.
- The export names a different ledger from the one resolved for the project. Resolution uses the hook’s explicit state root, project binding, registry or default. The export cannot select its own authority.
- The published version lacks sufficient information for comparison purposes. It’s a very old version of the document.

<a id="giới-hạn"></a>

## Limitations

- Old releases that have not expired still keep repo by its own rules; `doctor` reports and `hook export` fixes.
- When a command is executed from that repo, but nothing is written to it, then there is no time limit. Therefore, the rules that prohibit commands from being executed in the old version still apply until someone else executes the command again.
- Every time a command expires, it waits until someone issues another command to continue reading the logs.
- If someone else is holding the repo, then it’s not possible to transfer or release the item from that person’s possession. It’s only possible for the owner of the item to take over the repo.
- If the export cannot write the file, it only prints a warning. Use `doctor` to detect the problem.
- Hook has installed the older version of OneCrew, which doesn’t have this feature at all.
