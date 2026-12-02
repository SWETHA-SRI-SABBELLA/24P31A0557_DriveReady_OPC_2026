"""CampusBites worker agents: sales, marketing, owner approval and operations."""

import logging
from typing import Literal

from langchain.agents import create_agent
from langgraph.types import interrupt
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from tools import MENU, get_price, is_open, llm, save_order, search_faq

log = logging.getLogger("team")


class OrderExtraction(BaseModel):
    """Structured facts extracted only from the customer's current message."""

    is_order_request: bool = Field(
        description="True only when the customer is asking to place or prepare an order."
    )
    name: str | None = Field(description="Customer name, or null if not provided.")
    item: str | None = Field(description="One exact CampusBites menu item, or null.")
    qty: int | None = Field(description="Positive order quantity, or null.")
    date: str | None = Field(description="Pickup date as stated by the customer, or null.")


class Order(BaseModel):
    """Validated CampusBites order."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    item: Literal["idli", "dosa", "upma", "poori", "veg fried rice", "tea", "coffee"]
    qty: int = Field(ge=1, strict=True)
    date: str = Field(min_length=1)


SALES_PROMPT = f"""
You are the Sales and Support agent for CampusBites, a fictional campus canteen
training application. It does not place real orders.

Available menu and unit prices:
{MENU}

Your responsibilities:
- Answer customer questions politely and simply.
- Use get_price for price calculations.
- Use is_open for general opening hours and never invent special-day timings.
- Use search_faq for policies and other FAQ questions.
- Menu membership does not mean live stock is available.
- Collect customer name, exact menu item, positive quantity and pickup date
  when a customer wants to place an order.
- Ask for missing order details. Never invent them.
- Never save an order or claim it is confirmed.
- Tell the customer a complete test order must be approved by the owner.
- Reply in English or Telugu to match the customer.
- Keep replies under 60 words.
"""

sales_agent = create_agent(
    model=llm,
    tools=[get_price, is_open, search_faq],
    system_prompt=SALES_PROMPT,
)

extractor = llm.with_structured_output(
    OrderExtraction,
    method="json_schema",
    strict=True,
)


def sales(state: dict) -> dict:
    """Answer the customer and extract a complete order, if one was requested."""
    message = state["message"]

    result = sales_agent.invoke(
        {"messages": [{"role": "user", "content": message}]}
    )
    reply = result["messages"][-1].content
    update = {
        "reply": reply,
        "done": state.get("done", []) + ["sales"],
    }

    extracted = extractor.invoke(
        [
            (
                "system",
                "Extract order details only from the supplied customer message. "
                "Do not infer missing values. Set is_order_request false for "
                "ordinary menu, price, hours or policy questions. Use only the "
                "exact CampusBites menu items. Set missing fields to null.",
            ),
            ("human", message),
        ]
    )

    if not extracted.is_order_request:
        log.info("sales: customer question answered")
        return update

    details = {
        "name": extracted.name.strip() if extracted.name else None,
        "item": extracted.item.strip().lower() if extracted.item else None,
        "qty": extracted.qty,
        "date": extracted.date.strip() if extracted.date else None,
    }

    if any(value is None or value == "" for value in details.values()):
        log.info("sales: order request has missing details")
        update["reply"] = (
            "I can prepare a CampusBites test-order request. Please provide "
            "your name, menu item, quantity and pickup date."
        )
        return update

    try:
        order = Order.model_validate(details)
    except ValidationError:
        log.info("sales: order details need correction")
        update["reply"] = (
            "Please check the order details. Use an available menu item, "
            "a positive whole-number quantity, your name and a pickup date."
        )
        return update

    total = MENU[order.item] * order.qty
    update["order"] = {**order.model_dump(), "total": total}
    update["reply"] = (
        f"Order request prepared: {order.qty} x {order.item} for "
        f"{order.name}, pickup on {order.date}. Total: Rs {total}. "
        "This is not confirmed yet; it needs owner approval."
    )
    log.info("sales: complete order request prepared")
    return update


MARKETING_PROMPT = """
You are the Marketing agent for CampusBites, a fictional campus canteen.
Draft a short, friendly social-media post only when the owner asks.
Never publish or schedule anything. Never invent menu items, prices, discounts,
offers, events or claims. Use only facts in the owner's request and the
CampusBites menu. Keep the draft under 40 words.
"""


def marketing(state: dict) -> dict:
    """Draft a post for owner review; this agent never publishes."""
    request = state["message"]
    if request.lower().startswith("owner:"):
        request = request.split(":", 1)[1].strip()

    post = llm.invoke(
        [
            ("system", MARKETING_PROMPT),
            ("human", request),
        ]
    ).content

    log.info("marketing: draft created for owner review")
    return {
        "post": post,
        "reply": "Draft post for the owner to review:\n" + post,
        "done": state.get("done", []) + ["marketing"],
    }


def owner_approval(state: dict) -> dict:
    """Pause the graph until the owner explicitly approves or declines."""
    decision = interrupt(
        {
            "question": "Approve this CampusBites test order?",
            "order": state["order"],
        }
    )
    approved = str(decision).strip().lower() in ("yes", "y")
    log.info("owner_approval: approved=%s", approved)
    return {"approved": approved}


def operations(state: dict) -> dict:
    """Save and invoice an order only after explicit owner approval."""
    if state.get("approved") is not True:
        log.warning("operations blocked: owner approval missing")
        return {
            "reply": "The order was not saved because owner approval is missing."
        }

    order = state["order"]
    save_order(order)

    invoice = (
        "CAMPUSBITES TEST ORDER INVOICE\n"
        f"Customer: {order['name']}\n"
        f"Item: {order['qty']} x {order['item']}\n"
        f"Pickup date: {order['date']}\n"
        f"Total: Rs {order['total']}\n"
        "Training prototype only; not a real canteen order."
    )

    log.info("operations: approved test order saved and invoice prepared")
    return {
        "invoice": invoice,
        "reply": f"Owner approved the test order.\n\n{invoice}",
        "done": state.get("done", []) + ["operations"],
    }


def decline(state: dict) -> dict:
    """Handle an owner rejection without writing to the orders file."""
    log.info("decline: owner rejected the test order")
    return {
        "reply": (
            "The owner did not approve this test order, so it was not saved."
        ),
        "done": state.get("done", []) + ["decline"],
    }
