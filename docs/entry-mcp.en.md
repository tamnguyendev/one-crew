# Entry MCP local — revision 5

**Deployment updates 09/10/2026:** CLI/MCP conversation, solution gates, consultation runner and notification are available. Read [Instructions for Revision 9](revision9-implementation.en.md) and [Current coverage](proposal-coverage.en.md) before the design/baseline tables below. Two CLI Claude/Codex are already real durable ACK; Desktop callback and Kiro MCP live are not yet confirmed. JEV remain shadow.

Current architecture, revision 9, includes additional improvements. [conversation chung](shared-conversation.en.md)The server description below only mentions tasks. status/outputs/inbox And the controls that have been listed… There isn’t any conversation yet. create/attach/read/append Or MCP Entry note. The host must actually make the call. tool/hook And receive durable items. ACK It’s been reported that it’s already synced. MCP The server doesn’t collect all of the messages from the chat interface. Conversations… APIs/adapter It’s still pending. [Consultation routing DR01–DR06](discussion-routing.en.md) It hasn’t been exposed yet either. MCPIt does not consider the existing “submit job tool” as a command for reviewing solutions through the provider.

Revision 6: `submit` It can be omitted. provider/model To use the preferences of… OneCrew trong state-root chung. Explicit provider/model It still gives priority to the original choice. Replay retains the original selection. Skill approval is handled by the operator. CLIIt does not grant any privileges to the worker. MCP. Xem [contract skill/routing](skills-routing.en.md).

OneCrew has a standard input/output interface, while MCP is independent of the worker. It runs from the directory OneCrew.

```text
.venv/Scripts/python.exe -X utf8 -m onecrew.mcp_entry --project <absolute-repo> --state-root <shared-state-root>
```

Defaults include only `status`, `outputs`, `inbox`. Trusted operator entries can add `--allow-control --source <entry-name>` to use `submit`, `reply`, `resume`, `cancel`. Do not open HTTP port; project/state-root is fixed at start and tool calls cannot change the root. Submit returns Task ID and bounded runner state without waiting for results. All assigned tasks are `job`; outputs for legacy `work` still use the corresponding CLI.

The template configuration for the host supports MCP stdio. Replace project/state-root with the actual location where the task will be performed.

```json
{
  "mcpServers": {
    "onecrew-entry": {
      "command": "D:/TamNT/Workspace/9.VMAgent/onecrew/.venv/Scripts/python.exe",
      "args": ["-X", "utf8", "-m", "onecrew.mcp_entry", "--project", "D:/your/project", "--state-root", "C:/your/OneCrewState", "--allow-control", "--source", "operator-chat"],
      "env": {"PYTHONPATH": "D:/TamNT/Workspace/9.VMAgent/onecrew"}
    }
  }
}
```

The template has not been installed on Codex/Claude/Kiro.. Each host has its own configuration. The stdio smoke test did not verify that all three applications were connected. This server operator is not provided to the worker. `source` is a local attribution, not a valid user signature. same-OS-user/full-shell is not a security boundary. `--allow-control` ensures that the host’s intentions and local permissions are respected. Multi-tenant authentication is not supported.

`reply` requires request ID, revision, option and reference to the actual answer; does not resume or renew itself. Live runner receives the answer via ledger, no recreating task required. Stop runner needs explicit resume in existing permissions/deadline. Silence/dismiss does not create reply tool. Switch chat keeps same repo/state-root/Task ID; hosts use this same CLI/API.

Baseline protocol: [MCP 2024-11-05 stdio](https://modelcontextprotocol.io/specification/2024-11-05/basic/transports) newline JSON-RPC, initialize/tools/list/tools/call. The stdout only contains the protocol information. EOF indicates that the server has ended its operations; the launched workers do not stop their tasks. All status/outputs/inbox do not call the model. Direct pushing to the chat does not belong to this server; local feeds use notifications for notifications purposes. CLI

Verification: `tests/test_mcp_entry.py` It involves passing the handshake through a subprocess. There are no worker calls involved in the query. The controls are read-only. Validations and reply revisions are carried out through different entries. CAO/tmux It doesn’t exist on the native host yet. WSL I only see “docker-desktop”. There isn’t yet a complete environment available. CAO CLI Have logged in to prove it. launch/cancel/reconcile. Keep the native adapters; don’t install any additional components. WSL It’s either a distribution or it involves migrating jobs in an encrypted manner.
