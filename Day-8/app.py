"""Console entry point for the CampusBites Day 8 agent team."""

import logging
import uuid

from langgraph.errors import GraphRecursionError
from langgraph.types import Command

from team import graph


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[
        logging.FileHandler("team.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("team")


def run() -> None:
    print("CampusBites Day 8 AI team")
    print("Enter a customer message, or start with 'Owner:' for a marketing draft.")
    print("Type 'quit' to exit.")
    print("This is a training prototype; it does not place real canteen orders.")

    while True:
        message = input("\nYou: ").strip()
        if message.lower() == "quit":
            print("Goodbye!")
            break
        if not message:
            continue

        # A unique thread keeps each request and its approval pause separate.
        config = {
            "configurable": {"thread_id": str(uuid.uuid4())},
            "recursion_limit": 15,
        }

        try:
            result = graph.invoke({"message": message, "done": []}, config)

            interrupts = result.get("__interrupt__", ())
            if interrupts:
                approval_data = interrupts[0].value
                order = approval_data["order"]

                print("\nOWNER APPROVAL REQUIRED")
                print(
                    f"{order['name']} | {order['qty']} x {order['item']} | "
                    f"Pickup: {order['date']} | Total: Rs {order['total']}"
                )
                answer = input("Approve this test order? (yes/no): ").strip()

                # Resume the same graph thread that was paused for approval.
                result = graph.invoke(Command(resume=answer), config)

            print("\nCampusBites:", result.get("reply", "Request completed."))

        except GraphRecursionError:
            log.warning("graph stopped at the recursion limit")
            print(
                "\nCampusBites: Sorry, this request took too many steps. "
                "Please try again."
            )
        except Exception:
            log.exception("application error")
            print(
                "\nCampusBites: Sorry, something went wrong. "
                "Please check the terminal log and try again."
            )


if __name__ == "__main__":
    run()
