<a id="mẫu-prompt-có-phiên-bản"></a>

# Versioned prompt templates

OneCrew has eight different prompt patterns: the task assignment pattern (`mau-giao-viec`), the prompt for when the owner types directly (`mau-loi-chu`), and six role-related patterns (`onecrew/templates/role-*.md`) (for coordination, verification, and communication; in Vietnamese and English). The skills that have been approved for this project **do not** appear in this list (see `skills list`).

<a id="dòng-đầu-và-số-phiên-bản"></a>

## The first line and the version number

The first line of each entry, including the name and version number:

- Task assignment templates, template for the statement of work: `# onecrew-mau: ten=mau-giao-viec phien-ban=1`
- sample file vai (markdown): `<!-- onecrew-mau: ten=vai-kiem-vi phien-ban=1 -->`

It’s a simple name, consisting of characters without any punctuation marks. The numbers `-` and `phien-ban` represent integers. The reader of the task template ignores this line, treating it as just an annotation. The first line of the task template is omitted before it’s sent to the session. Therefore, only the first line of the file is considered valid; otherwise, the task is considered empty (the reminder is skipped).

Your files in `<state-root>/plans/` (`mau-giao-viec.md`, `mau-loi-chu.md`) replace the built-in templates. Files without a header line run as before; the current version is `chua-ghi`. OneCrew does not modify your files automatically.

<a id="khi-nào-tăng-số-phiên-bản"></a>

### When should the number of versions be increased?

The person who edits the template increases the number of items whenever the content is changed. This means that the recipient has to make adjustments to the content: adding or removing items, changing the headings, or altering the sections and sentences. It’s not necessary to correct spelling errors that don’t change the meaning of the text. The system doesn’t automatically increase the number of items, nor does it give any warnings when someone forgets to do this. The text is shortened in `onecrew mau list`, but this doesn’t affect the number of items. Therefore, it’s possible to review the text twice.

## onecrew mau list

```
onecrew --project <dự án> mau list
```

Each template consists of one line: the name, `phien-ban=<số hoặc chua-ghi>`, a short summary (12 characters from the beginning of the content, represented by SHA-256), and a path. The template is stored in the recording program using `(có sẵn trong chương trình)` or `(built into the program)` instead of the actual path.

<a id="mẫu-vai-nằm-ở-đâu"></a>

## Where the role templates are stored

The six models that come with the package are actually six files that are located directly within `onecrew/templates/`. Therefore, the machine only has the installation package itself, and it still has enough space to store all eight models.

| Vai | Files within the package | Model Name | The version recorded in the source code |
|---|---|---|---|
| Coordinator | `role-coordinator.vi.md`, `role-coordinator.en.md` | `vai-dieu-phoi-vi`, `vai-dieu-phoi-en` | `docs/vai3/dieu-phoi.*.md` |
| Check | `role-checker.vi.md`, `role-checker.en.md` | `vai-kiem-vi`, `vai-kiem-en` | `docs/vai3/kiem.*.md` |
| Exchange | `role-liaison.vi.md`, `role-liaison.en.md` | `vai-trao-doi-vi`, `vai-trao-doi-en` | `docs/vai3/trao-doi.*.md` |

The command reads the `role-*.md` files of the package, then reads `<dự án>/docs/vai3/*.md` (the project is the directory of `--project`, default is the current directory) and compares according to the template name on the first line:

- The templates for the winning project are included in the same package as the project itself. The names of the files may differ, but the actual templates still come from the same package.
- The project file doesn’t have a valid header line. The file name is based on the file name itself (`kiem.vi.md` becomes `vai-kiem-vi`). Therefore, the file still fails the name validation. `onecrew mau lint` indicates that there is a missing header line.
- The templates that are only available in specific projects are added to the list.
- The column indicating the path of `onecrew mau list` tells us from where each sample is being read.

Only when neither the package nor the project itself has any roles assigned, will the command print a single note.

<a id="tự-sửa-một-mẫu-vai"></a>

### Self-correct a role template

1. Run `onecrew mau list` to get the path of the template within the package.
2. Copy that file to `<dự án>/docs/vai3/` (filename arbitrary, e.g., `kiem.vi.md`).
3. Edit the copy: Keep `ten=` at the beginning of the line, so that it can replace the correct template. Also, increase the value of `phien-ban` by itself.
4. Running `onecrew mau lint` in the project.

Do not modify the file itself during the installation process. Otherwise, the subsequent upgrades will overwrite the original file. On the other hand, the copies created in the project will still be valid after the upgrade, and there will be no warnings regarding version discrepancies. If you want to use the new template of the package, then you need to delete the original copies or update them.

In the code OneCrew, `docs/vai3/` are copies that match each byte of the six files `onecrew/templates/role-*.md` (as shown in the table above). If one of the patterns is changed, both copies will be affected. The test will indicate when there is a discrepancy between the two copies.

## onecrew mau lint

```
onecrew --project <dự án> mau lint
```

Check each sample according to a common standard. Print each error in the format `<tên> <đường dẫn>:<dòng>: <lỗi>`. If there is an error, exit the code with a value of 0.

- Header: yes, syntax correct.
- No overlap: two templates with different names; a task assignment template with no item written twice, two items that do not use the same keyword; a shoulder template with no part written twice.
- No blanks: six sections (Goal, File edited, Done, Not done, How to check, Skill; counted if the same name or a keyword of the item is available), each section has a keyword, no foreign lines; four sections (Role, Not doing, Reports to) and each section has text.

The empty template for the “prompt” means that you have turned off the prompt feature. It only records notes, and no errors are counted. Lint doesn’t assign any quality scores to the text.

Both commands only read the template file. They do not open any files, nor do they write anything.

<a id="phiên-bản-đã-dùng-được-ghi-ở-đâu"></a>

## Where to find the version that was used

- The line `reminded` of the task reminder (and the reminder sent during the session) is marked as `mẫu mau-giao-viec@<số>`. The reminder still isn’t blocked.
- The summary of the task that is being assigned to the Agent, Task, SendMessage, start_session, send_message is represented by `template: mau-giao-viec` and `template_version`. These values are empty when the file has not yet been populated with numbers. This is the template that is used at the time of task assignment.

<a id="để-lát-sau"></a>

## For a while later

So, the result is whether there is any skill involved or not. If there isn’t any skill, then the skill is removed from the list. The version is displayed on the monitoring page. Each iteration of the process is recorded separately. The old version is compared with the new version, so that we can know whether there’s any need for repairs or if the numbers need to be changed.
