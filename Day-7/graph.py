from typing import Literal
from typing_extensions import TypedDict

from pydantic import BaseModel, Field, ConfigDict

from langgraph.graph import StateGraph, START, END

from langgraph.checkpoint.memory import InMemorySaver

from langgraph.types import interrupt

from tools import llm, MENU, save_order


# 1. Extract customer-provided details

class OrderDraft(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str | None

    item: str | None

    qty: int | None

    date: str | None


# 2. Validate the order

class Order(BaseModel):

    name: str = Field(min_length=1)

    item: Literal[
        "idli",
        "dosa",
        "upma",
        "poori",
        "veg fried rice",
        "tea",
        "coffee"
    ]

    qty: int = Field(ge=1, strict=True)

    date: str = Field(min_length=1)


# 3. Shared state

class CampusState(TypedDict, total=False):

    message: str

    order: dict

    approved: bool

    reply: str


# 4. Structured output extractor

extractor = llm.with_structured_output(
    OrderDraft,
    method="json_schema",
    strict=True
)


# 5. Sales and Support node

def sales(state: CampusState) -> dict:

    draft = extractor.invoke([

        {
            "role": "system",

            "content": """
Extract order details from the customer message.

Do not invent missing information.
Use null for any missing field.

Only extract details for an actual order request.
For questions or greetings, return null fields.

Normalize plurals:
idlis -> idli
dosas -> dosa
coffees -> coffee
pooris -> poori

Keep unsupported items as provided.
Do not replace them with other menu items.

Preserve the customer's pickup date.
"""
        },

        {
            "role": "user",
            "content": state["message"]
        }
    ])

    details = draft.model_dump()

    for key in ("name", "item", "date"):

        if isinstance(details[key], str):

            details[key] = details[key].strip()

    if isinstance(details["item"], str):

        details["item"] = details["item"].lower()

    order = Order.model_validate(details)

    total = MENU[order.item] * order.qty

    return {
        "order": {
            **order.model_dump(),
            "total": total
        }
    }


# 6. Owner approval node

def owner_approval(state: CampusState) -> dict:

    decision = interrupt({

        "question": "Approve this order?",

        "order": state["order"]
    })

    return {
        "approved": str(decision).strip().lower()
                    in ("yes", "y")
    }


# 7. Operations node

def operations(state: CampusState) -> dict:

    if state.get("approved") is not True:

        raise ValueError("Owner approval is required.")

    o = state["order"]

    save_order(o)

    return {

        "reply": (
            f"Confirmed, {o['name']}! "
            f"{o['qty']} x {o['item']} "
            f"for {o['date']}, "
            f"Rs {o['total']}."
        )
    }


# 8. Decline node

def decline(state: CampusState) -> dict:

    return {

        "reply": (
            "Sorry, we cannot confirm "
            "this order right now."
        )
    }


# 9. Conditional routing

def after_approval(state: CampusState) -> str:

    if state["approved"]:

        return "operations"

    return "decline"


# 10. Build the workflow

builder = StateGraph(CampusState)


builder.add_node("sales", sales)

builder.add_node(
    "owner_approval",
    owner_approval
)

builder.add_node(
    "operations",
    operations
)

builder.add_node("decline", decline)


# 11. Connect the nodes

builder.add_edge(START, "sales")

builder.add_edge(
    "sales",
    "owner_approval"
)


builder.add_conditional_edges(

    "owner_approval",

    after_approval,

    {
        "operations": "operations",
        "decline": "decline"
    }
)


builder.add_edge("operations", END)

builder.add_edge("decline", END)


# 12. Compile with a checkpointer

graph = builder.compile(
    checkpointer=InMemorySaver()
)