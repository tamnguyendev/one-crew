<a id="điều-hướng-thảo-luận--dr01dr06-revision-9"></a>

# Discussion routing, DR01–DR06, revision 9

**Deployment updates 09/10/2026:** CLI/MCP conversation, solution gates, consultation runner and notification are available. Read [Instructions for Revision 9](revision9-implementation.en.md) and [Current coverage](proposal-coverage.en.md) before the design/baseline tables below. Two CLI Claude/Codex are already real durable ACK; Desktop callback and Kiro MCP live are not yet confirmed. JEV remain shadow.

The design is based on the requirements for day 09/10/2026. Additionally, [conversation CS01–CS06](shared-conversation.en.md) and [solution SG01–SG05](solution-approval.en.md) have been added to the design. The following tables describe the design before implementation. The current state of the code and testing is described in the updates at the top of the page. JEV does not make any decisions on its own.

<a id="1-quy-tắc-người-dùng-nhìn-thấy"></a>

## 1. Rules for users who can see it

| The requests made at the window of the Codex | Determining the line |
|---|---|
| “Explain this solution.” | The current assistant responds directly within the chat session. No additional Codex workers are spawned. |
| “Ask Claude for a review of this solution.” | It’s a consultation with provider Claude. The results are stored and returned along with the conversation. The default assistant remains unchanged. |
| Use the Claude model X for evaluation purposes. | The pin provider and model X are supported if the adapter confirms its compatibility. It doesn’t automatically switch between models. |
| Choose the appropriate model to use in your arguments. | It allows the router to choose from a set of candidates during the recommendation process. JEV only supports making recommendations. |
| Just mention Claude in the examples, quotations, or comments. | Don’t consider it as an invitation to call Claude. |

Rules regarding symmetry when the user is in Claude, Kiro, or another entry. The command “ask Claude” applies to that particular review. The next review will still be part of the current entry, unless the user explicitly changes the default setting. The invitation to review isn’t an instruction to implement, modify, or approve a solution.

Decision order: **Designate provider/model as the explicit auto policy, if any. The current entry serves as the default for normal exchanges. This applies even when the worker preference favors Claude. When the intention to call the provider is unclear, it’s better to clarify the situation rather than trying to call multiple providers to make a guess.**

<a id="2-hai-chính-sách-riêng"></a>

## 2. Two distinct policies

| Policy | Default/Input | The right to make changes |
|---|---|---|
| Discussion routing | Current host/session; pins for each request; automatically selected when selected | The worker is not currently implementing or installing the model within the application on the host. |
| Execution routing | Profile/preference The worker has provided evidence to the task. capability/budget/quota Evidence has been provided. | According to grant/handoff, the explicit task pin is still in place. |

If the user only enters “Claude”, then the default model configured for Claude’s consultation or the verified alias will be used. The “largest model” is not set as the default. If no valid configuration exists, an error message will be displayed, or a selection prompt will be shown. The JEV parameter is not used to reconfigure the provider that has been persisted. The model is automatically selected from the persisted provider only when the user has enabled the auto-selection option. The provider target, model hint, and actually resolved model are recorded separately. If the host does not provide the exact model, it is recorded as “unknown”.

<a id="3-vị-trí-lớp-decision-ai"></a>

## 3. The position of the decision layer AI

```mermaid
flowchart TD
    U[Actual user request and current entry] --> I[Intent and routing rules]
    I -->|No delegation| H[Current assistant answers]
    I -->|Provider or model specified| G[Core checks capability, authority, and budget]
    I -->|Automatic routing authorized| F[Filter to eligible candidates]
    F --> J[Optional JEV: structured proposal]
    J --> G
    G --> C[Background consultation within the read scope]
    C --> R[Review with provenance and solution revision]
    R --> E[Shared conversation and entry receive the result]
```

TypeSafe Description JEV It’s a model for decisions that have a structured/probabilistic structure. It consists of… classify/route. This is the basis for selecting the role of the evaluator. It’s not the evidence itself that determines which model should be chosen. OneCrew. [Source TypeSafe](https://typesafe.ai/blog/introducing-system-one-models-and-jev)The code currently has a connection established. JEV Shadow; not called API It’s really important to update this design regularly.

JEV It’s important to choose options that make sense in terms of their meaning: the type of work involved (explanation/argumentation/verification), the level of complexity/risk involved, the requirements for tools and the reviewer’s independence, the size of the context, and the quality of the history based on the workload. latency/usage Evidence. Core filtering of rights/providers pin/capability The metadata quota is insufficient or outdated. It’s not possible to determine from the reset time or the number of tokens whether the quota is still valid.

Output evaluator selects candidate ID from allowlist, confidence, and abstain/reason code per schema. Do not generate arbitrary executable/tool command/provider. Send only the limited brief and necessary metadata, not the full conversation, source, or credentials. Core re-checks candidate/policy before dispatch; high probability of not self-granting authority or proving optimal selection.

Do not call JEV for all messages. Use read/append or request pin clearly. There is an evaluation with timeout/call capabilities; no infinite retries are allowed. Routes can be cached based on the type of request/context features, along with policy/capability revisions. auth/quota/capacity must be rechecked during dispatch. Do not cache them as permanent rights. Lessons are just data with evidence/version properties. They do not replace instructions or approvals.

Initially, rules + pin/current-entry; JEV are used to run shadow copies, so as to compare them with the actual results. Auto-application is only enabled after the benchmark and policy have been set by the user. Errors or abstentions do not affect the provider’s performance. The auto-application uses a deterministic fallback mechanism in the policies that have been granted or assigned unavailable/needs_decision.. There is no fallback to API for charging fees. The costs of the evaluator are recorded separately. It doesn’t matter whether these costs are included in the subscription Claude/Codex/Kiro..

## 4. Consultation lifecycle

This is a consulting unit that is tracked within the core. It isn’t a fake implementation task. Reuse supervisor/admission/usage/outbox is not necessary; no second scheduler is required.

1. The entry requires that the truth be preserved, and that ID be contributed to CONV. The solution ID/hash that needs to be reviewed is also determined. The term “solution” is unclear; please clarify its meaning. Do not choose a revision at random.
2. Core creates a consultation idempotent that involves the request ID, source entry, response destination, and route receipt. The packet is subject to review. The solution has been saved, and it’s relevant to the situation described in decisions/evidence. There are also open questions that need to be addressed, along with necessary read-only permissions.
3. The adapter calls the native Claude/worker that was selected during the private review session with scope/budget. It doesn’t send any messages to any existing chat conversations, just because the user said “ask Claude”. Sending messages to a specific chat is an action that requires proper authorization and permissions. API/CLI backend must have capability/auth verified.
4. The worker provides a verdict/comment, identifies any errors or risks, presents evidence, proposes alternative solutions, and addresses any limitations to the verification process. The comments are based on the provider/model provenance, and do not replace the current solution/approval approach.
5. The entry presents the results of the reviewer’s work, with a clear separation between the reviewer’s own synthesis/analysis of the data. The returned results do not involve any agent-based processes or discussions. A request does not trigger any self-propagation or repeated discussions.
6. If the solution changes during the review process, mark the results as belonging to the previous revision. Keep track of the history; don’t consider it as a new revision. Also, don’t waste budget by re-doing the process. Users can read or provide feedback on entries from other revisions as well.

Suggested consultation record details: ID, CONV/message/solution hash values, role, origin/destination entry, provider_requested/model_requested, selected/actual provider-model, selection_source (explicit/current-entry/rule/jev), policy/evaluator revision, status, attempts/session identity, budget/usage, timestamps, output refs, and stale reason. Minimum required status: queued/running/completed/failed/cancelled/waiting_input. The freshness of the result should be separated from the completion process. Admission/stop/reconcile/idempotency should prevent replay inference or the writer from crashing again.

The current-entry path does not create any native consultations. It only records contributions when the adapter is in sync mode. The model host may not be able to detect usage; it records it as “unknown”. Reviewing from another provider is bounded to calls/time. The user must allow for reviews within that limit. It doesn’t increase the budget or grant any permissions automatically. code/shell.

<a id="5-trả-kết-quả-lỗi-và-quota"></a>

## 5. Report results, errors, and quotas.

The command to ask for reviews and consultations ID And the status that was observed during the process of maintaining the chat session continues to be maintained. The callback is performed only when the host adapter supports this functionality. Otherwise, the result is stored within… conversation/inbox And it’s taken when there’s further interaction or communication. No promises regarding unsolicited chat messages or any kind of “heartbeat” signals. AI To create a fake callback. CLI/viewer It’s possible to wait for an event using code.

Explicit Claude is not available: an error message auth/quota/capability is reported, along with the request and evidence. It does not replace the Codex silently. The fallback mechanism is only used when the user/policy allows it during the consultation process. The actual provider is specified in the entry. If the entry is no longer valid, it does not cause the consultation to be rerun.

<a id="6-nghiệm-thu-và-thứ-tự-xây"></a>

## 6. Measurement and order of construction

| ID | Contract | Mandatory verification | Status |
|---|---|---|---|
| DR01 | The user’s pins, the current-entry default value, and the auto-separation settings are all separated from each other. | For example/quotes/mentions, the provider is not called. The current-entry does not spawn copies. Explicit models are not overridden. | Pending |
| DR02 | Discussion preferences are independent of execution. | The Claude-first-task policy does not change the default chat codex. The consultation does not change the worker/session task. | Pending |
| DR03 | JEV is proposed to be placed after the hard gates. There are also abstain/shadow… | Invalid output, timeout, stale quota, provider pin; evaluator does not grant permissions. The benchmark is automatically applied. | Pending discussion regarding integration; JEV connection/shadow already have a foundation for integration. |
| DR04 | The consultation process is limited in duration. It’s a process that requires revision, and it can be recovered after the process is completed. | Retry/crash does not indicate any duplicates. It reads the scope of the data. cancel/reconcile indicates the source of the output. The revision indicates that the data is considered stale. | Pending |
| DR05 | Return to CONV/entry according to the capabilities. | It’s either a true callback or an explicit pull. The entry is changed to retain the result. It’s not AI idle, and it’s not polling/recursive fan-out. | Pending |
| DR06 | Evaluating routing with evidence | Acceptance of the first review is confirmed. The errors that were overlooked have been identified. rework/latency/usage and the evaluation fees are also confirmed. lesson/policy will not be promoted on its own. | Pending |

After CS the ledger and adapter: rules pin/current-entry → a real consultation with Claude from the Codex entry → return and lifecycle → JEV shadow benchmark → auto policy. Expand Kiro/entry when there is live evidence available. There’s no need to wait for JEV to do the “Ask Claude to review this solution”.
