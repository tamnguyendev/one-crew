<a id="duyệt-solution-trước-implement--sg01sg05"></a>

# Approving solutions before implementation, SG01–SG05

**Deployment updates 09/10/2026:** CLI/MCP conversation, solution gates, consultation runner and notification are available. Read [Instructions for Revision 9](revision9-implementation.en.md) and [Current coverage](proposal-coverage.en.md) before the design/baseline tables below. Two CLI Claude/Codex are already real durable ACK; Desktop callback and Kiro MCP live are not yet confirmed. JEV remain shadow.

Revision 8: [conversation chung CS01–CS06](shared-conversation.en.md) keeps discussions before the task, proposals/decisions and pending requests through entry. Solution approval of this document attaches to CONV/SOL revision; task implement is only born after gate. This is part of [The overall architecture](architecture.en.md), not a separate workflow next to the runtime.

Source: User requests for reduced understanding sai/rework, discussion via user-selected tool before closing solution, control of changes when deploying and quality of tasks in parallel. This is an additional design date 09/10/2026. The entry instruction applies to new task assignments; the runtime gates below are NOT fully deployed. No permissions will be revoked for tasks assigned before this change.

<a id="luồng-người-dùng"></a>

## User stream

1. Users describe the results they need; assistants at the user-selected tool clarify the situation and acceptance criteria.
2. OneCrew source survey within vi/budget read authorized and propose solution. No permission to modify product is granted. If need be, spike code execution, specifying objectives, limitations and permissions; do not consider survey as deployment permission.
3. Assistant at entry presents quick approve, explains choices, challenges assumptions, and collaborates with user to adjust. User may switch tools or consult multiple assistants. Discussion is not approval.
4. Users close the current solution. Entry records correct revision and provenance decisions; the new core grants/authorizes implementation in the closed scope. Approval solution does not grant itself shell, publication, budget or other permissions.
5. OneCrew implements slices, tests and reviews according to the acceptance of the solution. Hands over the first slices for early testing before replicating the same pattern.
6. If a solution is found to be unfeasible or needs to be changed, stop the affected part, save the checkpoint and request a change; only continue after deciding on the correct revision.

No need to rewrite long documents after each chat. A solution has a quick version for users and deployment details for workers, and revision; details are not added hidden obligations. Specs that have been used by users and enough solution content, they can be reused, without requiring review and decision.

<a id="trao-đổi-qua-nhiều-công-cụ"></a>

## Exchange through multiple tools

Clarify based on the user's next requirement: entry is the role, not tied specifically to Codex. Any mention of Codex in this document's examples can be replaced with the assistant at the user's chosen entry. Users are free to exchange with Codex, Claude, Kiro, or other tools to find solutions; Codex is not a mandatory intermediary or an approver with special privileges.

For example: request desk in Kiro → counter - defence in Claude → lock in Codex → OneCrew assign Claude implement worker. Lockable at any connected entry. The exchange tool is independent of the implement provider; changing chats does not automatically change the running worker.

OneCrew keeps shared solution: ID/revision, objectives, options and reasons, proofs, assumptions, open questions, user decisions and change requests. New entry reads the same packet to continue. Do not manually collect all private chat from every provider; only sync user content assigned to OneCrew. Tools without adapters need manual handover packets that are revision - checked; no self - synchronization is declared if not integrated.

Opinions from multiple assistants are sourced and base revision proposals. If two entries are corrected, keep both proposals for comparison, refuse to overwrite the old revision; do not use the “last message wins" rule. Users close a revision as a deployment contract. Assistants have the same advisory role, not approve on behalf of users.

When a solution needs to be changed, the request is OneCrew/task, not in the original chat. Users can read and reply from another entry on the same ID/revision; closing the chat or running out of usage does not lose the question. Specifying where to receive notifications does not mean that there is an active callback. Free to choose the exchange tool that does not grant budget or permission to send content to other chats.

The section to verify further in SG02/SG03: passes the entry holding the solution and pending request; the proposal is not overwritten; the response from another entry is valid only with the current revision. The entry platform is already in packet/inbox; the full multi - entry solution stream is still pending.

<a id="bản-duyệt-nhanh"></a>

## Quick Approval

Keep about 200–350 words, prioritizing specific examples:

- I understand the requirements: which users, what operations, observed results; 2–3 acceptance examples including critical errors/exceptions.
- How to solve: flow from input to output, reusable parts, parts to change; reasons for choosing this method.
- Assumptions and evidence: verified in source, unknown, binding backend/SDK/data; do not present speculation as fact.
- Scope and limitations: this time content, things to follow, compatibility changes or data if any.
- Testing and preliminary: What test proves what, what part of the device/environment is real; user landmarks can review soon.
- **Decisions to Close:** recommendations and alternatives only when there are significant trade-offs; time/fix limits apply.

Example Cloud Auth: Unified check credential and send credential; errors lack configuration other network errors; keep compatible caller/config supported. Specify the source fix/test different from the error confirmation APK. If the actual backend requires another mechanism, open change request, do not manually transfer auth protocol.

<a id="trách-nhiệm-và-thay-đổi-solution"></a>

## Responsibility and change solution

| Scenario | Handle |
|---|---|
| Fix compile error, rename helper, add test, retry within the closed limit | Worker does it himself, writes evidence; does not ask the user again |
| Technical difficulties, unknown can keep the solution unchanged | OneCrew holds checkpoint, creates technical review request for selected user entry; assistant at which to survey/explain in existing permissions |
| Change user behavior, UX primary, API contract, schema/migration, security, platform dependency, scope or acceptance criteria | Solution change request; entry presented and decided by the user before running the affected part |
| If you want to remove this feature, instead of using mock/stub, you can reduce the number of tests required to pass. Or, you can consider the requirement as not feasible at all. | Do not make it yourself; report the evidence and options to the user |
| Override, budget, number of recoverys or need external resources | Use request/grant correspondingly; technical review does not grant permissions on behalf of the user |

Change card includes: solution/revision root; problems and proof; why can't continue the old way; suggested options and choices; behavioral effects/file/task/test/time; which parts are stopped, which independently are still running. No user is required to read the entire log.

The entry assistant is countered and recommended, not approving the product change by itself. No response is given, wait; timeout/skip/ack is not a yes. Only the worker in the independent section, who has the approved contract, continues. The old approval is invalid for the changed revision solution; the evidence of the dependencies must be checked.

<a id="song-song-có-điều-kiện"></a>

## Conditional parallel

The default design for a feature is an implementation worker. Only split in parallel after interface/data contract and acceptance have been finalized, ownership is not overlapping, dependency is clear, and there is a person/worker responsible for matching results. Read/review permissions may be separate; reviewers do not simultaneously edit the same candidate under review.

The first slice proves pattern equals test/demo; new similar slice is extended after the agreed review milestone. Core does not allow each worker to re - select the common architecture. Splitting different files is not semantically independent enough. Tasks independent of other repo can be parallel in existing capacity.

Monitor the acceptance rate at the first review, number of rounds of correction due to misunderstanding requirements, number of solution changes and integration errors. If quality decreases, reduce concurrency/slice of work and clarify contract before increasing model/budget. There is no measurement to conclude concurrency is the cause of Kiro Crew errors.

<a id="nối-vào-runtime-hiện-có"></a>

## Connect to existing runtime

No scheduler/service/AI coordination added for all operations. Reuse spec revision, ledger request, entry packet, outbox and amendment/dependency closure.

| ID | Additions | Verification criteria | Current status |
|---|---|---|---|
| SG01 | Survey → solution review → implement | New job does not get permission to write products when the solution has not been approved; pure-read audit is not forced to approve the solution implement | Design; entry policy written |
| SG02 | Bind solution ID/hash to job/candidate | CLI/MCP/start/resume all reject missing/old approval; technical detail changes also make revision change; do not approve from feedback | Spec CLI already has revision; binding owned/native job missing |
| SG03 | Typed technical review/solution change and dependencies | Save request before notification; restart/transfer chat keep pending; stop/quarantine writer affected; don't apply candidate deflecting solution | Inbox is available. The native form for asking questions is still generic. detection/gate is not complete yet. |
| SG04 | General contract and test each slice in advance in parallel | Scope/ownership + semantic contract IDs; invalidation of dependency branch when changing solution; integration gate | Legacy DAG/amend has a foundation; owned/native integration is lacking |
| SG05 | Review output according to solution, inform the right possibilities | Reviewer checks acceptance/solution revision; outbox has revision/diff; ACK does not approve; does not inference at idle | Reviewer/feed available; solution binding and chat callback not yet available |

Order of deployment: SG01–SG02 first; SG03 and review SG05 later; SG04 after a worker is tried. No dummy solution command provided as if it could be run. `spec review/approve/diff` is available; `job submit` has not been enforced by solution approval so entry must hold the approval check.

Runtime executes hash/right/phase with code; worker/reviewer supports detection of meaning deviations. It is not possible to ensure detection of all solution deviations with prompt or text similarity. Testing by pre-acceptance example and user-viewing is still necessary.

Local inbox/terminal/feed can now keep notifications. No host adapter has been tested to wake up Codex or insert notifications into chats by itself; no promise that “OneCrew will call Codex” in its current state. When entering connection/reading status, it must put change card pending before normal result. Do not re-enable heartbeat AI when idle.
