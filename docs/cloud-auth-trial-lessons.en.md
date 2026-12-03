<a id="cloud-auth-audit-bằng-chứng-và-bài-học-đang-đề-xuất"></a>

# Evidence and proposed lessons from the Cloud Auth audit

On 9 October 2026, task `TASK-0236a265d0ef4dd19d5cd14f8e600e95` examined source in `D:\TamNT\Workspace\1.Vimes\7.SRM` for the Cloud Auth message shown in the image. The grant excluded app edits, builds, commits and pushes to application source.

<a id="trạng-thái-hiện-tại"></a>

## Current state

The native audit completed with outcome 739. It used two additional managed calls (13 and 7 native turns), and the reviewer accepted the report. Application source was unchanged and the APK remained unverified. Four lessons from the outcome were recorded as proposals. No skill was created. [Acceptance details and limitations](native-audit-trial.en.md)

<a id="lịch-sử-trước-lần-chạy-native"></a>

## Before the native run

**At this earlier checkpoint, the task was still incomplete.** After commit `e3359e1`, continuation took the call count from 32 to 52 in about five minutes. OneCrew collected Git metadata, read the setup flow and app routes, and revised the report twice in response to review. The reviewer still found that the report omitted or contradicted data the worker had read. Observed usage at the warning checkpoint was 673,037 tokens. That figure measures neither price nor remaining subscription quota.

Request `REQ-4c43f23b52ce47d59220cff6943f4817`, revision `4041a4b678a5dfebbf128b6bd2451af2642cb5c4e80965acfc3dcac99c84de53`, was later answered “continue” based on the user’s “ok, làm thử đi” (“OK, try it”). A previous budget increase did not answer this request. The hard cap remained 10,000 calls, with a deadline of 01:44:25 on 10 October 2026, Vietnam time. Waiting did not extend it.

The worker used Claude Sonnet, with no quota-triggered provider switch. Codex repaired the runtime between runs. The trial therefore included assistance. At this checkpoint there was no accepted final report, no device reproduction and no evidence that the installed APK matched the inspected working tree.

<a id="bài-học-từ-lỗi-đã-có-bằng-chứng"></a>

## Lessons supported by observed failures

| Lessons learned | Evidence | Changes and limitations |
|---|---|---|
| A larger budget does not fix misclassification. | Outcome 573 stopped after 32 calls. The labeler inferred a quota error from “429/OAuth” in review feedback. | Classify `ReviewRejected` by type before keyword matching. Native quota handling stays in place. |
| Give the reviewer enough evidence. | Earlier feedback reported truncated receipts. The old code sent only 1,000 characters per receipt. | Provide full receipts within 45,000 characters, a manifest and up to three retrieval rounds. Keep acceptance criteria intact. |
| Preserve the worker’s evidence across steps. | Two more reviews requested the dirty-worktree status and endpoint that the worker had already read. | Keep full receipts up to 36,000 characters, deduplicate reads and receipts, and retain the latest feedback. Effectiveness on the next real run was still unverified. |
| An empty search needs a scope and page. | Outcome 414 stopped after 11 calls across different searches. | Retain query, directory and cursor to distinguish empty results in different scopes while still blocking repetition and enforcing the root budget. |
| Keep file protections in effect even when they limit the report. | At call 52, reading a file whose name contained “secret” was refused. | Record the path and cursor so the report can describe the limitation without exposing contents. Do not infer credential conditions from unread material. |
| A budget warning requires a real decision. | Twenty additional calls triggered the REQ. Usage stayed at 52 while waiting. | Pending requests produce no model calls. Continuing only resets the warning baseline and preserves total usage and deadline. |

At this earlier point, the shared ledger contained **three proposed lessons**, linked to outcomes 573 and 414. They did not become worker instructions, change routing or create a skill. Repeated attempts at one task do not count as independent recurring tasks. A lesson from a successful outcome could be added only once that outcome existed.

<a id="kiểm-thử-runtime"></a>

## Runtime Testing

- Before the real run, 57 review, owned, revision5, effort and fallback tests passed.
- A real Git fixture covered branch, detached and dirty states and preservation of the index.
- After the context-retention defect, 31 owned/search/review tests and 23 review/effort/history tests passed. After deduplication was adjusted, the final nine review tests passed.
- The native-process regression fixture emitted a ResourceWarning. Its cleanup assertions passed.
- Neither the full suite nor app/device tests had been run. These checks do not establish acceptance of the Cloud Auth task.
