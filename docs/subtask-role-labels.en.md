<a id="nhãn-vai-cho-việc-con-của-plan-nội-bộ"></a>

# Role label for subtasks of an internal plan

Each task in the internal plan can be assigned a short **role label**, such as `backend`, `frontend`, or `lead`. The progress bar shows this label under the task name, along with a status indicator in the right corner. This label is used to indicate whether the task is being executed, monitored, or otherwise handled. It doesn’t change how the task is carried out.

It’s also possible for a child to have a **short name** for that person (e.g., `"title"`). The Task List section also has a **summary line** at the beginning. See the items below for more details.

<a id="khai-nhãn-vai-cho-một-việc-con"></a>

## Assign a role label to a child task

Add the field `"role"` to the children in the internal plan file.

```json
{"id": "BE1", "goal": "BE viết hợp đồng API", "role": "backend", "...": "các trường khác giữ như cũ"}
```

- `"role"` is not required. If the child doesn’t report it, then the page will remain as it was before: without any @vai lines.
- Valid forms: letters from a to z, digits 0-9, and symbols `-`. The length must be between 1 and 24 characters. It cannot start with `-`.
  - Correct examples: `backend`, `frontend`, `lead`, `qa-2`.
  - Incorrect examples: `Backend`, `back end`, `bé`, `a_b`, `-x`. If the labels are incorrect, then the plan is rejected, and it’s clearly stated which label is incorrect.
- A child task’s `"role"` is separate from `executor.role`. The only accepted value for `executor.role` remains `worker`.
- Changing, adding, or removing labels between two plan versions does not count as a child task change. Generation remains unchanged, verified results remain unchanged, child task not rerun.
  - Changing the target, the file scope, or dependencies still counts as a change, just like before.

<a id="tên-ngắn-cho-người-trường-title"></a>

## A short name for people: the “title” field.

`"goal"` represents the task assigned to AI. It usually consists of several hundred characters. The tracking page requires a name that can be easily read. Therefore, it’s possible to add `"title"` as well: a short name for the person who’s assigned the task.

```json
{"id": "K02", "goal": "Cụm 2 review vn-sign-sdk @bef6476 (node độc lập): đọc các tệp ...", "title": "Rà soát Signature.Domain (26 tệp)", "role": "review", "...": "các trường khác"}
```

- `"title"` is not required. It’s a string of characters, with a length of 1 to 80 characters. There are no spaces or spaces between the characters.
- If the length exceeds 80 characters, or if it’s left empty, then the plan will be rejected. The error message is `title`.
- Like the role label, `"title"` is used only for display:
  - It doesn’t change the way it communicates, runs, or manages its tasks.
  - `"goal"` still assigns the task to AI.
  - Changing, adding, or removing `"title"` between two plan versions does not count as a child task change: generation remains unchanged, verified results remain unchanged, child task not rerun.
- The old plan doesn’t have `"title"` at all. It still works just the same as before.

<a id="tên-ngắn-khi-không-có-title-việc-cũ"></a>

### Short names when there’s no “title” (old practice)

Old ledger entries lacking a `"title"` field are assigned short names in the following order:

1. The beginning of the task description: The task description ends with either `": "` or `". "`. A `:` or `.` is not followed by any separator, such as “3.5:1”. This part serves as a name when all of the following conditions are met.
   - It’s short.
   - It’s not a machine-readable character.
   - It also has one extra character at the end of the verb. “Compiling reports” It’s usable. But “Integration” or “Review” alone isn’t sufficient.
2. The name is taken from the “action” part. It starts with a verb. The “machine” part is the beginning of the name; it’s simply a verb. The “machine” part is the beginning of the name.
   - It has a commit message (7 to 40 hexadecimal characters long), with at least one digit.
   - contains the `@` symbol, or
   - It’s more than 40 characters long.

   The name is in the format **`<động từ> <thư mục> (<N> tệp) → viết|sửa <tệp ghi> (+K)`**.
   - **Verb**: The first character in the first 120 characters of the sentence that contains the task description. If there isn’t any such character, then the file is considered to be incomplete.
     - If the child writes a file that can also be read, then it’s called “Fixed”.
     - Writing to a different file is labeled "Write";
     - If it’s just for reading purposes, then it’s simply “Reading”.
   - **Private files**: These are files that are read by only a portion of the children involved in the plan. Files that are read by multiple children (such as shared documents) are not counted.
   - **Catalogue**: This is the most detailed catalogue. It contains at least half of the individual files. The names of these files are written in two names, for example, “Signature.Domain/RestfulFactory”. If no catalogue can contain half of the files, then it’s referred to as “base repo”. If the name exceeds 70 characters, then only the last name is recorded in the catalogue.
   - **N**: number of unique files.
   - **Write or edit (first file written).** The label is “edit” when the subtask also reads that file and “write” otherwise. (+K) indicates K additional files written.
   - Child task does not read any specific file but waits for output from two or more child tasks: **`<động từ> kết quả <M> việc con → viết <tệp ghi>`**.
   - There isn’t any separate file, and no events are waiting to be processed. However, there’s a value recorded: **`<động từ> <tệp ghi>`**.

   | The characters in the sentence that describe the assignment | Verbs in names |
   |---|---|
   | Review, check, inspect | Review |
   | Fix, repair | Edit |
   | Write, write. | Write |
   | Additionally, add. | Add it to the list. |
   | Create, make something happen. | Create |
   | Check, verify, test. | Check |
   | Integration/Combine | Integration |
   | Compilation | Compilation |
   | Read, read. | Reading |

   The characters are considered as a whole, without distinction between uppercase and lowercase letters. For example, “tests” or “test_a.py” is not considered to be “test”.
3. If nothing can be obtained from the task itself (no verb is used, or it isn’t read separately, no waiting is done, and nothing is recorded), then the page should reuse the beginning of the task description.

All names that are longer than 70 characters are cut off, and “`…`” is added at the end.

For example, on the plan above, there are 35 tasks to be checked.

- K04 has a task description that says “Cluster 4 reviews vn-sign-sdk @bef6476 (independent node): …”. The first part contains `@`, which is likely to be a letter or character. This process involves reading 33 separate files, most of which are located in `…/Signature.Domain/RestfulFactory/`. The results are recorded as `reviews/K04.md`. The short name for this task is “Review Signature.Domain/RestfulFactory (33 files) → Write K04.md”.
- KZ has a task description like “Integration: …”. The first part of the description is just a verb. This part doesn’t read as a separate file. Wait for task 34, and record it as `INDEX.md`. The short name for this task is “Integration of task 34 → writing INDEX.md”.

The name is taken from the part that describes what kind of work is being done and to what extent. It doesn’t describe the content of the work itself. Therefore, it’s better to still fill in `"title"`.

<a id="đặt-tên-bắt-đầu-bằng-động-từ-nói-nội-dung"></a>

### Start names with a verb that describes the action

It’s necessary to instruct people and AI to create a plan. For each task, `"title"` should write something down for the reader to read.

- It starts with a verb that describes what one does.
- It’s about the content itself, not just the order or code numbers.
- The sentences that describe the tasks assigned are not copied.

Example:

- "Fix login error in login.py"
- "Check Signature.Domain (26 files)"
- 34 items combined → List of report contents
- Write the contract API for the backend part.
- “Testing integration, recording decisions”

Avoid:

- The names only have numerical or code-based identifiers. For example, “K02”, “Section 2/34”, or “Group 2 @bef6476”.
- The name doesn’t contain any verbs. For example, “Signature.Domain”.
- The sentence is longer than one line.

<a id="bảng-vai-và-vùng-tệp-tùy-chọn"></a>

## Roles and file scopes (optional)

The internal plan can be represented as a table of roles. Each role corresponds to a certain file region. This table is a list of paths, arranged according to the rules of the hook notation: it indicates whether the path refers to a specific file, a parent directory, or a glob, without any distinction between uppercase and lowercase letters.

```json
{"backend": ["api/"], "frontend": ["ui/**"], "lead": ["docs/integration.md"]}
```

The table is just for reporting purposes; it doesn’t actually block anything. The plan still gets recorded and runs just like when there’s no table at all. There are two cases where notifications are sent.

- **write outside scope**: a child task has `write` outside the scope of my role.
- **It doesn’t appear in the table**: The child has declared a label that doesn’t exist in the table at all.

If I don’t declare it, then it won’t be counted against the total.

The newspaper is available in three places, with the same content (`role_area_report`):

1. **At the time of planning**: The result of the internal planning process (commands `engine revise` or `internal_plan.revise`) is `role_area_report`.
2. **In `engine state`**: the `role_area_report` field at the plan level.
3. On the monitoring page: The red text below the item indicates the status of that item. For example, it might say “Out of range of @frontend: api/server.py”.

Each report item has the form: `{"node": "FE", "role": "frontend", "kind": "outside_area", "paths": ["api/server.py"]}`. The `kind` field is `outside_area` or `role_not_in_table`.

There are two ways to present the table:

- By command: add the key `"roles"` to the file of `onecrew engine revise <plan> --file <tệp>`. Along the sides `nodes`, `reason`, `evidence`:

  ```json
  {"nodes": [...], "reason": "...", "evidence": ["..."], "roles": {"backend": ["api/"], "frontend": ["ui/**"]}}
  ```

- With API Python: parameter `roles` of `internal_plan.revise(..., roles={...})`.

Rules for keeping or removing the board:

- There is no `roles`: the plan remains the same as the previous version. Therefore, any automatic updates to the plan (to fix errors or restore the original state) only update the list of tasks, without causing any loss of data in the table.
- `"roles": {}`: Remove the table.

<a id="chữ-trạng-thái-trên-trang-theo-dõi"></a>

## Status of the page in the monitoring dashboard

The **Task List** is located in the details section. It’s in the “Agents and Tasks” section, right above the Task Table. This table remains unchanged.

The beginning of the block is a **summary line**. This line contains information that is taken from the data in the database. It wasn’t written by AI. Therefore, it can’t be considered as part of the database itself. It consists of the following elements, in order:

1. A short name for the thing in question.
2. The number of tasks that I have completed is already above the total number of tasks that need to be completed. For example:2/4 Part completed. The gate is now functional.
3. The number of things I’m currently doing…
4. The number of things that I’ve been held responsible for…
5. The number of tasks assigned to each role. The role with the most tasks is indicated by “34 @review, 1 @lead”. This section does not contain any information about tasks that have not been assigned to any role.

Example: “**Review vn-sign-sdk code** · 12/35 parts complete, gate passed · 3 in progress · 0 held · 34 @review, 1 @lead”.

In the summary, each task is listed on a separate line, in the order in which they were planned to be carried out.

- On the left side: the serial number and the short name of the item. The text is bolded. Below that is `@vai`, which represents a single character.
  - Short name is `"title"` if present; otherwise derived from the task intake (see section above).
  - Click on the line, and the entire task description will be displayed (`"goal"`). Click again, and it will be closed back up. The page remains updated, with the currently displayed line still visible.
- Top-right corner: status text, sourced directly from the ledger:

| Characters/Characters | Color | When |
|---|---|---|
| Complete · gate passed | Green | The child task has passed verification or has been accepted. |
| In progress | cam | What I’m running for… |
| Wait for tasks 2 and 3. | Gray | It seems that the child hasn’t started running yet. He’s still waiting for the tasks numbered 2 and 3 to be completed. According to `depends`, these tasks haven’t been completed yet. They should be completed in the correct order. |
| not started yet | Gray | It seems that the child hasn’t been running anymore, and he no longer waits for anyone. |
| Waiting to check the gate. | Gray | It seems that the child has already achieved some results, but it’s not yet possible to verify this. |
| Not yet achieved | Red | The most recent inspection did not meet the requirements. |
| Being held in captivity | Red | The engine is still keeping the position it’s in. |

It waits for the “task” to be completed at the level required by `depends`. For example, when task 4 is completed, it is considered that task 2 has been completed (`"requires": "accepted"`). When task 2 is successfully completed, it shows “task completed · gate achieved”. However, task 4 still shows “waiting for task 2”.

The corresponding data is: `engine state`. Additionally, details of each task are provided, including information about each sub-task.

- `role`: Label, or null.
- `waits_for`: These are the codes for the tasks that still need to be completed. They should be carried out in the correct order.

Details of the monitoring page include `role_area`: either the file region information for that child, or null.

Details of the matter also exist at the level of the tasks involved.

- `node_titles`: The short name of each sub-task: `"title"`. Or, the name of the page assigned to each sub-task, according to the rules mentioned above. The table “Sub-Tasks” also refers to these sub-tasks using these names.
  - The name is written down in a long manner, without overflowing the page.
  - By clicking on the name in the table, or by dragging the mouse over the name, you can see the entire task description, along with the corresponding task code.
  - In other places where it’s necessary to mention the details of the process, such as in the description of the sequence of events, this short name is also used, along with a code.
- `node_goals`: The entire description of each task involved in the assignment.

<a id="ví-dụ-bốn-việc-con-như-ảnh-của-chủ-2511"></a>

## For example: four things that are like the owner’s image (25/11).

```json
[
  {"id": "BE1", "goal": "BE viết hợp đồng API", "role": "backend", "write": ["api/contract.md"], "depends": []},
  {"id": "BE2", "goal": "BE làm API", "role": "backend", "write": ["api/server.py"],
   "depends": [{"node": "BE1", "requires": "verified"}]},
  {"id": "FE", "goal": "FE làm giao diện", "role": "frontend", "write": ["ui/app.js"],
   "depends": [{"node": "BE1", "requires": "verified"}]},
  {"id": "LEAD", "goal": "Lead kiểm tích hợp, ghi quyết định", "role": "lead", "write": ["docs/integration.md"], "integration": true,
   "depends": [{"node": "BE1", "requires": "verified"}, {"node": "BE2", "requires": "accepted"}, {"node": "FE", "requires": "verified"}]}
]
```

For example, only the relevant fields are listed. A proper plan should include all the necessary fields: input, output, acceptance, read, resources, estimate_seconds, execution_cap_seconds, budget_calls, checks, integration.

Suppose that BE1 and BE2 have been checked and passed. FE is currently running, while LEAD is not yet running. Current page:

```
DANH BOOKS TASK
NHANVAI In progress. 2/4 Completed. Gate reached. 1 is being processed. 0 is held. 2 @backend, 1 @frontend, 1 @lead.
1. BE write contract API finished · port reached
   @backend
2. BE has completed API. The gateway is now operational.
   @backend
3. FE is serving as an interface. It’s currently in use.
   @frontend
4. Lead to integration, record decisions that are pending for tasks 2 and 3.
   @lead
```

LEAD is waiting for Task 2, because it requires that BE2 has completed the verification process. It’s also waiting for Task 3, since FE hasn’t yet completed the verification process.

The prototype script created by the owner, `scripts/owner/thu-nhanvai.ps1`, correctly generates this test report. It also opens the corresponding page for tracking purposes.

<a id="giới-hạn"></a>

## Limitations

- It’s just a label. The role doesn’t change, nor does the model or the way in which tasks are assigned and managed. What tasks are assigned to a child are still determined by its `write` field. `executor.role` remains just `worker`.
- It’s a chart with no boundaries. Even if a person writes outside of the designated area for their own role, it still gets recorded in the plan, and it continues to be processed. The reader must either look at the report `role_area_report` or the text in red on the page.
- It’s not necessary for me to label everything that I do. There’s no need to label every single action I take.
- **File region comparison by path name**, following the same rules as the write hook: correct file, parent directory, or glob, case-insensitive. It does not follow symlinks or short disk names.
- The list of tasks that are part of a specific task is not displayed on the main screen. It’s only displayed when the page has fully processed all the details of the task. This list is only visible when the page has completed processing all the details of the task.
- The plan digest and the Claude page do not have any labels or short names for the roles or titles. Only the engine state and the tracking page have labels. The short names are only present on the tracking page.
- The name of the page itself merely serves as the beginning of the task description. It’s essentially a verb that describes the action involved in the task. It doesn’t actually describe the content of the task. The verb can be misinterpreted when the words used in the task description are interpreted differently from their intended meaning.
  - A plan already in the ledger must not have `"title"` added. To name the content, declare `"title"` in the next plan modification.
- It’s a summary that counts only the number of items. It doesn’t mention whether any of the items are slow or why. Please check each line and the items listed in the page’s description.
- “Waiting for tasks” is only counted according to `depends` in the plan. The fact that a child is waiting for someone or for shared resources doesn’t apply here. Those aspects are covered under the “Waiting” and “Resources” sections of the page.
- The status information is taken from the log page during the reading process. It’s not a prediction. “In progress” means that the log page has been updated, but there is still no output yet.
