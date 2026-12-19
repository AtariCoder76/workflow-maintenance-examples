# Three approval gaps found by the HAP v2 vectors: expected results first

Writing AMEP's readings of SangHyun Hwang's human-approval vectors for CoSAI WS4 (`interop/cosai-hap-v2`, commit f9204e6, cosai-oasis/ws4-secure-design-agentic-systems#410) turned up three things AMEP couldn't say. This folder fixes the expected results for each one before any spec text, packet or verifier change. The cases are in `expected.json`, and each one gives today's result beside the expected one.

## A. An approval conditioned on the running total (HAP-005)

**The gap.** A HAP approval says "this payment, and only while the total under this delegation stays at or under 370000". An AMEP approval can bind one effect exactly, or up to a maximum for that one effect (`max_value`). And under Section 7.6, any approval that passes I8 takes its effect over a grant's limit. So five approved transfers of 200000 each come out `preserved` at a total of 1000000, against a cap of 370000.

**Proposed: `max_total` on an approval.** It takes `{ amount, unit, period, of? }`:
- `of` is the id of a node on the call's chain, and defaults to the root mandate.
- The approval covers its effect only while that node's period total, for its `per_period` limit in `unit` and `period`, stays at or under `amount`, this effect included. Otherwise the result is `violated` (I8), blamed on the agent.
- The total is the one Section 7.6 already keeps: verifier state, the counting observer's own figure, and the canonical order of Section 10.2.1. There's no new counter. Where the total can't be established, the result is `unresolved` (I7), need `period_total`.
- Holds count against the approval's own ceiling (a05), unlike against a grant's limit. The approver set the ceiling, and a held call may already have spent it.
- If no limit of that node counts the named total, the result is `unresolved` (I7), need `approval_total` (a06).
- If the node is not on the chain, or the member doesn't have this shape, the approval is malformed: `unresolved` (I7) (a07).
- If `unit` isn't the debit's unit, the result is `violated` (I8), because amounts are never converted (a08).
- It is opt-in. An approval without `max_total` behaves as today (a03).

**Open question (a10, a11): sign what the approver was shown.** The approver's yes rests on the total they saw. With `shown_total` (and `issued_at`) in the approval, a verifier could check that picture against the record. Suppose more had already been spent before `issued_at` than `shown_total` says. Then the approval rested on an understated total, and the host that showed it is blamed, not the agent. This puts into the approval itself the UC-10 point that an approval is only as good as what the approver was shown. The open part is how to count "spent before `issued_at`" on two clocks. The proposal is: only effects that Section 10.2.1 orders before the approval, so anything unordered stays out of the comparison.

## B. An approval's window on two clocks (HAP-009)

**The gap.** Section 5.12.3 widens chain nodes' and the intent's validity windows by the clocks' bound, and Section 5.10 does the same for an approval's `issued_at`. But an approval's `nbf` and `expiry` are still compared as given. So three seconds past an approval's expiry, on two operators' clocks that state no agreement, is `violated`, and three seconds before it is `preserved`.

**Proposed.** Apply Section 5.12.3 to an approval's `nbf` and `expiry`. The pair of keys is the approval's key against the invocation's key (for the call time) and against each effect's observer (for the effect time). Clearly outside the window is `violated` (I8). Too close to call is `unresolved` (I8), gap `ordering`, with the members of Section 5.12.2. Where the bound is the default, the order is decided only beyond the reach (v0.3.20). One clock is unchanged (b07).

## C. Withdrawals carried across packets (HAP-007 step 1)

**The gap.** Verifier state (Section 10.7) carries which single-use approvals were used, but not which were withdrawn. A later packet that leaves out a withdrawal the verifier has already verified looks clean. And within one packet, an unverifiable withdrawal returns `unresolved` (I7) even when a verified withdrawal is already in force.

**Proposed.**
- A new state member, `approvals_withdrawn: { "<approval id>": { "t", "kid", "ref" } }`, records each verified withdrawal with standing, with its time and its signer's key. A carried withdrawal is then ordered on the two clocks like one in the packet (c04, c07).
- Carried state only grows: a successor that drops an entry is a rollback, `violated` (I7), as for `approvals_used` (c06).
- A withdrawal can only take an approval away, so a verified withdrawal in force decides before an unverifiable one (c02, c03). This is the same reasoning as Section 5.12 rule 3 (v0.3.9).
- A withdrawal without standing isn't carried (c05).

## Related

- **HAP-001** (a high-impact call with no approval) maps to a risk budget of 0 today. stafordtituss/amep#222 proposes `approval.required` on a grant, which says it directly.
- **HAP-006** (an unsigned revocation view) isn't a gap. AMEP asks for the signed record by design.
