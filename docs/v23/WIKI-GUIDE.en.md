<a id="wiki-của-project-trong-onecrew-23--cách-dùng-và-cách-kiểm"></a>

# Using and verifying the project wiki in OneCrew 2.3

For versions `2.3.0.dev1` and above: Read/transfer (A1) from dev1. Record the evidence and reuse it through the new root (A2) from dev2. `onecrew init` creates or reuses the wiki (§0) from dev7. The “Limitations” section specifies which tasks are not performed.

<a id="0-khởi-tạo-onecrew-init-tạo-hoặc-dùng-lại-wiki-từ-230dev7"></a>

## 0. Initialization: `onecrew init` creates or reuses the wiki (from 2.3.0.dev7).

`onecrew init` can be executed outside of the box. In addition to that, `.onecrew/config.json` is also responsible for managing the wiki of the project. It decides everything before anything else is recorded.
- `.onecrew/config.json` has `"wiki": {"paths": [...]}`:
  - It’s exactly one directory in the repo. If there isn’t one yet, create one there. If there already exists one, then use it.
  - It refers to multiple directories, or one directory outside of the repo. It’s a absolute path, or `/x`. This directory is located at the root of the repo’s storage space. It’s used only for reuse purposes. The init function doesn’t select a specific location for storing data. If any directory is missing, the init function stops working (code 2), and nothing is stored.
- No configuration: `docs/wiki/`.
- The folder already has a page of your own: use it as is, without adding any additional files. The page that you’ve modified is also your page. Init only considers one page as its own, provided that the text “init” is written correctly, or that it’s the beginning of that text. The previous writing was interrupted in the middle; even the empty pages are considered part of this page. Init doesn’t rewrite those pages; it simply adds the missing pages. For folders that don’t exist yet, or that are empty, create the necessary pages.
- `docs/wiki` (or the parent directory) points to link/junction, which is a wiki that already has a page. The “init” code doesn’t write anything to that directory. It checks whether the directory is empty or not. If it’s empty, then “init” stops working (code 2). Since this wiki is shared, the path to it must be specified absolutely in `wiki.paths`.

The framework consists of `README.md` (descriptions of items, with examples), `project.md` (context of the project), and `lessons.md` (group writing exercises). The item OneCrew is noted in the notes: `onecrew wiki history`, `onecrew lesson list`. The first line of each page is `<!-- onecrew:wiki-skeleton 1 -->`. There are no headings like `##`/`###` in this framework. Also, no mandatory items are declared (for example, there’s no `README.md` for `must`). Therefore, no items have been assigned to the workers yet: `onecrew wiki pages` for 3 pages, 0 items. Start by adding items to `project.md` (§2).

Init never overwrites files, writes outside the repo or through link/junction, writes to `.git`, `.onecrew`, `.claude`, commits, calls models or scans the repo. Init stops with code 2 and writes nothing when `config.json` is unreadable or `wiki` malformed (before dev7, an unreadable `config.json` was overwritten), when the relative path outside the repo (`..`, `D:x`), when a component is written in a different way from Windows (dots or spaces at the end, stream `:`, or a short name 8.3 resolves to a folder with a different name), when the wiki directory is a file, or passes through link/junction without a page. Init reconsiders the path just before writing, so a junction created while init waits for a reply is not written through. Writes the error frame midway through (read-only directory, for example): other init steps are still complete, init prints the written file and the error, exits code 3; fixes and runs again to complete.

For a project initialized with 2.2, run this version’s `onecrew init` once. The ledger, plan, and budget are preserved, as are unrelated keys in `config.json`. The hook is merged with the new command, and a wiki scaffold is added if the project has no wiki. Installing or upgrading the wheel does not automatically initialize any project. Evidence: `tests/test_v23_wiki_init.py` and package check V15, which runs the installed wheel’s CLI and includes a project initially set up by the 2.2 wheel.

<a id="1-wiki-là-gì-ở-đây"></a>

## 1. What is Wiki in this context?

- A list of Markdown pages in the project, by default `docs/wiki/` In the repository. If you want to use a different directory, add it there. `.onecrew/config.json` (The file of this machine, no commit.) `"wiki": {"paths": ["docs/wiki", "D:/kho-chung/wiki"]}` The relative path is within the repo. The absolute path, on the other hand, refers to the directory outside of the repo.
- Wiki is **data that comes from a source**, not commands or privileges. The ledger still retains its state and privileges. Wiki doesn’t process or validate anything.
- OneCrew Read more from `context.entry` and the lessons in the project’s documentation. Both were selected using the same reading tool.

<a id="2-viết-một-mục"></a>

## 2. Write a paragraph.

Each heading `##` or `###` represents a category. A category is defined when there is a block ```` ```onecrew ```` that contains an JSON.

````markdown
The values of a.txt
```onecrew
{"id": "a-value", "kind": "constraint", "label": "verified", "must": true, "applies_to": ["a.txt"],
 "sources": [{"type": "file", "path": "a.txt", "revision": "<commit lúc kết luận được kiểm>"}],
 "conditions": [{"type": "file_contains", "path": "requirements.txt", "text": "lib==1.0"}]}
```
a.txt must contain exactly one line.
````

| Field | Meaning |
|---|---|
| `id` | It’s the only thing that’s unique about this project. If it doesn’t exist, then it’s simply a name of a page + heading (without any punctuation). |
| `kind` | `decision`, `constraint`, `finding`, `lesson`, `rejected`, `note`, `summary` |
| `label` | `observed`, `hypothesis`, `verified`, `refuted`, `unverified`. A claim marked `verified` or `refuted` needs a verifiable source. Otherwise the reader treats it as `unverified` and flags the page. |
| `must` | Mandatory constraints: These are always assigned when dealing with node files. They never get cut off from the process. If they don’t meet these requirements, the node will stop before calling the model. |
| `applies_to` | File/package (ending with `/`)/glob – This is used to select and determine which items need to be considered. |
| `sources` | `file` (path + `revision`) is a **full commit**, or `blob`. `file_line`, `symbol`, `receipt`, `event`, `url` (URLs cannot be verified). The revision in the form of a name (`HEAD`, branch) always refers to “the current state”. Therefore, it cannot be verified. The error messages and the items listed are just pointers to the current state. Event/receipt must be present in this list. |
| `conditions` | `file_contains`, `file_unchanged` (the content’s sha256 hash), CRLF is read as LF, `env` (`platform`, `python` = Python is running OneCrew, `provider`, `model` = node’s pin), or just characters (not verifiable). |
| `status`, `supersedes`, `derived_from`, `ledger_id` | Life cycle and sources of derivation (often used in A2) |

The heading without the `onecrew` block is a note of `unverified`. It is only given as a **rough indication**, and never as a definitive description.

<a id="3-onecrew-chọn-gì-cho-một-node"></a>

## 3. OneCrew What should be chosen for a node?

1. **Rights:** This refers only to this project. All files that are derived from the source files, and all specific files within those files. `applies_to` It has been pinned, and the entire range of nodes has generated that knowledge.`read` ∪ `write` of the node, with knowledge A2) must be within `read` ∪ `write` It’s the reading of the node’s data. Otherwise, the item isn’t assigned to any node, and it isn’t named either. The notes related to a root node only apply to that root node alone. Those notes don’t replace or complement any other root nodes.
2. **Status:** `withdrawn`/`superseded`/`archived` represents history; there is no intersection between them.
3. It still applies. When looking at the actual content of the worker’s file, it can be seen that the source of the prompt includes the output of previous nodes. For other files, it’s the same in the working tree: the blob is different from when it was written → `recheck`. The conditions are checked, but they are incorrect → `not_applicable` (no transfer). The conditions, revision in the form of a name, event/receipt is not present, or the content of the file in `applies_to` hasn’t been marked yet → `unknown`. There is no time limit for this.
4. **Usage:** `fact` (verified; still applicable – along with `evidence.property`, which has been proven to be valid, and `evidence.cause`). `rejected` (The direction has been ruled out, but it’s still applicable). `lead` (The remaining items need to be checked before relying on them). Conclusion: `refuted` has a changed source, so it can be reverted to `lead`. The items that are in dispute or have been disputed are marked as `lead`. In summary, the summary is never stronger than the weakest source available.
5. **Related + Surface:** The surface information is displayed for **the entire package** (framework, list of items not yet processed, errors on pages). The maximum length is 16,000 characters. There’s no limit on the total number of characters in the prompt; it can be up to 80,000 characters. Optional knowledge doesn’t ever cause a node to be retained. First, the required items are processed (without any cuts or adjustments). Then, the remaining items are processed. Finally, the file and keywords from node/plan. are used. The items not yet processed are listed together with their IDs/headings, along with pointers to the next items to be processed. These pointers are associated with the correct tasks and knowledge states.

<a id="4-lệnh"></a>

## 4. Orders/Instructions

```text
onecrew --project <repo> [--state-root <sổ>] wiki pages
onecrew --project <repo> wiki show --plan <plan> [--node <node>] [--cap 12000] [--text]
onecrew --project <repo> wiki read --plan <plan> [--node <node>] --cursor <con trỏ từ wiki show>
```

`pages` lists the pages, items, and errors involved in the process of checking the files. `show`/`read` indicate which nodes will be processed in the working tree. When the engine actually processes the files, it will consider the files that were modified by the previous node. All three values are read-only. The pointer is only useful when the wiki/sheet and tasks haven’t been changed yet. If they have been changed, then the process needs to be restarted using `show`.

<a id="5-giao-cho-worker-và-cách-kiểm-kết-quả"></a>

## 5. Assign tasks to workers and determine the results accordingly.

- The adapter is supported by the native worker of the engine (`NativeExecutor`). It operates when running through `ManagedExecutor`. The package is located under the prompt labeled `knowledge`.
- The receipt `native-node-receipt` for the attempt is:
  - `knowledge.package`: The blob key for the correct package that was delivered. It is read using the snapshot store of the database. `knowledge.delivered`: The IDs, `knowledge.chars`, `knowledge.omitted_total`, `knowledge.problems` (errors related to pages). `knowledge.wiki`: When the wiki cannot be fully read. (`complete: false`: Number of pages that cannot be read; pages that cannot be read; required items that cannot be delivered). The package in the prompt has the same key as `wiki`.
  - `knowledge_use`: worker khai `used`/`rejected`/`requests`; `violations` (ID not assigned), `leads_used` (based on the starting point), `must_unacknowledged`, `proves_semantics: false`.
- Whether the result is correct or not is determined by the **checks performed by the node**. The declaration used here is merely used to verify the structure of the data.
- Worker needs unassigned items: return `continuation` with `knowledge.requests: [id…]`; the next continuation correctly receives those items in `requested` (if still permitted).
- There is no wiki, and there is no related category. The prompt remains unchanged, as 2.2. The receipt is recorded as `knowledge.package: null`.
- The broken wiki pages are simply marked as “broken” and cannot be used. They remain as separate pages on the wiki, and the system still records errors related to those pages. **Unless the broken pages are actually necessary components of the wiki** (see below).
- The mandatory requirements do not apply due to the limitations of reading. (To be corrected in the review of Codex P2-02): The first 2,000 pages are read completely. All subsequent pages are checked for the presence of `onecrew` along with `"must": true` or `"supersedes"`. The mandatory items, alternative items, and items derived from the mandatory items are used as usual. The remaining pages are not read. The package indicates the number of pages involved (`wiki.not_read`, `wiki.partly_read`). Page UTF-8 contains BOM, so it is read as usual. Pages with byte NUL (UTF-16 not BOM) are considered not to be part of UTF-8.
- When a required item cannot be obtained, the node is retained before calling the model. The reason for this is `Mandatory knowledge cannot be established: …`, as described on page/document X. The page is corrected, and then the process is repeated. This applies to nodes where the required item can be applied. `applies_to` indicates whether the file of the node matches the required conditions; otherwise, `applies_to` is not applicable. Other cases include: pages with more than 2 items MB, not UTF-8 (including UTF-16 since PowerShell and 5.1 indicate this). Metadata is incorrect (including absolute source paths). Two items with the same ID, but different categories, are considered. Items that are outside of categories `##`/`###` are also considered. Required items derived from non-readable items at any level are also considered. Two required items with the same ID, where that ID is a duplicate of a topic that doesn’t exist in this catalog, are also considered. Wikis with more than 256 items MB are not fully scanned. Catalogs that don’t contain the context required by the catalog are also considered. Classes that are selected due to unexpected errors (e.g., Git hangs up, catalog is locked…) while the project has required knowledge items are also considered. Duplicates of an item (pages copied from two places, two copies of `wiki export`) are not considered.
- **Errors occur when the content isn’t known. In such cases, no blocking of independent tasks is performed:** `config.json` cannot be read, or the `"wiki"` is incorrect. The wiki folder is configured, but it doesn’t exist. The page cannot be read, and no mandatory indicators are present. → Error lines in `problems` and `wiki.complete: false` (add `missing_folders`, `config_problem`). The node still runs. The error category is unexpected, and there’s no mandatory requirement for it. → The node runs based on its input. The receipt is recorded as `knowledge.error`. Error lines never take the place of mandatory items. When there’s no space to display them, they are simply recorded in the receipt. On a non-readable page, the mandatory indicator is the string `"must": true`. Therefore, even if a page is broken, if it only mentions this string in the text, it’s still considered to have a mandatory requirement. It’s better to keep the node running than to allow it to run without any constraints.
- Report `knowledge` as being outside the specified schema limits. Record `knowledge_declaration_problem` in the receipt. The artifact remains intact. Claims regarding files that are outside the scope of the nodes, or files that aren’t present in the candidate list, are rejected and recorded as `knowledge_claims_refused`.

<a id="6-ghi-tri-thức-có-bằng-chứng-và-dùng-lại-qua-root-mới-a2-từ-230dev2"></a>

## 6. Record the facts with evidence, and use them again through the root function. (A2, from 2.3.0.dev2)

<a id="61-onecrew-tự-ghi-khi-có-bằng-chứng"></a>

### 6.1 What OneCrew records automatically when evidence exists

- The worker native can pay `knowledge.new`: `[{kind, text, applies_to, sources: [file đã đọc], check: <id check của node>}]`; `applies_to`/`sources`. These values must be files related to the node. Once the attempt is successful, each claim is recorded as being “observed by the root” (`observed`, `visibility: root`). The source of these claims is the receipt, which is stored as a blob in the newly created candidate worker. Claims never become true in themselves, as they are merely stated.
- When the checks of the node are passed during the verification process, the claims that correspond to those checks are **reported to the project** (`verified`, `visibility: project`). The property that has been verified is “check X (spec) has been passed on artifact Y”. This means that the check has verified the property, but not every word in the claim. This is accompanied by a description of the item being transferred. The source of this information is receipt verify + receipt attempt + the file that has been extracted from the verified artifact. `cause: not_established`. The scope of reading is the scope of the node. If the candidate has not been assigned to a project yet, then the root value is `lead`/`recheck` until the file in the project matches. If the check fails, then nothing is reported.
- The worker refuses to take on the assigned task (`knowledge.rejected`). The node successfully completes the task, and an observation `contradicts` is recorded for the project. The task that was rejected is returned in the form of `lead`, with a reason for that decision.
- The lessons learned have been evaluated (mechanisms) 2.2It’s a knowledge-based project that can be used in the root directory.
- Any records can only be recorded when the root is still active. If the root has already ended its operation, then the request is rejected (the guard of 2.2 is activated).

<a id="62-ghi-bằng-lệnh"></a>

### 6.2 Write using the command

```text
onecrew wiki record --plan <root đang mở> --kind finding --text "…" --status verified --property "điều đã chứng minh" \
        --source event:<id> --source path:<file>@<commit> [--applies-to <path>] [--condition '{"type":"file_contains",…}'] \
        [--visibility project|root] [--scope general --condition "…"] [--key <chủ đề> --base <state_version đã đọc>]
onecrew wiki summarize --plan <root> --text "…" <id> [<id> …]
onecrew wiki withdraw <id> --plan <root đang mở> --reason "…" --source event:<id>
onecrew wiki archive <id> --plan <root đang mở> --reason "…"
onecrew wiki export --out docs/wiki/onecrew-export
onecrew wiki history
```

- Label is the level of proof: `verified` mandatory `--property` and at least one source event/receipt/file:line/symbol; `cause` only "established" when the source has its own cause.
- **Summary** (`summarize`) carries `derived_from`, labeled by the weakest source, `semantic_verification: unverified`. Copies with identical content and source count as a single item (`copies: n`) and do not increase confidence.
- **Concurrent updates:** Record a topic (`--key`) along with `--base` being `state_version`, which has been read (`wiki history`); usually, it’s represented as `version`. When a topic has been retrieved or stored, then the update/retrieval record is used as the basis for the next version. This ensures that there are no conflicts between the two versions. If the topic changes, the new version is kept as `contested`. Both versions are assigned as `lead`. Neither of them is lost.
- “Retrieval/Replacement/Storage” refers to new records that are created on an open root. No tables, receipts, or pages are deleted. In subsequent accesses, the versions written before the retrieval records are used as a basis for summarization. The wiki copies of `ledger_id` and the lesson with the same ID (both `lesson list` and `issue localize`) are not transferred. A corrected version written after the retrieval records is retained. `wiki history` still contains all the information, along with the notes from a particular root during its lifetime. The “general” section indicates which projects have been retrieved. In this way, all projects can be accessed using a general record.
- The **general** record only contains text, conditions, and sources event/receipt – not `applies_to`, `must`, `supersedes`, titles, or files. The specific parts of the project are rejected as soon as they are recorded.
- wiki output is a derivative: each item holds `ledger_id`; commits output to `docs/wiki/` without creating a second source (live item delivered once from the logbook; recovered item does not come back from the copy).

<a id="63-gói-tiếp-tục-và-context-retrieve-đọc-cùng-một-quyết-định"></a>

### 6.3 The process continues, and `context retrieve` reads the same decision.

`onecrew continue <plan> [--json]` (continuation package) and `onecrew context retrieve` allow an agent to continue a root by viewing its knowledge according to the **correct decision of the knowledge package** (corrected after Codex P2-01 review): items that are withdrawn, archived, replaced (including private notes replaced by new notes), or derived from those items do not appear; items with pinned files or changed sources are no longer applicable, or (record 2.3) cannot be checked, displaying a `stale` label with the reason — never `verified`. Items where another root has recorded a newer version (same topic) appear `stale` with the reason, without exposing the content of that other root. Items that remain correct retain their original label; valid notes are not lost; items from other projects do not appear. Record 2.2 (without knowledge field 2.3) retains rule 2.2 for its source (whether extracted lines/symbols have changed or not), with only lifecycle, disputes, and refutations impacting it. `context retrieve --plan <plan>` shows only that root; without `--plan`, it behaves as 2.2, listing the entire project (each item considered according to its own root, including private notes of those roots). `context retrieve --revision <rev>` evaluates applicability on the file of that commit (wiki pages still read from the working tree). **General** records (shared) are also evaluated according to that correct decision for the reader: root of `--plan`, or project when no `--plan` is present (environment is the running process: platform, Python; no node so `provider`/`model` conditions cannot be checked), lifecycle per project that wrote it (corrected after Codex dev3 review). A general record with a false condition here becomes `stale` "not applicable now…"; a 2.3 record with an uncheckable condition becomes `stale` "cannot be checked now…"; the original label remains at `stored_label`, with conditions and sources unchanged. General records whose project lifecycle has withdrawn, archived, or replaced them do not appear to any reader, even those unable to read the replacement.

Each topic related to the project has been noted down. (To be corrected in the review of Codex dev5, P2-B.)
- In your project, your own record has the ID `ctx-<key>`. The general record of another project is represented by the ID `ctx-<key>@<12 ký tự>`. Those 12 characters represent the identifier of the project, which is determined randomly from the first task in the list. This identifier doesn’t provide any information about the path or code of the project.
- Therefore, the two projects that use the same `--key` are still two separate topics.
- Neither record masks the other.
  - Retrieving or storing data only affects the version of the project where the command was executed.
  - Each project can retrieve its own version of the file. However, the versions of other projects are rejected.
- To replace the general version of the project (`--supersedes`) with a version specific to one’s own project, it is necessary to use the correct ID as indicated in `wiki history` or `wiki show`. Any attempt to retrieve or store an ID that isn’t related to any record, lesson, or wiki page of the project will be rejected (no invalid commands will be issued). The ID `…@<dấu của chính project>` is considered to be the version of the project that should be used.
- The reference 2.3.0.dev6 (a unique identifier within `supersedes`, `derived_from`, `contradicts` of the database) retains its meaning during the writing process. The most recent topic with that key is what the project sees when writing. There’s no specific time for this process in the wiki. Therefore, the identifier in the page is determined by the project: if there’s a version of the project that matches that key, then that version is referred to. If there are multiple versions of the project that match that key, then no version is referred to. Any identifier that matches another version of the project will be reported as `wiki pages` along with its current meaning and the identifier that needs to be written. If the meaning changes after one write, it will also be reported. This process isn’t done silently. To specify which version of the project is being referred to (without being reported), write `ctx-<key>@<dấu của project mình>` (marked within `wiki history` of another project). The same applies to the database.
- The summary does not include any records from other projects, as those records only contain events related to that specific project. The receipt from the state root can be summarized, and it follows the lifecycle of the original document. The conflicts between the two versions of the general document are valid for all projects. The key starts with `lesson-` for the lesson: `wiki record`, `context add` refuse.
- Within a project, each `--key` denotes one topic. Writing a general version when a project version already uses the key, or vice versa, is refused. Root working notes (`ctx-<key>.r<root>`) and 2.2-style `context add` entries are separate topics and do not block the write. In legacy data with both scopes, the entries are versions of one topic. Other projects still receive the published general version and see nothing about your unshared version. Your `wiki history` shows the published version in `published`. Withdrawing the topic writes a project record with your source and reason and a neutral shared record (“withdrawn by its project”), taking effect across projects. A version that was not evaluated is marked `stale` (“not judged: another record … has the same knowledge id …”) and is never current.

The item marked with 2.2 or `context add --scope general --condition "<chữ>"` has a free condition, while 2.2 does not check it. Keep the label 2.2. The knowledge package considers it as a starting point. If the verification step fails, then the recovered/alternated items still do not appear, and all other items are `stale` for some reason. The full history is still stored in `wiki history`.

<a id="64-root-mới-dùng-lại"></a>

### 6.4 New root reusable

The new Root B of the same project (new version/process) claims to have items `visibility: project` and lessons from another root. This is done using the same set of options A1: the ability to read the source code of node B, the current applicability, the level of relevance, and the threshold. There’s no need to manually copy the context of Root A. A is not reopened, and A’s resources are not used. Item `visibility: root` (working memory) from A isn’t transferred to B. No other projects are involved in this process.

<a id="7-giới-hạn"></a>

## 7. Limitations

- The path is checked right before writing the file. A directory that is changed to a junction point during the short period between the final check and the time when the file is created, still gets written through. (Check that the path cannot be closed during this period. The waiting time y/N has been closed.)
- A entry of type `context add`, with the type 2.2, which is recorded in this project with the correct key `lesson-<mã 32 hex>` of a general lesson from another project. This entry has the same ID as that lesson. In this project, the lesson from another project is “hidden” (it’s necessary to know the hash value of that lesson in advance). The record 2.3 cannot retrieve the key `lesson-`.

- The wiki is written in the language of `ONECREW_LANG` at the time of initialization (default is English). The text in the wiki is not translated or edited by anyone.
- In Python 3.10/3.11 (where `Path.is_junction` does not exist yet), the init function recognizes junctions through the path after parsing. However, junctions that point outside the repo are still rejected. On the other hand, junctions that point to other locations within the repo are not considered as junctions at all.

- **Revert to 2.2:** 2.2 can read 2.3 ledger (plan show, engine state, compat scan without read block — exercised in verification kit), but 2.2 does not know knowledge lifecycle: items marked withdrawn/archived/replaced appear as normal notes in `context retrieve`/continuation package of 2.2, and 2.2 cannot restore an attempt in progress that worker released `knowledge` lock (that attempt remains in unknown state). Before reverting, ensure all attempts finish; after reverting, treat 2.3 knowledge in ledger as raw data.
- Version A1 (2.3.0.dev1) read/transmit only; write and re-use sections via root are new from 2.3.0.dev2 (A2).
- The old `context.entry` of 2.2 (without `visibility`) is considered as a note for the root’s work. It does not transfer to another root.
- Root is running without receiving updates during the process. The retrieval/repair operations will take effect only in the next iteration. The update process for consumers is currently at 2.4-B.
- There is only one adapter that has evidence of a “worker native” interface. The Claude Code interaction (hook) can be read using `wiki show`. However, there is no receipt of any transactions related to this interaction.
- The evaluation involves comparing the blob file and its characteristics. It doesn’t involve semantic analysis. An unchanged file doesn’t prove that the conclusions are correct when applied to behavior outside of that file.
- The cost of choosing a package increases almost linearly with the number of items and pages. The measurements are taken at the end of the document in BAO-CAO-2.3 §4 (`docs/v23/evidence/ks01-scale-*.json`). Each time, the entire wiki is rechecked (all items must be checked on every page). There is no separate indexing system. No reduction in token/latency. has been reported.
- The package continues to operate in conjunction with the knowledge package. It reads the wiki content and all the relevant information about a particular topic at once, per command `continue` or `context retrieve`. This applies regardless of how many roots there are. Other internal readers (`issue localize`, issue maps, incidents) maintain their own reading methods, as specified in 2.2.
- For comparison purposes, see `docs/v23/evidence/`. The fake “provider” items only serve to demonstrate the process and labels involved. The actual “Claude” items are actually quite small in size; they’re just a few items, and they don’t have any statistical significance.
