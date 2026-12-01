import csv
import os

from pathlib import Path
from dotenv import load_dotenv
from langchain_groq import ChatGroq


load_dotenv()

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2,
    max_retries=3
)


MENU = {
    "idli": 20,
    "dosa": 35,
    "upma": 25,
    "poori": 40,
    "veg fried rice": 60,
    "tea": 10,
    "coffee": 15
}


def save_order(
    order: dict,
    path: str = "data/orders.csv"
) -> None:

    """Append one approved order to the orders file."""

    file_path = Path(path)

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    is_new = (
        not file_path.exists()
        or file_path.stat().st_size == 0
    )

    with open(
        file_path,
        "a",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "name",
                "item",
                "qty",
                "date",
                "total"
            ]
        )

        if is_new:
            writer.writeheader()

        writer.writerow(order)