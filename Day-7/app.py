import uuid

from langgraph.types import Command

from graph import graph


while True:

    msg = input(
        "\nCustomer (or 'quit'): "
    ).strip()


    if msg.lower() == "quit":

        break


    if not msg:

        continue


    config = {

        "configurable": {

            "thread_id": str(uuid.uuid4())
        }
    }


    try:

        result = graph.invoke(

            {"message": msg},

            config
        )


        if "__interrupt__" in result:

            order = result[
                "__interrupt__"
            ][0].value["order"]


            print("\nOWNER, APPROVE THIS ORDER?")

            print("Name:", order["name"])

            print("Item:", order["item"])

            print("Quantity:", order["qty"])

            print("Pickup date:", order["date"])

            print("Total: Rs", order["total"])


            while True:

                answer = input(
                    "\nApprove? (yes/no): "
                ).strip().lower()

                if answer in ("yes", "y", "no", "n"):

                    break

                print("Please enter yes or no.")


            result = graph.invoke(

                Command(resume=answer),

                config
            )


        print("\nBot:", result["reply"])


    except Exception as e:

        print(
            "\nBot: Sorry, I could not process that order. "
            "Check the name, menu item, quantity and pickup date."
        )

        print("Error type:", type(e).__name__)