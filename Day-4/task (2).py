"""Day 4: CampusBites tools, structured output and Google Sheets.
Training prototype, not a real canteen ordering service.
"""
import argparse
import os
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

MENU = {"idli": 20, "dosa": 35, "upma": 25, "poori": 40,
        "veg fried rice": 60, "tea": 10, "coffee": 15}
HOURS = "8 AM to 5 PM"
HEADERS = ["name", "item", "qty", "date", "total"]
ALIASES = {"idlis": "idli", "dosas": "dosa", "pooris": "poori",
           "upmas": "upma", "coffees": "coffee", "teas": "tea"}

SYSTEM = """You are the friendly order assistant for CampusBites, a test application.
We serve vegetarian food only. Students may pre-order for campus pickup.
Bulk orders require two hours' notice.
Always use get_price for prices, check_availability for menu membership,
and is_open for timings. Normalize plural item names. Never invent menu items,
prices, discounts, stock, or opening hours for a specific day.
Refer unknown information to the canteen manager.
Collect name, item, positive quantity and pickup date. Ask for missing details;
never invent them. Use log_order only for an explicitly requested, complete
order, to prepare a preview. Ask the customer to type CONFIRM to save it.
Only the application handles confirmation and saving. Do not claim a save
before the application reports success. This is not a real order service.
Reply politely in under 60 words, in English or Telugu matching the customer."""


class Order(BaseModel):
    """Structured customer order; pickup date is text, not calendar-validated."""
    name: str = Field(min_length=1, description="Customer's name")
    item: Literal["idli", "dosa", "upma", "poori", "veg fried rice", "tea", "coffee"]
    qty: int = Field(ge=1, description="Positive quantity")
    date: str = Field(min_length=1, description="Pickup date as stated by customer")


def normalize_item(item: str) -> str:
    item = item.lower().strip()
    return ALIASES.get(item, item)


def price(item: str, qty: int = 1) -> str:
    item = normalize_item(item)
    if item not in MENU:
        return f"'{item}' is not on the menu."
    if type(qty) is not int or qty <= 0:
        return "Quantity must be a positive integer."
    return f"{qty} x {item} = Rs {MENU[item] * qty}"


def availability(item: str) -> str:
    item = normalize_item(item)
    if item in MENU:
        return f"{item} is listed on our menu."
    return f"{item} is not listed on our menu."


def opening_hours(day: str = "") -> str:
    if day.strip():
        return (f"General opening hours are {HOURS}. Opening hours "
                f"specifically for {day} are not confirmed.")
    return f"CampusBites opening hours are {HOURS}."


# Single-user session state. No database or API calls occur on import.
ws = None
agent = None
llm = None
history = []
pending_order = None


def preview(order: Order) -> str:
    return (f"Order preview: {order.name}, {order.qty} x {order.item}, "
            f"pickup on {order.date}, Rs {MENU[order.item] * order.qty}. "
            "Type CONFIRM to save this test order.")


def prepare_order(name: str, item: str, qty: int, date: str) -> str:
    """Validate and stage a pending order, without writing to the sheet."""
    global pending_order
    pending_order = None
    try:
        order = Order(name=name.strip(), item=normalize_item(item),
                      qty=qty, date=date.strip())
    except ValidationError:
        return "Invalid order. Please correct the details."
    pending_order = order
    return preview(order)


def confirm_order() -> str:
    """Save the exact preview, once, on explicit application confirmation."""
    global pending_order
    if pending_order is None:
        return "There is no pending order to confirm."
    order = pending_order
    try:
        if ws is None or ws.row_values(1) != HEADERS:
            return "Incorrect spreadsheet headings or connection. Order not saved."
    except Exception as exc:
        print("Sheet read error:", type(exc).__name__)
        return "Could not check spreadsheet. Order not saved."
    total = MENU[order.item] * order.qty
    # Consume the preview before attempting a write. Never automatically retry
    # an ambiguous network failure: the row might already have been saved.
    pending_order = None
    try:
        ws.append_row([order.name, order.item, order.qty, order.date, total],
                      value_input_option="RAW")
    except Exception as exc:
        print("Sheet write error:", type(exc).__name__)
        return "Save could not be verified. Check the sheet before retrying."
    return (f"Test order saved successfully: {order.qty} x {order.item} "
            f"for {order.name}, pickup on {order.date}. Total: Rs {total}.")


def build_tools():
    from langchain.tools import tool

    @tool
    def get_price(item: str, qty: int = 1) -> str:
        """Calculate total price in rupees for a menu item and quantity."""
        return price(item, qty)

    @tool
    def check_availability(item: str) -> str:
        """Check whether a food item is listed on the menu, not live stock."""
        return availability(item)

    @tool
    def is_open(day: str = "") -> str:
        """Return general CampusBites opening hours, optionally for a day."""
        return opening_hours(day)

    @tool
    def log_order(name: str, item: str, qty: int, date: str) -> str:
        """Prepare a test order preview only when name, item, positive quantity
        and pickup date are supplied. Never invent missing details. The app
        saves the preview only when the customer explicitly types CONFIRM.
        """
        return prepare_order(name, item, qty, date)

    return [get_price, check_availability, is_open, log_order]


def reset_chat():
    global history, pending_order
    history = []
    pending_order = None


def chat(text: str) -> str:
    global history, pending_order
    if text.strip().upper() == "CONFIRM":
        answer = confirm_order()
        history.extend([{"role": "user", "content": text},
                        {"role": "assistant", "content": answer}])
        return answer
    # Other messages invalidate the previous confirmation preview.
    pending_order = None
    try:
        result = agent.invoke({"messages": history + [{"role": "user", "content": text}]})
        history = result["messages"]
        # Show the exact staged data, rather than trusting a rewritten summary.
        if pending_order is not None:
            return preview(pending_order)
        return history[-1].content
    except Exception as exc:
        pending_order = None
        print("Agent error:", type(exc).__name__)
        if type(exc).__name__ == "RateLimitError":
            return "We are a little busy. Please try again later."
        return "Sorry, something went wrong. Please try again."


def initialize(sheet_id=None, *, create_sheet=False, credentials_file=None):
    """Authenticate and open a dedicated test sheet by ID, or explicitly create one."""
    global ws, agent, llm
    import gspread
    from langchain_groq import ChatGroq
    from langchain.agents import create_agent
    if not os.environ.get("GROQ_API_KEY"):
        raise RuntimeError("Set GROQ_API_KEY in your environment or Colab Secrets.")
    if bool(sheet_id) == bool(create_sheet):
        raise ValueError("Choose exactly one: existing sheet ID or create_sheet=True.")
    if credentials_file:
        gc = gspread.service_account(filename=credentials_file)
    else:
        # Colab: call auth.authenticate_user() before initialize().
        from google.auth import default
        creds, _ = default(scopes=["https://www.googleapis.com/auth/spreadsheets",
                                  "https://www.googleapis.com/auth/drive"])
        gc = gspread.authorize(creds)
    sh = gc.create("CampusBites Orders - Test") if create_sheet else gc.open_by_key(sheet_id)
    ws = sh.sheet1
    if not ws.get_all_values():
        ws.append_row(HEADERS, value_input_option="RAW")
    if ws.row_values(1) != HEADERS:
        raise ValueError("Incorrect headers. Inspect your test sheet before changing it.")
    llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2, max_retries=3)
    agent = create_agent(model=llm, tools=build_tools(), system_prompt=SYSTEM)
    reset_chat()
    print("Test sheet ready:", sh.url)
    return sh


MESSAGES = ["Hii Ravi here need 3 dosas for 24th Dec pls",
            "Priya this side, pack five idlis for 25 Dec",
            "Hey I'm Arjun, want 2 coffees tomorrow",
            "Sravani here need 4 poori for Monday",
            "This is Kiran, get me 2 plates veg fried rice for Friday"]


def extraction_demo():
    extractor = llm.with_structured_output(Order)
    for message in MESSAGES:
        try:
            order = extractor.invoke("Extract only the supplied details. Do not invent data.\n" + message)
            print(message, "->", order.model_dump(), "Total:", MENU[order.item] * order.qty)
        except Exception as exc:
            print("Extraction failed:", type(exc).__name__)


def tool_description_experiment():
    from langchain.tools import tool
    from langchain.agents import create_agent
    @tool
    def tool1(item: str, qty: int = 1) -> str:
        """Does stuff."""
        return price(item, qty)
    good_price, menu_tool, hours_tool, _ = build_tools()
    prompt = "You are CampusBites' assistant. Use appropriate tools. Never invent information. Reply politely."
    for label, first in [("Clear description", good_price), ("Vague description", tool1)]:
        test_agent = create_agent(model=llm, tools=[first, menu_tool, hours_tool], system_prompt=prompt)
        result = test_agent.invoke({"messages": [{"role": "user", "content": "How much do four dosas cost?"}]})
        print(label)
        for message in result["messages"]:
            message.pretty_print()


def trace_demo():
    from langchain_core.messages import AIMessage, ToolMessage
    reset_chat()
    print(chat("What are your opening hours? And how much do three dosas cost?"))
    for message in history:
        message.pretty_print()
    print("Model messages:", sum(isinstance(m, AIMessage) for m in history))
    print("Tool messages:", sum(isinstance(m, ToolMessage) for m in history))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sheet-id", help="ID of your existing dedicated test sheet")
    group.add_argument("--create-sheet", action="store_true", help="Create a new test sheet once")
    parser.add_argument("--credentials", default=os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"))
    parser.add_argument("--demos", action="store_true", help="Run extraction, description and trace demos")
    args = parser.parse_args()
    initialize(args.sheet_id, create_sheet=args.create_sheet, credentials_file=args.credentials)
    if args.demos:
        extraction_demo()
        tool_description_experiment()
        trace_demo()
        reset_chat()
    print("CampusBites TEST assistant. Type exit to stop.")
    while True:
        text = input("You: ").strip()
        if text.lower() == "exit":
            break
        if text:
            print("Agent:", chat(text))


if __name__ == "__main__":
    main()
