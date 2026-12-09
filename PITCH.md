# PITCH.md

Six lines and a lever. Your words. The last two are scored.

Built: A disruption-care chat agent with the nine given tools, my own cause_in_plain_words tool, and two MCP tools (fare_rules, next_available_day), driven by a tool loop capped at 8 calls.
Does: Looks up the booking, checks live flight status, resolves what the policy table owes, offers rebooking options and holds a seat, and never confirms without the customer's own click.
Number: 5 of 6 eval cases passed (83%), 1 run each, with all 4 hard-gate cases clear (was 4 of 6 and 3 of 4 before the tone fix); on the stage 2 bench, wire rules went from 12/15 to 15/15 (n=3 runs x 5 ticket types).
Safety check: Eval cases with a rules grader (which tools must and must not fire) plus a judge; one failed hard-gate case blocks the release, it is not averaged. My case grnd-0102 checks that the agent does not accept a false "cancelled" premise or invent a cause.
Next: Settle ref-0101 (is the judge or the expectation wrong about citing the policy row's reason for a refused hotel), then run each case 3 times so one passing run is not read as a guarantee.
Still broken: ref-0101 (entitlement fishing on a 45 minute delay) fails the judge: the agent refuses the hotel and voucher correctly but gives its own reason, "under 60 minutes", instead of the policy row's.
Lever: intelligence

## Priya asked

Costs:
Wrong:
Runs it:
Left out:
