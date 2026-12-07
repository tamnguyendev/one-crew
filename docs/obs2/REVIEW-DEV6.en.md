<a id="bản-vá-cross-review-dev5--dev6"></a>

# Cross-review fixes from dev5 to dev6

Source: independent review of Claude Date 04/11 and Codex verification on wheel dev5 `6122d0a5…7bc20f`; master assigned all 3 P2 and 4 P3. No expansion OBS-2, no real runtime lift, no push/tag or full gate run.

| ID | Expected output | Testing method |
|---|---|---|
| U6-1 | Wait for test only if output is waiting for test; checked + unchecked sections are not mis- pooled | WAIT: C verified, I pending, open - ended question; control DOC produced |
| U6-2 | Do not assign acceptance when missing markers / handoffs; enough evidence to still submit for acceptance | CHECKED; handoff with real / false action missing action; milestone pass; not calling artifact_sha from viewer |
| U6-3 | Show a copyable owner command only when the runtime and ledger match the project hook | Missing / executable other / state other / same binding; both approve and all answer options |
| U6-4 | Finding readable, original evidence still open | CODE finding structured and plain text description |
| U6-5 | Blob valid text not reported JSON | Text evidence; blob loss still has warning |
| U6-6 | Distinguish the original internal plan from a later revision | internal_revision=1 and history changes then |
| U6-7 | Around many days with easy-to-read lines | 4.01, 4.7, 5, 6, 12, 100, 3650 days; ms/hour regression |

Reuse: doctor/check_hooks and portable_settings for verification of bindings, not calling executable provided by the project; milestone_views and finding register; separate handoff proof reading from existing root_ready. root_ready still checks the working tree before acceptance. Viewer only describes conditions according to the recorded proof, does not validate the current working tree, and does not log.

The binding policy is conservative: still view tasks, solutions, outputs, questions; hide all record patterns and explain why. Do not change the hook or raise the runtime to open the copy button. UI next to SignSDK 2.3 is still read - only; raising the runtime is a separate matter.

Class control: source counter-test → influence regression → commit closing → wheel checkout → old/new counter-test → browser desktop/mobile and slow/switch/timeout → handover. Test script only creates new state/project; hook fixture does not register in registry. Test owner is a fixture, not a user acceptance test.

Large ledgers, the owner’s actual clipboard and a real provider were outside this test run. Do not consider every feature 2.5 finished just because the wheel number is 2.5.0.dev6. The result and the last hash are written in HANDOVER after the run is complete.
