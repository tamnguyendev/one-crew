# Working context by consumer (2.4-B)

Applies to version 2.4.0.dev1, milestone 2.4-B. Implementation: `onecrew/v2/working_context.py`, called from `knowledge.for_native`, `common_executor`, and `engine`. Tests: `tests/test_v24_b_context.py` (sb01–sb10) and `tests/test_v24_b_installed.py`.

<a id="1-onecrew-ghi-gì"></a>

## 1. What OneCrew records

Each native attempt that receives a 2.3 `knowledge-package` or reads files through 2.4-A gets **one** `knowledge.delivered` event (class A, on the `plan-ns:` root). OneCrew records it after selecting the knowledge and executing the read requests, **before launching the worker**.

```json
{"plan": "P1", "node": "C", "generation": 0, "attempt": "ATT-…", "task": "TASK-…", "base": "<snapshot worker đã thấy>",
 "package": "<blob của gói>", "revision": "<revision của gói>", "delivered": ["ctx-…"],
 "entries": [{"id": "ctx-…", "use": "fact", "must": true, "event": 41, "sources": [{"path": "a.txt", "blob": "<git blob>"}]}],
 "consumer_paths": ["a.txt"], "sources_read": {"tree": "<cây đã ghim>", "blobs": {"src/lib/x.py": "<git blob>"}},
 "delta": {"…": "khi có"}, "grants_authority": false}
```

- There is one delivery record per attempt. Restarting does not create a duplicate. Reconstructing the candidate after a controller crash does not rewrite the record. The original records what was actually delivered.
- A node that receives neither knowledge nor file reads has no delivery event. Its prompt, schema, and receipt retain their 2.3 behavior.
- The managed executor’s `dispatching` intent points to this event via `knowledge_delivered` without copying it.
- The ledger and the package blob hold the data. No additional store is required.

<a id="2-delta-là-gì"></a>

## 2. How the delta is computed

The delta compares the package actually delivered with what the **same selection code would choose now for the same consumer**, using exactly the files the worker saw. That is the attempt’s `base` snapshot: its starting files, input artifacts, and any partial candidate carried forward. A withdrawn, archived, or superseded item appears under `withdrawn` with its reason. A change of use (for example, fact to lead), applicability, or version appears under `changed`. A newly relevant mandatory item appears under `added_mandatory`. The delta contains IDs and reasons, without history or old text.

- At a **safe point** (continuation or a new generation after a hold or rerun), the new attempt’s package carries a `delta` against the node’s previous attempt. A withdrawn item appears only in `delta.withdrawn`, never in `entries` or `requested`. If the carried partial candidate was built while that item was still being delivered, set `delta.recheck_partial: true`. The receipt records `knowledge.delta`.
- The adapter runs once per call and retains no model session. There is no mid-run delivery channel. A worker receives the delta only at a safe point.

<a id="3-consumer-đang-chạy-hay-đã-xong-nhưng-chưa-kiểm"></a>

## 3. Consumers that are running or have finished but await verification

OneCrew calls the same decision function, `working_context.decide`, before publishing a candidate as the node result (including via `engine.step`, crash recovery, or release of a retained or paused candidate), before checking it with `engine.verify`, **and again inside the transaction that records the verification result**. The read-only inspection commands use this function too.

| Change | Decision |
|---|---|
| A delivered `must` or `fact` item was withdrawn, superseded, or archived | Recheck |
| A delivered `fact` is no longer a fact or has a newer version | Recheck |
| A `must` item has a newer version | Recheck |
| A new mandatory item applies to this node. For a node with no delivery, the item must have been recorded in the ledger after the attempt started. | Recheck |
| A project file whose content reached the prompt through a 2.4-A read, search result, or listing has changed | Recheck. Pin the tree again, carry the candidate forward, and permit a new read round. |
| Only an input artifact is affected, directly or through an input chain. The same rule applies if the chain cannot be fully verified because a receipt is missing or unreadable, the ledger lacks a producing attempt or its start record, the chain cycles, or it exceeds `MAX_WALK`. | **Hold immediately** (`input_changed`). Identify the producing node and ID or explain what could not be verified. Make no model call. |
| A `lead` changes, is withdrawn, or becomes a fact | Record a note only. |
| Nothing changed | Publish as usual. Unchanged inputs always yield `publish`. |

**Recheck.** The candidate is retained (`node.result_retained`) and cannot be published as current. The node resumes in a new generation with the delta and the carried candidate (`node.resumed`, `budget_reset: false`, `knowledge_changed`). Rechecks use the remaining root budget, with a maximum of two per node. At the limit or when the budget is exhausted, the node is held pending a decision (`node.held`, `knowledge_changed`). If a change occurs while the checker is running, keep the check receipt (“changed while the checker ran”), do not record `node.verification`, and recheck the node.

**Hold immediately** (`input_changed`). Rerunning a dependent node on the same inputs cannot resolve a stale input artifact. The check also runs before dispatch, so a node can be held before any model call. Reopen the producing node through its existing owner or engine recovery path. The dependent node can then run on the new artifact.

<a id="4-ai-bị-ảnh-hưởng"></a>

## 4. Which consumers are affected?

`knowledge.affected_consumers(ledger, plan | None, ids)` returns nodes that have not finished verification and whose gate decision names a changed ID. An ID can come from the node’s own delivery or `via` the producer of an artifact it used or will use, even if that producer has already passed verification. The lookup covers open roots and each node’s current attempt. Independent branches are unaffected. The following command is read-only.

```
onecrew wiki consumers --plan P1
```

For each open node the command lists its generation, attempt, package, revision, delivered IDs, status (`none`, `withdrawn`, `changed`, `added_mandatory`, `source_changed`, or `input_changed`), and delta. It grants or denies no actions.

<a id="5-không-tuyên-bố"></a>

## 5. Limits of the evidence

- The delivery record, delta, and ACK establish **what the worker received**. They cannot establish that it understood or correctly used the information. `check_use` checks structure. The node’s checks determine the outcome.
- Model sessions are not persistent. OneCrew cannot erase what a model saw during an earlier call. It ensures that the next attempt does not receive a withdrawn item again and that an old result cannot be published as current.
- Knowledge is evaluated against the snapshot the worker saw. Files read through 2.4-A are compared with the current working tree, including uncommitted changes, because that is what the next pin would capture. The gate runs in the transaction recording publication, so a concurrent ledger withdrawal must wait. Wiki and source-file edits do not share that lock (the window is under one second).
- Known limits from review B-R08: `MAX_RECHECKS` counts every recheck for the node over the root’s lifetime, including those before a revision or owner-authorized continuation. If recording the delivery fails, the attempt stops before execution. Items shown only as titles in `omitted.index` are not recorded, so withdrawing them does not trigger a recheck. Committing a new mandatory `must` wiki item can cause each affected running node to recheck up to twice and then be held, within the wiki committer’s authority. Read-scope patterns containing a literal `[` are still interpreted as globs. `affected_consumers` is available as a library function and inspection command. It does not send notifications.
- Every check in this milestone used a simulated worker. No evidence with a live model was recorded.
