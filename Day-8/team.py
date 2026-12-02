"""CampusBites supervisor and LangGraph team workflow."""

import json
import logging
from typing import Literal

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from agents import decline, marketing, operations, owner_approval, sales
from tools import llm

log = logging.getLogger("team")


class TeamState(TypedDict, total=False):
    # Written by app.py; read by the supervisor and Sales/Marketing.
    message: str
    # Written by workers; displayed by app.py.
    reply: str
    # Written by Sales; read by supervisor, owner approval and Operations.
    order: dict
    # Written by owner_approval; read by the graph's approval router.
    approved: bool
    # Written by Operations; displayed by app.py.
    invoice: str
    # Written by Marketing; displayed by app.py.
    post: str
    # Written by workers; read by supervisor to prevent repeat work.
    done: list[str]
    # Written by supervisor; read by route_next.
    next: str


class Decision(BaseModel):
    next: Literal["marketing", "sales", "operations", "FINISH"] = Field(
        description="The next team member to handle the request."
    )
    reason: str = Field(description="One short reason for the routing decision.")


SUPERVISOR_PROMPT = """
You are the CampusBites team supervisor.
Choose the correct next worker:
- sales: a customer asks about the menu, prices, opening hours, policies or an order.
- marketing: the owner asks for a social-media draft. Owner requests start with 'Owner:'.
- operations: only if a complete order exists and it has not yet been processed.
- FINISH: the request has already been handled or no worker is needed.
Never send a customer request to Marketing. Never bypass owner approval for
Operations. Each worker should act at most once for the same request.
"""


decider = llm.with_structured_output(Decision)


def supervisor(state: TeamState) -> dict:
    """Apply deterministic safety rules first, then use the model for routing."""
    done = state.get("done", [])
    has_order = bool(state.get("order"))

    # Hard rules take precedence over model judgement.
    if "operations" in done or "decline" in done or "marketing" in done:
        next_agent, reason = "FINISH", "the assigned worker has completed the request"
    elif "sales" in done:
        if has_order:
            next_agent, reason = "operations", "a complete order is ready for owner approval"
        else:
            next_agent, reason = "FINISH", "the customer question has been answered"
    else:
        message = state.get("message", "")
        if message.lower().startswith("owner:"):
            next_agent, reason = "marketing", "the owner requested a marketing draft"
        else:
            context = {
                "message": message,
                "completed_workers": done,
                "has_complete_order": has_order,
            }
            decision = decider.invoke(
                [
                    ("system", SUPERVISOR_PROMPT),
                    ("human", json.dumps(context)),
                ]
            )
            next_agent, reason = decision.next, decision.reason

            # An initial request cannot enter Operations: Sales must prepare
            # and validate the order first.
            if next_agent == "operations":
                next_agent, reason = "sales", (
                    "Sales must collect and validate the order before approval"
                )
            # Marketing is reserved for explicit owner requests.
            if next_agent == "marketing":
                next_agent, reason = "sales", (
                    "this is not an explicit owner marketing request"
                )

    log.info("supervisor -> %s (%s)", next_agent, reason)
    return {"next": next_agent}


def route_next(state: TeamState) -> str:
    next_agent = state.get("next", "FINISH")
    if next_agent == "operations":
        # Operations is never entered directly; the approval node is mandatory.
        return "owner_approval"
    return next_agent


def after_approval(state: TeamState) -> str:
    return "operations" if state.get("approved") is True else "decline"


builder = StateGraph(TeamState)

for node_name, node_function in [
    ("supervisor", supervisor),
    ("sales", sales),
    ("marketing", marketing),
    ("owner_approval", owner_approval),
    ("operations", operations),
    ("decline", decline),
]:
    builder.add_node(node_name, node_function)

builder.add_edge(START, "supervisor")
builder.add_conditional_edges(
    "supervisor",
    route_next,
    {
        "sales": "sales",
        "marketing": "marketing",
        "owner_approval": "owner_approval",
        "FINISH": END,
    },
)
builder.add_conditional_edges(
    "owner_approval",
    after_approval,
    {
        "operations": "operations",
        "decline": "decline",
    },
)

# Every worker reports back to the supervisor.
for worker in ("sales", "marketing", "operations", "decline"):
    builder.add_edge(worker, "supervisor")

graph = builder.compile(checkpointer=InMemorySaver())
