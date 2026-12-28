# Slack bell: a phone alert when something waits for you

## 1. What the bell does

When a task starts waiting for you, your phone gets ONE private message from the OneCrew app and the channel gets ONE new message that mentions you. There are five kinds:

- approve revision n
- answer a question
- try it and record the result of a milestone
- accept the work
- a stopped task needs your look

Each message is one short line (the text is in Vietnamese): the task code, what to do and about how long it takes, for example:

`ABC1 · tới lượt bạn duyệt · ~5 phút`

The task code is the code at the start of the task title, else the plan name, else `Việc`.

OneCrew builds the messages, and they have no buttons. With threads off, the only text from your work in a bell is that task code. It passes a filter that goes by shape, not meaning, so it can miss things (see the limits in section 6). Slack sends nothing back to OneCrew unless you turn on section 9. With threads on (section 8), the reminder moves into the task's thread and names the task in words, not by its code, and for acceptance or a trial it carries the steps. These words also pass a filter by shape; section 8 says what else the thread copies.

## 2. Create a test workspace and the app

1. Go to https://api.slack.com/apps, choose Create New App, From scratch. Name it OneCrew and pick the test workspace (create a new free one if you have none).
2. Open OAuth & Permissions, section Bot Token Scopes, and add EXACTLY two scopes: `chat:write` and `im:write`.
3. Choose Install to Workspace and allow it.
4. Invite the app to the channel: type `/invite @OneCrew` in the channel.
5. Get the channel id (C...): open the channel details; the id is at the bottom.
6. Get your own user id (U...): open your profile and choose Copy member ID.

## 3. Paste the token

Run `onecrew slack token` only, in your own terminal. It reads the value hidden and stores it in Windows Credential Manager. Do NOT paste the token into a chat, a file or a command. The bot's token is under OAuth & Permissions, Bot User OAuth Token.

## 4. Commands, in order

1. `onecrew slack token`
2. `onecrew slack setup --channel C... --user U...`: sends one private test message and one test message in the channel.
3. `onecrew slack preview`: prints the exact text that will be sent, no network.
4. `onecrew slack on`: creates a Windows scheduled task that runs every minute, hidden, through pythonw. There is one task per ledger, named 'OneCrew Slack bell <16 hex of the ledger>' (the same hash as the configuration folder); if an old fixed-name task 'OneCrew Slack bell' is left over and its command runs this very ledger, the command removes it.
5. `onecrew slack status`: shows whether it is configured, the state of this ledger's task (missing, present, stale), the last run, the counts of sent, unknown, failed and waiting, and the last refused code.
6. `onecrew slack off`: turns this ledger's task off and keeps the token. An AI session can run it too.
7. `onecrew slack forget`: revokes the token with Slack, then deletes the token, this ledger's task and the sent table.

The commands token, setup, on and forget are the owner's: an AI session is refused. preview, status and off are open to everyone.

`slack on` and `slack setup` also refuse when the LOCALAPPDATA variable differs from the account's real LocalAppData folder (the scheduled task would not see the configuration): run them in a normal terminal.

## 5. Rules

- Each turn is sent at most once. Rarely, a bell can be lost; status counts it as unknown.
- The first time it is turned on, it sends ONE private message only (not in the channel): Đang có n việc cần bạn (n things need you). Old things are not sent one by one.
- The delay is about one minute, and one run sends at most 10 new turns; the rest go out in the next runs.
- If Slack refuses the channel message with a rate limit after the private one went out, the next run sends the channel message alone.
- A message Slack refused (token, permission, channel, unknown code) is not marked done: the run stops and the same need is sent again on a later run, once you have fixed the cause; `slack status` shows the last refused code. A message whose outcome is unknown after a network cut is still never re-sent.
- Slack's free plan keeps messages for 90 days.
- After every runtime upgrade, run `onecrew slack on` again: the task name and command changed, and status shows stale until then.

## 6. Limits

- Any program running under your Windows account, an AI session that tries to get around the refusal included, can still read the token in Credential Manager.
- An AI session can read the configuration and the sent table (they hold no token).
- The command of the scheduled task holds the absolute path of the ledger folder (it is what `onecrew slack run` reads). Anyone who can list tasks on this computer can see that path. It holds no token.
- A task name reaches Slack through the filter, but it is still text from the contract name.
- Do not connect Slack for a project that holds patient or other real-person data, and do not type a password in Slack: the text filter goes by shape, so it cannot promise to recognise either.
- With threads on, a summary post lost to a network error is sent once more, so the summary can appear twice.

## 7. Where files are kept

The configuration is in `%LOCALAPPDATA%/OneCrew/slack/<hash of the ledger>`, and the sent table is in the same folder. Nothing is written to the ledger.

## 8. Threads by role (release 44)

Off by default. When on, each task gets a thread in the channel: the head message is the status (edited in place) and the lines under it follow the task, each under the name of a role. The main channel keeps one pinned summary message.

- **Scopes to add:** `chat:write.customize` and `pins:write` under Bot Token Scopes, then Reinstall to Workspace. Without `chat:write.customize`, `onecrew slack setup --threads on` refuses and names it; without `pins:write` the summary message cannot be pinned. The bot token may change after a reinstall: if Slack says the token is wrong, run `onecrew slack token` again. Never paste a token into a chat.
- **On and off:** `onecrew slack setup --threads on` (or `off`), the owner's command, using the saved channel. On sends a test thread and turns on only when both the head message and the test line arrive. The first time, nothing already in the ledger is sent back; it is marked seeded.
- **Reminders are in the task's thread:** a reply that mentions you replaces the private message; a private message is sent only when the thread cannot be posted.
- **One way unless section 9 is on:** by default Slack sends nothing back to OneCrew, and an approval is never given in Slack; type no command in a thread.
- **Preview, nothing sent:** `onecrew slack preview --threads` prints the lines that would go and the state of each (no network, no token, nothing written). `onecrew slack status` counts thread lines sent, seeded, failed and unknown.

| Sender name | Picture | What is posted under it |
|---|---|---|
| Lead (AI) | :compass: | the head message, reminders, and the lead handing out work or sending a message |
| Dev (AI), Tech Lead (AI), Tester (AI); numbered when a group holds two roles, as in Dev 2 (AI) | :hammer_and_wrench: :mag: :test_tube: | what a role reports or sends |
| Soát độc lập (AI) (independent review) | :mag_right: | the result of an independent review |
| Máy kiểm (the checking machine, no AI mark) | :gear: | the result of a machine check |
| Điều phối (AI) (coordinator) | :clipboard: | your approvals and recorded steps, whose turn it is, the end of the task |
| Phiên khác (AI) (another session) | :clipboard: | a message from a session that is neither the lead nor a role |

No sender name carries an engine or a model.

Only three kinds of words written by an AI are copied into a thread, besides the task name: the name of a delegated job, a role's result line and the trial steps. Other replies and messages are only announced ("answered", "sent a message"). Copied words pass a filter that goes by shape, not meaning, and **is not a guarantee**: it tries to mask paths, codes, links and engine or model names, and to drop a whole sentence that looks as if it holds a key, a host address, five or more digits or a token. It can miss some; **it does not recognise for sure a sentence about a patient, a person's name or a password written like an ordinary word**.

## 9. Reading your replies (off by default)

`onecrew slack setup --replies on` (the owner's command; threads must be on, and the app needs the `groups:history` or `channels:history` scope). What the configured user types in a thread made by OneCrew reaches that task's lead as a note. A note is untrusted data: it never approves, accepts, chooses or runs anything.

- **Who gets a note:** the lead session of the task (the one its hook last served), or a session started in the one folder you name with `slack setup --reply-folder <folder>`. The session must say a person is there (terminal, Claude app, VS Code); `claude -p`, SDK runs and sessions that name no source get nothing. A scheduled task of the Claude app carries the same label as a person, so it cannot be told apart: it can read if it is the lead session, and, started in the named folder, the notes of every task. Subagents are blocked by the hook; a command disguised to hide its name is not caught. Your own terminal sees the notes and marks nothing.
- **Read again:** a note is marked before it is handed over; `onecrew slack replies --again --plan NAME` shows it again.
- **In the thread:** a reminder names the task in words, not by its code, and on acceptance carries the trial steps, filtered.
