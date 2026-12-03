# Current architecture

[Documentation home](../README.md)

**Release baseline:** 2.5.0.dev37, published 1 December 2026. The installed `onecrew` command enters the v2 router. The repository also contains an older router with `job`, `work`, `delivery` and `eval` workflows. Use the getting-started guide for commands available in the installed beta. [Package entry point](../../pyproject.toml) · [Console](../../onecrew/console.py) · [Installed command groups](../../onecrew/v2/cli.py) · [Checkout router](../../onecrew/cli.py)

| When you give OneCrew a task | Where responsibility sits |
|---|---|
| Define the work | The owner sets scope and acceptance criteria. An assistant prepares the plan. The ledger records the revision and approval. [First task](../GETTING-STARTED.en.md) |
| Carry it out | The assistant or configured worker performs authorized work. In connected Claude Code sessions, hooks inspect supported actions. Engine nodes run within the plan’s grant. [Engine](../../onecrew/v2/engine.py) · [Hook coverage and limits](../../README.md#current-limitations) |
| Verify and accept | Verifiers record results for the artifact checked. The owner can inspect the evidence and accept the result. The dashboard displays recorded work, including worker and reviewer activity. [Verification and acceptance walkthrough](../GETTING-STARTED.en.md#5-see-progress-and-accept-the-result) |
| Reuse knowledge | The project wiki supplies sourced context. Incidents and lessons can inform later work. A recorded lesson alone grants no authority to change a plan or policy. [Working context](../v24/CONTEXT-GUIDE.en.md) · [Lesson implementation](../../onecrew/v2/lessons.py) |

## V2 architecture and implementation history

- [Request sources, decisions and advice in v2 (job 9)](../v2-advisor.en.md)
- [The v2 core and installation package (OneCrew 2.2, step G1)](../v2-core.en.md)
- [v2 L2 enforcement hooks for Claude Code](../v2-l2-hooks.en.md)
- [Recording findings outside the v2 L1 scope for later action](../v2-parking-lot.en.md)
- [One-page reports from the ledger in v2 task 4 (`plan report`, `plan digest`)](../v2-report.en.md)
- [Reviewer-verified milestones in v2 (the `reviewer` verifier)](../v2-reviewer.en.md)
- [Step 0 of the v2 contract (L3)](../v2-step0.en.md)
- [Reducing verification cost while preserving six invariants in v2 (2.2.0.dev3)](../v2-verify-cost.en.md)
- [What changed between OneCrew v1 and v2](../v2-vs-v1.en.md)
