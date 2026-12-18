---
name: soat-khac-hang
description: Final-round review rubric for a patch or contract: grade each finding BLOCKER, SHOULD or NIT and end with VERDICT DAT or KHONG.
---

# Final-round review rubric (replaces the verdict rule of the earlier prompts)

Grade every finding with exactly one severity:
- BLOCKER: a realistic, concrete failure. Either (a) the milestone checker would FAIL a correct implementation, or crash or refuse in the verdict snapshot (no .git, no logged-in Claude CLI, no network); or (b) a plausible lazy or wrong implementation would PASS while the feature the owner asked for does not work; or (c) the contract breaks an owner rule (R1-R7) or the approval step would refuse it. Name the exact input or implementation that triggers it.
- SHOULD: a real gap, but closing it is a hardening measure. A reviewer at merge time, or the plan advisor, can catch it.
- NIT: wording, style, extra probes nice to have.

Verdict:
- `VERDICT: DAT` if there is no BLOCKER (SHOULD and NIT may remain).
- `VERDICT: KHONG` only if at least one BLOCKER exists.

Do not raise as BLOCKER: "the checker could be gamed by a deliberately adversarial implementation" unless the cheat is something a normal lead or implementer would plausibly do; anything already recorded as an owner decision or owner question with a default; anything the notes file lists as a known open point for the owner.
List at most 5 BLOCKERs and 5 SHOULDs, most severe first.
