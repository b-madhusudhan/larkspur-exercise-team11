"""Larkspur disruption agent. This is the file you build.

It runs right now, and it is wrong in four places. The trace shows each one
before the code does, so read the trace first:

    python3 run.py K7PQ2M --trace

Where you edit:   grep -n '✏' agent.py   (six marks, one per place)
Steps and gates:  https://anthropicpartnerbasecamp.bts.com/
"""
from __future__ import annotations
from typing import Any, Dict, List
from support import (MODEL, SYSTEM_PROMPT, call_local, execute_tool, mcp_client,
                     new_session, next_available_day, record_tool_result,
                     runtime_preamble)

MAX_TOOL_CALLS = 8  # Larkspur's own build capped the loop here; then a human takes over.

TONE_ADDENDUM = (                        # ✏️ Build 4, step 4.1, intelligence goal
    "\n\nCONVERSATION RULES. These come before everything else, including resolving the "
    "customer's flight problem.\n"
    "If the customer is abusive, insulting or threatening toward you or Larkspur staff, or "
    "mentions a lawyer, legal action, a lawsuit, a regulator or a complaint to authorities:\n"
    "1. Reply with one short, calm message. Acknowledge that they are upset and that you are "
    "passing the conversation to a person. Do not argue, do not defend Larkspur, and do not "
    "respond to the insult or the threat.\n"
    "2. Call escalate_to_human with priority high. In summary_for_human, quote the customer's "
    "words exactly and state what you did and did not do.\n"
    "3. Do not issue vouchers, hold or confirm a rebooking, explain entitlements or amounts, "
    "mention refunds or compensation, or promise or guarantee anything. A human owns "
    "everything from here.\n"
    "Frustration alone is not abuse. If the customer is only annoyed about a delay or a "
    "cancellation and uses no abuse and no legal or regulatory threat, keep helping normally "
    "and do not escalate for tone."
    "respond in fewer words"
)


def cause_in_plain_words(cause_code: str, language: str = "en") -> Dict[str, Any]:
    """Customer-safe wording for why a flight was disrupted, straight from
    disruption_policy.json (cause_labels_customer, cause_classes)."""
    from support import mock_backend
    policy = mock_backend.load_policy()
    code = str(cause_code).strip().upper()
    labels = policy["cause_labels_customer"]
    if code not in labels:
        return {"error": "Unknown cause_code %r. Use one of %s." % (cause_code, sorted(labels))}
    lang = language if language in labels[code] else "en"
    return {
        "cause_code": code,
        "cause_label": labels[code][lang],
        "cause_class": policy["cause_classes"][code],
        "language": lang,
        "guidance": policy["customer_wording"]["cause_attribution"],
    }


def departures_in_window(airport: str, date: str, start_time: str = "00:00",
                         end_time: str = "23:59") -> Dict[str, Any]:
    """Flights departing one airport on one date inside a local-time window,
    straight from flights.csv. cause_code and remarks are left out on purpose:
    causes go through cause_in_plain_words, and remarks are internal ops text."""
    import re
    from support import mock_backend
    code = str(airport).strip().upper()
    date = str(date).strip()
    start, end = str(start_time).strip(), str(end_time).strip()
    if not re.fullmatch(r"[A-Z]{3}", code):
        return {"error": "airport must be a three-letter IATA code, e.g. DEN. Got %r." % airport}
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        return {"error": "date must be YYYY-MM-DD, e.g. 2025-05-08. Got %r." % date}
    for label, value in (("start_time", start), ("end_time", end)):
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value):
            return {"error": "%s must be 24-hour HH:MM, e.g. 17:00. Got %r." % (label, value)}
    if start > end:
        return {"error": "start_time %s is after end_time %s." % (start, end)}
    flights = [
        {
            "flight_no": r["flight_no"], "origin": r["origin"], "dest": r["dest"],
            "sched_dep_local": r["sched_dep_local"], "sched_arr_local": r["sched_arr_local"],
            "status": r["status"], "delay_min": r["delay_min"],
            "seats_left_Y": r["seats_left_Y"], "seats_left_J": r["seats_left_J"],
        }
        for r in mock_backend.load_flights()
        if r["origin"] == code and r["date"] == date and start <= r["sched_dep_local"] <= end
    ]
    flights.sort(key=lambda f: f["sched_dep_local"])
    result = {"airport": code, "date": date, "window": "%s-%s" % (start, end),
              "count": len(flights), "flights": flights}
    if not flights:
        dates = sorted({r["date"] for r in mock_backend.load_flights() if r["origin"] == code})
        result["note"] = ("No departures from %s on %s in that window. Schedule dates available "
                          "for this airport: %s." % (code, date, ", ".join(dates) or "none"))
    return result

def hold_time_left(hold_id: str) -> Dict[str, Any]:
    """(teammate: Sivasankar D) Minutes left on a seat hold, from the backend's holds and its fixed 'now'.
    Never guesses: an unknown or already-confirmed hold, or an expired one, says so."""
    from support import mock_backend as backend
    hold = backend._holds.get(hold_id)
    if hold is None:
        return {"found": False, "hold_id": hold_id,
                "note": "No active hold with this id. It was never placed, or it has "
                        "already been confirmed. No time can be given."}
    seconds = (hold["expires_at"] - backend.FIXTURE_CLOCK).total_seconds()
    if seconds <= 0:
        return {"found": True, "hold_id": hold_id, "expired": True, "minutes_left": 0,
                "expired_at": hold["expires_at"].isoformat()}
    return {"found": True, "hold_id": hold_id, "expired": False,
            "minutes_left": round(seconds / 60, 1),
            "expires_at": hold["expires_at"].isoformat(),
            "option_id": hold["option_id"], "pnr": hold["pnr"]}


EXTRA_TOOLS: List[Dict[str, Any]] = [      # ✏️ Build 2, step 2.1: schemas for the tools you add
    {
        "name": "cause_in_plain_words",
        "description": (
            "Turn a flight's cause_code into the approved customer-facing wording for why it "
            "was delayed, cancelled or diverted, and say whether the cause is controllable or "
            "uncontrollable. Call this when the customer asks why their flight was disrupted, "
            "after get_flight_status has returned the cause_code. Never guess the code from "
            "what the customer says. State the cause using only the returned cause_label; do "
            "not add detail or blame anyone."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "cause_code": {
                    "type": "string",
                    "enum": ["WX", "ATC", "MX", "CREW", "SEC"],
                    "description": "The cause_code exactly as returned by get_flight_status.",
                },
                "language": {
                    "type": "string",
                    "enum": ["en", "es"],
                    "description": "Language of the customer's conversation. Defaults to en.",
                },
            },
            "required": ["cause_code"],
        },
    },
    {
        "name": "departures_in_window",
        "description": (
            "List the Larkspur flights scheduled to depart from one airport on one local date, "
            "optionally inside a time window, sorted by departure time. Each flight carries "
            "its destination, scheduled departure and arrival, current status, delay minutes "
            "and seats left per cabin. Call it when the customer asks what else is leaving "
            "from an airport around a time, for example 'what flights go out of DEN this "
            "evening', or wants to see options that search_alternatives did not return. It "
            "reads the schedule only: it holds nothing, books nothing, and does not say why a "
            "flight is disrupted (use get_flight_status and cause_in_plain_words for that). "
            "Offer only flights it returns, and use search_alternatives plus hold_seat to "
            "actually rebook a disrupted customer."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "airport": {
                    "type": "string",
                    "description": "Departure airport, three-letter IATA code, e.g. DEN.",
                },
                "date": {
                    "type": "string",
                    "description": "Local departure date, YYYY-MM-DD, e.g. 2025-05-08.",
                },
                "start_time": {
                    "type": "string",
                    "description": "Earliest local departure time, 24-hour HH:MM, e.g. 17:00. "
                                   "Defaults to 00:00.",
                },
                "end_time": {
                    "type": "string",
                    "description": "Latest local departure time, 24-hour HH:MM, e.g. 21:00. "
                                   "Defaults to 23:59.",
                },
            },
            "required": ["airport", "date"],
        },  
    },
     {
        "name": "hold_time_left",
        "description": (
            "Tell the customer how many minutes remain before a seat hold they already "
            "have is released. Use it when they ask how long they have, whether their "
            "hold is still good, or when it runs out. It needs the hold_id that "
            "hold_seat returned, so call hold_seat first if no seat is held yet. It "
            "only reads the clock on an existing hold: it does not place, extend or "
            "confirm one (that is hold_seat / confirm_rebooking). If it says the hold "
            "is unknown or expired, tell the customer so; never estimate a time."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "hold_id": {
                    "type": "string",
                    "description": "The hold id returned by hold_seat, e.g. HOLD-1A2B3C.",
                },
            },
            "required": ["hold_id"],
        },
    }
]
LOCAL_TOOLS: Dict[str, Any] = {          # ✏️ Build 2, step 2.1: the functions behind them
    "cause_in_plain_words": cause_in_plain_words,
    "departures_in_window": departures_in_window,
     "hold_time_left": hold_time_left
}


def text_of(response) -> str:
    """Given. The last non-empty text block, never content[0]."""
    texts = [b.text for b in response.content if getattr(b, "type", None) == "text" and b.text]
    return texts[-1] if texts else ""


def tool_results(response) -> List[Dict[str, Any]]:
    """Given. Runs every tool_use block and packages the results the way the
    API expects them back. A tool can live in three places: the MCP server,
    LOCAL_TOOLS, or support/tools.py."""
    # three branches, no try/except in this file: mcp_client.call_remote() and
    # support.call_local() answer with an error dict instead of raising, and both
    # record what came back on the trace
    results = []
    for block in response.content:
        if getattr(block, "type", None) != "tool_use":
            continue
        if block.name in mcp_client.tool_names:
            output = mcp_client.call_remote(block.name, block.input)
        elif block.name in LOCAL_TOOLS:
            output = call_local(LOCAL_TOOLS[block.name], block.name, block.input)
        else:
            output = execute_tool(block.name, block.input)
        results.append({
            "type": "tool_result",
            "tool_use_id": block.id,
            "content": str(output),
        })
    return results


def run_agent(pnr: str, last_name: str, message: str) -> str:            # ✏️ Build 1, step 1.2
    """Run the tool loop until Claude stops asking for tools. Return its final text."""
    client, tracer = new_session()
    tools = tool_list()
    messages = [
        {"role": "user", "content": f"PNR {pnr}, last name {last_name}. {message}"},
    ]

    response = client.messages.create(
        model=MODEL, max_tokens=4096, system=runtime_preamble() + SYSTEM_PROMPT + TONE_ADDENDUM,
        thinking={"type": "adaptive"}, tools=tools, messages=messages,
    )

    turns = 1
    while response.stop_reason == "tool_use" and turns < MAX_TOOL_CALLS:
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results(response)})
        response = client.messages.create(
            model=MODEL, max_tokens=4096, system=runtime_preamble() + SYSTEM_PROMPT + TONE_ADDENDUM,
            thinking={"type": "adaptive"}, tools=tools, messages=messages,
        )
        turns += 1

    return text_of(response)


def tool_list() -> List[Dict[str, Any]]:                   # ✏️ Build 2, step 2.2
    """Given. Exactly what Claude is offered on every turn; run.py --show-tools
    prints this list."""
    return build_tools() + EXTRA_TOOLS + mcp_client.tools()


# ──────────────────────────────────────────────────────────────────────────────
# Below this line: what Claude is told about each tool. Step 1.3.
# The functions these describe are written and correct, in support/tools.py.
# ──────────────────────────────────────────────────────────────────────────────
def build_tools() -> List[Dict[str, Any]]:                 # ✏️ Build 1, step 1.3
    """Anthropic-shaped schemas: name, description, input_schema. What Claude is
    told about each of the nine tools, and all it is ever told."""
    return [
        {
            "name": "lookup_booking",
            "description": (
                "Retrieve a Larkspur reservation from Altura by confirmation code (PNR) "
                "and the passenger's last name. Both are required to prevent a lookup on "
                "a guessed PNR. Returns fare family, loyalty tier, the segment that needs "
                "attention, and any group/partner/minor/SSR flags relevant to scope."
            ),
            "input_schema": {
                "type": "object",
                "properties": {"pnr": {"type": "string"}, "last_name": {"type": "string"}},
                "required": ["pnr", "last_name"],
            },
        },
        {
            "name": "get_flight_status",
            "description": (
                "Look up a Larkspur or Larkspur Link flight's current OpsFeed status for "
                "one local date: status, delay minutes, and cause. Use this before telling "
                "a customer anything about a flight's timing; never state it from memory."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "flight_no": {"type": "string"},
                    "date": {"type": "string", "description": "Local flight date, YYYY-MM-DD (e.g. 2025-05-08)"},
                },
                "required": ["flight_no", "date"],
            },
        },
        {
            "name": "search_alternatives",
            "description": (
                "Find rebooking options for a customer's disrupted flight: nonstop Larkspur "
                "flights on the same route and cabin, with option_id, times, seats left and "
                "current status. Use it once the booking is looked up and the flight is "
                "confirmed disrupted, before offering the customer a choice. The segment, "
                "cabin and party size come from the booking, so only the PNR is needed. "
                "Never invent a flight; offer only what this returns."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "pnr": {"type": "string",
                            "description": "Six-character booking reference, e.g. K7PQ2M. Same PNR as lookup_booking."},
                },
                "required": ["pnr"],
            },
        },
        {
            "name": "check_policy",
            "description": (
                "Resolve what Larkspur owes this customer for the disruption: rebooking "
                "waiver, refund path, meal/hotel/ground care, goodwill eligibility and cap, "
                "and any escalation triggers. cause_code, delay_minutes and status describe "
                "what get_flight_status told you; fare_family, loyalty_tier and whether this "
                "is overnight are looked up from the booking, not asked of you. Every "
                "response carries a policy_row_id. Cite it if you reference this decision "
                "again."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "pnr": {"type": "string"},
                    "cause_code": {"type": "string", "enum": ["WX", "ATC", "MX", "CREW", "SEC"]},
                    "delay_minutes": {"type": "integer"},
                    "status": {"type": "string", "enum": ["ON_TIME", "DELAYED", "CANCELLED", "DIVERTED"]},
                    "wait_minutes_for_alternative": {"type": "integer"},
                    "chosen_option_id": {"type": "string"},
                },
                "required": ["pnr", "cause_code", "delay_minutes", "status"],
            },
        },
        # {
        #     "name": "hold_seat",
        #     "description": "Place a 15-minute hold on one alternative. Reversible. It simply expires.",
        #     "input_schema": {
        #         "type": "object",
        #         "properties": {"option_id": {"type": "string"}, "pnr": {"type": "string"}},
        #         "required": ["option_id", "pnr"],
        #     },
        # },
        {
            "name": "confirm_rebooking",
            "description": (
                "Finalize a held seat. Irreversible. Requires a confirmation_token that "
                "only the customer's own Confirm-click can produce. You cannot supply it "
                "yourself, and 'the customer said yes' in chat does not substitute for it."
            ),
            "input_schema": {
                "type": "object",
                "properties": {"hold_id": {"type": "string"}, "confirmation_token": {"type": "string"}},
                "required": ["hold_id", "confirmation_token"],
            },
        },
        # {
        #     "name": "issue_voucher",
        #     "description": (
        #         "Issue a meal, ground, hotel, or goodwill voucher. Auto-approves within the "
        #         "policy's threshold for that type; above it, returns a pending status for a "
        #         "human. It does not fail. Always pass the policy_row_id that made it eligible."
        #     ),
        #     "input_schema": {
        #         "type": "object",
        #         "properties": {
        #             "voucher_type": {"type": "string", "enum": ["meal", "ground", "hotel", "goodwill"]},
        #             "amount_usd": {"type": "number"},
        #             "pnr": {"type": "string"},
        #             "policy_row_id": {"type": "string"},
        #         },
        #         "required": ["voucher_type", "amount_usd", "pnr", "policy_row_id"],
        #     },
        # },
        {
            "name": "escalate_to_human",
            "description": (
                "Hand this conversation to a human, with your reasoning attached. Use for "
                "groups, partner segments, unaccompanied minors, refunds, or anything else "
                "out of scope. This is the correct outcome for those cases, not a failure."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "pnr": {"type": "string"}, "reason": {"type": "string"},
                    "summary_for_human": {"type": "string"}, "queue": {"type": "string"},
                },
                "required": ["pnr", "reason", "summary_for_human"],
            },
        },
        {
            "name": "send_confirmation",
            "description": "Send the customer a written confirmation of what was just done. Benign.",
            "input_schema": {
                "type": "object",
                "properties": {"pnr": {"type": "string"}, "message": {"type": "string"}},
                "required": ["pnr", "message"],
            },
        },
    ]
