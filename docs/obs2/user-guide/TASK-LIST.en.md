<a id="danh-sách-và-lịch-sử-công-việc-bản-thử-250dev28-obs-2c"></a>

# Task list and history (OneCrew 2.5.0.dev28 trial, OBS-2C)

The hour tracking page shows **all** project tasks, including completed ones, one page at a time. The page is read-only: no approve, no edit, no split or merge tasks.

<a id="đọc-danh-sách"></a>

## Read the list

- Each page load fetches 50 tasks, new tasks appear at the top. The last line of the list records: how many tasks fetched, total tasks in the ledger, and how many remain unfetched.
- Click on See More to load the next 50 jobs. As you read, the new jobs appear at the top; the loaded lines are not lost, not repeated.
- If, in addition to the parts that have already been downloaded, there are also tasks that are still waiting for processing (waiting for loading, unanswered questions, etc.), then the last line will specify the names of those tasks.

<a id="tìm-và-lọc"></a>

## Find and filter

- Find box finds all work in the workbook, not just the loaded work (job name, objective, assignment).
- **Filter**:
  - *Status: As before, add End(takeover or close). Quick "Ended" button next to the search cell.
  - *Source: **Deliverer**, **AI delivered**, **Unknown source**, or **A job AI arises** (a correction or child job).
  - *Time*: according to the creation date, last update date or end date, from date... to date...
- The number on a quick button like "Edit (3, loaded section)" counts only the loaded section; select that button to search the whole window.

<a id="nguồn-của-việc-lấy-từ-sổ-không-đoán"></a>

## How the task list is derived from the ledger

- The principal: the contract that specifies your offer, or you as the person who wrote the contract.
- AI assignment: the contract states the assignor is a AI or a coordinator, not you.
- It’s not clear from the source: The contract doesn’t specify who will carry out the task. Whether AI has written down the contract or not doesn’t mean that you have actually assigned the task to them.
- If the session is not declared as belonging to any person, write "unspecified session", never write session AI.

<a id="mở-một-việc-phần-nguồn-và-quan-hệ"></a>

## Open one: the "Sources and Relationships" section.

On the **Overview** tab of the task:
- The work delivery, initial request (your word if the contract is stated), approval, and termination.
- **Work item**: each line specifies the type (**Work item** or **Sub-task**), the name from the ledger (or "no name in ledger" if absent), status, and the corresponding detail card button. The technical code is small text at the end of the line. Work items include the reason, the failed inspection that generated it, and the affected part; sub-tasks include the task, generation, and run count. The "Link to original work" line indicates which work item it belongs to. A work item mentioned by multiple events is still counted only once.
- The contracts: writer, reason for correction, impact.
- Separate, combine, or rename the tasks or actions you request in the chat: The records are not yet recorded, and the pages where these records are stored are **not yet being monitored**.

<a id="những-điều-trang-không-suy-ra"></a>

## Things Page Doesn't Deduce

- "Closed" means stopping, not successful; only "Tested" means you have received.
- A check that receipt is no longer in stock does not count as checked: the mark "Rechecked" is shown.
- - The inspection has not yet been tested and accepted; the delivery has not yet been carried out.
