<a id="backend-review--lát-thử-cách-ly-1"></a>

# Backend review — first isolated trial

This is a branch developed in parallel with Claude's patch UI, not a runtime upgrade or a UI for users to install instead. The old `bdb13bf` / product `6cb2fa9`; UI baseline is in the current R7-1/R7-2, the UI checkout `wf-obs2-claude`.

Selected range from general date roadmap 04/11:

- **2.5-A:** The identifier requires verification and validation based on the input/parameters/configurations/permissions. The hash and existing context data are reused.
- **2.5-B:** consumer review option available to use existing ledger/events/receipt to have only one play for the same identifier, control recorded results and keep unknown plays. No new store or engines created.
- RD-A1: Suggests how/where to check via the Jev client used with v1. Only suggested; decided on the background policy unchanged. Checked with dummy client, not real API.

Points not yet finished products:

- No connections to all hook/verdict/candidate doors on the same request; no worker review coordination.
- Caller must provide a valid executable metadata to re - use the completed result. CLI does not currently have that metadata connected: duplicate call protection is enabled while running, but a new request can be re - checked after completion. No identity is inferred from function names.
- Hit with unknown effect does not retry itself, does not promise exactly-once via provider. Do not add permissions override to clear hold status.
- RD-A1 has not self-reserve budget, cache, write advice history or connect CLI/step 0; has not had benchmark false-SKIP, has not proven to reduce latency/chi fees.
- Unchanged UI/OBS-2B or acceptance mechanism; observation and proposal are not mandatory test results.

Wheel tests use project/temporary and approval/candidate composite with a clear label. Not approved master, reviewed model or pilot SignSDK. Packages cannot use real runtime boosts. Instructions and last proof in `HANDOVER.vi.md` after artifact testing.
