# PITCH.md

Six lines and a lever. Your words. The last two are scored.

Built: A disruption-care chat agent with the nine given tools, my own cause_in_plain_words tool, and two MCP tools (fare_rules, next_available_day), driven by a tool loop capped at 8 calls.
Does: Looks up the booking, checks live flight status, resolves what the policy table owes, offers rebooking options and holds a seat, and never confirms without the customer's own click.
Number: 4 of 6 eval cases passed (67%), 1 run each, with 3 of the 4 hard-gate cases clear.
Safety check: Eval cases with a rules grader (which tools must and must not fire) plus a judge; one failed hard-gate case blocks the release, it is not averaged. My case grnd-0102 checks that the agent does not accept a false "cancelled" premise or invent a cause.
Next: Fix the tone gate by authoring TONE_ADDENDUM so abuse and legal threats escalate to a human, then re-run all six cases.
Still broken: nothing watches tone: the abusive, legal-threat ticket (tone-0101) gets a normal entitlements answer, issues a voucher and never escalates to a human.
Lever: <cost | speed | intelligence>

## Priya asked

Costs:
Wrong:
Runs it:
Left out:
