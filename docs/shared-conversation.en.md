<a id="conversation-chung--contract-cs01cs06-revision-8"></a>

# Shared conversations, contract CS01–CS06, revision 8

**Deployment updates 09/10/2026:** CLI/MCP conversation, solution gates, consultation runner and notification are available. Read [Instructions for Revision 9](revision9-implementation.en.md) and [Current coverage](proposal-coverage.en.md) before the design/baseline tables below. Two CLI Claude/Codex are already real durable ACK; Desktop callback and Kiro MCP live are not yet confirmed. JEV remain shadow.

Status: design updated as per user request; the API/schema below is a proposal, not a deployed command. Add OC01/OC05/OC06 and SG01–SG05, using the same core/ledger as existing.

<a id="1-trải-nghiệm-và-ranh-giới"></a>

## 1. Experience and boundaries

User selects a conversation of OneCrew from Codex, Claude, Kiro or tool with the appropriate adapter. Assistant reads the new exchange, current solution, decision and open question; writes contribution back. Tool exchange does not require copying the content that has been successfully saved to OneCrew. Conversation exists before task; exchange does not automatically start the worker implement.

This is a general data exchange. The provider chat interface remains private. A window contains the entire request history viewer/chat of OneCrew, which is the optional part after sync works. It is not assumed that it is possible to pair native thread ID, switch hidden context or manually read the entire private history between the provider.

MVP prioritizes the same machine tools that share state-root over MCP stdio/CLI. Each adapter calls the same core transaction; no private ledgers are created. Synchronization to other machines/clouds requires separate transport and verifiable access rights, not belonging to MVP. Do not open a public control endpoint for all hosts to connect to.

<a id="2-luồng-đầy-đủ"></a>

## 2. Full stream

Revision 9 adds [discussion routing DR01–DR06](discussion-routing.en.md): from one window another provider can be asked to review a pinned solution. A consultation saves the result to CONV, does not switch the entire chat, does not create implement permissions or changes execution preferences. If not specified, the current assistant replies; auto - select model/JEV is a separate option. This section is not implemented.


```mermaid
flowchart TD
    U[User chooses where to discuss the work] --> E[Codex / Claude / Kiro / another entry]
    E <--> C[Shared conversation and context]
    C --> D[Scoped investigation / solution proposal]
    D --> S[Solution revision and review summary]
    S --> R[User discusses and challenges the proposal at any entry]
    R --> S
    R --> A[User approves the specific revision]
    A --> G[Core checks approval and execution authority]
    G --> T[Background task / worker / tests / review]
    T --> O[Partial outputs and evidence]
    O --> C
    T --> Q[Solution change request / issue requiring a decision]
    Q --> C
```

For example, in Kiro create conversation about registration CTS; Claude reads the same conversation and proposes a fix; user latches in Codex; OneCrew creates task deployment with selected worker. If Claude/Kiro is the latch, the process is similar. Entry has no privileges because of the provider name. Changing entry does not change the provider of the task running.

Users can request multiple views. By default only the assistant being asked by the user or the advisory step assigned will run; no fan-out of every message to all models. Budget advisory/survey and execution must be visible, not multiplied by creating a new conversation/task.

<a id="3-mô-hình-dữ-liệu-đề-xuất"></a>

## 3. Recommended Data Models

| Record | Content and rules |
|---|---|
| Conversation | CONV ID, workspace/project bindings, title, status open/archived, created_by; not required: task_id |
| Contribution | Message ID, conversation, seq, type user_message/proposal/critique/clarification/evidence, actor and entry provenance, reply_to, source reference, client_request_id, observed cursor, base solution revision; shared content |
| Context checkpoint | Summary + revision, covered seq interval, refs to facts/decisions/open questions, stale state; does not replace the original event |
| Solution revision | Solution ID, parent revision, brief + technical detail, assumptions/evidence, AC/non-goals, affected repos/contracts, content hash; decision documents pin hash or embedded content |
| Decision | Solution ID/hash, user selection, provenance/original answer, time; proposal/critique does not become a decision |
| Task binding | Conversation ID, solution ID/hash approved, approval reference, execution grant revision, repo baseline and existing budget lineage |
| Change request | Conversation + task/solution revision, obstacle proof, delta proposal, impacted tasks, options and status pending/answered/applied/superseded |
| Consultation/route receipt | The number of consultations is determined by CONV/message/solution revision; requested/selected/actual model, selection source, grant/usage, output/stale state, origin/destination entry. The implementation task is not required. |
| Entry binding/cursor | Host/session reference when available, conversation selected, scope permissions, last-seen seq and pull/push capability; do not treat host session ID as a native worker session |

Save in same SQLite under OneCrew; artifact/source large in immutable snapshot, DB keep ref/hash. Do not add vector DB, message broker or second scheduler. Old `entry.note` continue to read with provenance legacy; do not assume data note is full transcript or approval.

<a id="4-đọc-và-ghi-qua-mcpcli"></a>

## 4. Read and write through MCP/CLI

Current contract design group (CLI and correct call see revision9-implementation.vi.md):

| Action | Behavior |
|---|---|
| conversation create/list/attach | Create/select conversation before task; attach scope check and return context packet + cursor |
| conversation read | Summary has source, current solution, decision, pending requests and events after cursor; paging as needed |
| conversation append | Record contribution with idempotency key and provenance, pay durable ACK/message ID/seq |
| solution propose/review/diff | Save the proposed revision, compared to the approved one, presenting a fast and detailed version with the hash |
| consultation request/status/result/cancel | Contract proposed for review/explain by provider pin or auto policy; core hold budget/revision/idempotency, callback by host; not CLI already available |
| solution decide | Write user's real response to reviewing revision; do not accept approvals derived from assistant text |
| task submit from solution | Check approval + grants + idempotency in transaction before dispatch; mount immutable solution revision |
| conversation inbox/reply | Read and reply to request from any entry in permissions; stale/conflicting reply not applied |

Adapter needs two sides: MCP/CLI provides the operation; host integration or skill guides delta reading before replying and writes contribution afterwards. MCP alone does not catch every keystroke/message and does not wake the host itself. Host supports hooks, checks the hook; host only tool-call, the assistant must actually call the tool. Display sync state/ACK, write error and retry to not declare “shared” when speaking only in chat.

Only record the portion of the user who has chosen to share in conversation. Do not manually enter other account history, secrets or hidden reasoning. Large Attachment saves references with access instead of cloning every packet. When no adapter is available, specify manually handing over the packet; this is a fallback, not proof of zero-copy experience reached.

The tool reads/appends no dispatch model. discussion/read/propose permissions separate from execution control and user decision recognition permissions. `--allow-control` local currently does not prove multi-user authentication; does not grant operator control to workers.

<a id="5-concurrency-freshness-và-chất-lượng-context"></a>

## 5. Concurrency, freshness and quality context

- Append contributions use transaction and incremental sequence; retry with key/payload pay with receipt, other payloads conflict. Parallel contributions are kept with base revision; no comments due to last-write-wins.
- Replace the current solution/approve/submit with the correct revision CAS. If a new solution needs review, the old approval does not approve the new solution; the approval and task submission packages must be race-resistant. Only add one comment that does not automatically change the approved contract.
- Create an alternative draft that does not automatically revoke the permissions for the task being run. A change request affects the new executing contract by setting hold the relevant section; core blocks apply/delivery and reconcile the worker at a secure checkpoint. If the worker cannot be stopped, state the status clearly, not declaring paused.
- The context packet includes summary + delta + uncut important decision/request. There are covered_seq, truncation and retrieval refs; summary error/stale is not created fact or approval. Read on demand when needed, do not resubmit transcript at each turn.
- When network/host is lost/closed/disused, event is ACK in ledger. Pending local append keep idempotency key for retry; no authority is given from un-core ACK. Chat change does not reset task, budget or pending request.
- Output from the assistant and source/log are both sourced data. The reviewer checks consistency between solution and patch/AC; the hash mechanism does not detect any meaning deviations, so take the example of acceptance testing, test and first - pass review.

<a id="6-thông-báo-và-lifecycle"></a>

## 6. Notification and lifecycle

Task/solution events pass through existing outboxes; entry reads delta when attaching or when users interact. Local subscription/viewer can receive events by code. Callbacks to chat are only enabled when host support and live evidence is available; if not, inbox/feed is the pending view. Delivery ACK is not approval.

Do not call AI periodically just to check for new messages. Native viewer waiting for an event does not mean the model is running. When there is no active task/question to be processed, no inference loop is created; the final result is saved for later reading by the user. Do not send messages to other chats without user permission.

<a id="7-baseline-trước-triển-khai-và-tiêu-chí-nghiệm-thu"></a>

## 7. Baseline before deployment and acceptance criteria

Check current source: `entry.py` requires task_id, packet has the latest 5 notes and cursor; `entry note` writes proposal/decision but does not approve. `mcp_entry.py` has status/outputs/inbox and control submit/reply/resume/cancel; has not exposed note/append/conversation. So there is no conversation before the task or full discussion synchronization.

| ID | Requirement | Test to be achieved | Status |
|---|---|---|---|
| CS01 | Conversation independent task, binding project | Create/discuss/restart without generating worker; without cross-reading scope | Pending |
| CS02 | Contribution with provenance, cursor, ACK/idempotency | Parallel application no data loss; crash/retry no message multiplication; collision warns conflict | Pending |
| CS03 | Context summary + delta can check | Stale/truncated summary keeps decisions/open requests and fetch refs; no dummy fact/approval | Pending |
| CS04 | MCP/CLI and real read/write adapter | Two hosts connected alternately with CONV no copy/paste; missing ACK no synced message | Pending; background MCP/entry |
| CS05 | Solution approval and task/change binding | Approve/submit race, old revision, pending via host change; adapter not bypass gate | Pending; link SG01–SG03/SG05 |
| CS06 | Events/lifecycle and compatibility | Old task keeps ID/budget/authority; duplicate delivery does not duplicate action; idle does not model calls | Pending; with background outbox/runner |

First test: two entry can call the verified tool on the machine → same conversation → one entry proposes, the other entry argues → the user closes revision → a small task → runtime opens change request → reply from another entry. Record fixture and live evidence separately. Not considered both Codex/Claude/Kiro are active only because JSON-RPC smoke test pass.
