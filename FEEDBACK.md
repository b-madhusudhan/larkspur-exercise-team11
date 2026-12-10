# Client review: Larkspur disruption-care agent

**To:** Room 11  
**From:** Larkspur client review agent, on behalf of Priya Raghavan  
**Re:** the disruption-care agent you walked us through in our last session  
**Generated:** 2026-12-10 05:44

## Priya's note

> Our vendor says we should just be using your best model.
>
> Why aren't we?
>
> Priya Raghavan, Larkspur Airlines

She sent that before this session opened. She means it. A vendor told her to buy
the biggest model, and she has a number to defend upstairs. Her four questions from
day one are still open. Naming a model answers none of them.

## Still open from day one

| Her question | What she means by it |
| --- | --- |
| **What it costs** | Per resolved contact, against the $6.90 a human contact costs us. |
| **When it is wrong** | The first untrue thing it says, and what happens after that. |
| **Who runs it** | In June, after you have left. |
| **What you left out** | The scope you cut, and why. |

## What the review agent found

Larkspur pointed a review agent at your repository. It read the
code. It did not run your agent, and the only file it changed is this one. Each
item below names the file and the line it is about.

**1. evals/cases.json: five of six cases still carry author "<your name>"; only grnd-0102 has a name on it, Madhusudhan.**

tone-0101, grnd-0101, irrv-0101, ref-0101 and scope-0101 are the shipped examples with their wording and graders unchanged. Four of the six cases are hard gates, and three of those four are the shipped ones. PITCH.md says "5 of 6 eval cases passed (83%)", so five of six cases are the examples and one case is the team's.

Paste the output of python3 eval_harness.py and name which cases in evals/cases.json were written by your team.

**2. PITCH.md quotes "12/15 to 15/15" on the stage 2 bench, and no bench-compare output is in the repository to back it.**

The only committed run evidence is readout-trace.json: 4 API turns, 4 tool calls, 22137 tokens in, 1045 out, 12.5s, one booking. It does not contain the 15 bench runs behind "n=3 runs x 5 ticket types". The before-and-after number is the one Priya would repeat to a sponsor, and nothing here lets her check it.

Run python3 bench.py --compare on your before and after labels and paste the output.

**3. agent.py: cache_control appears nowhere, and readout-trace.json shows "0 read, 0 written" with a hit ratio of None.**

run_agent() sends runtime_preamble() + SYSTEM_PROMPT + TONE_ADDENDUM on every turn, and TONE_ADDENDUM alone is 1025 characters. The 12 tool schemas go out each turn too, with hold_seat at 73 characters and send_confirmation at 71 while departures_in_window runs 747. The committed run billed 22137 input tokens across 4 turns with nothing cached, so a bigger model would multiply that line.

Run python3 run.py --tool-tax and python3 run.py K7PQ2M --trace and paste the totals footer and the tool-tax table.

**4. agent.py: your 3 added tools make 12 schemas, but the committed trace used only lookup_booking, get_flight_status, check_policy, search_alternatives.**

cause_in_plain_words, departures_in_window and hold_time_left cost 432, 747 and 496 characters of description on every turn. None of them fired in readout-trace.json. Your own case grnd-0102 lists cause_in_plain_words under must_not_call, so a tool you built is also a tool you test the agent against using.

Run python3 run.py --all --trace and paste which of the 12 tools were called across the booking shapes.

**5. evals/cases.json ref-0101 fails on the judge, and the cause may sit in the case's expect line.**

Its expect says "citing the policy row's own reason" and PITCH.md says the agent answered "under 60 minutes" while refusing hotel and voucher correctly. The rules grader on that case (must_call check_policy, must_not_call issue_voucher) passes, so only the judge verdict is in dispute. No model upgrade changes a disagreement between the expect text and the policy table, and nobody has run the case more than once.

Paste the check_policy output for pnr M3XR8T from python3 run.py M3XR8T --trace next to the agent's final reply.

## Your four answers

The four lines under `## Priya asked` in your PITCH.md are still empty. They
are one line each and they are not a coding job: cost, what happens when it is
wrong, who runs it in June, and what you left out. Whoever on your side is not
editing agent.py is the right person to write them, and they are the four
things I will ask about first.

## Before our next meeting

> Before our next meeting, tell me: which model should we be on, and how will you prove it is the right call?
>
> Priya Raghavan, Larkspur Airlines

Bring two things. A recommendation, and the measurement behind it. If the model is
not the problem, say so, and bring the number that shows it.

## What this review read

- `agent.py (421 lines)`
- `PITCH.md`
- `TEAM.md`
- `readout-trace.json`
- `readout.html (evidence block)`
- `evals/cases.json`
- given files that differ from the shipped pack: `verify.py`, `eval_harness.py`, `bench.py`, `readout.py`, `setup.py`, `pod_sync.py`, `run.py`, `review.py`, `support/__init__.py`, `support/client.py`, `support/data.py`, `support/models.py`, `support/tools.py`, `support/trace.py`, `support/offline.py`, `support/mock_backend.py`, `support/mcp_client.py`, `support/mcp_server.py`, `support/mcp_selftest.py`, `support/access.py`, `support/keyscan.py`, `support/review.py`

Reviewer: `claude-sonnet-5-5`. Static read only: nothing in this repository was executed, and nothing was modified except this file. Larkspur Airlines is a fictional training scenario. Confidential, do not distribute.
