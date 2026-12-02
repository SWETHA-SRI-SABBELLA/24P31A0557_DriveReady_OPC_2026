"""Shared CampusBites tools and persistent FAQ knowledge base."""

import csv
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from langchain.tools import tool
from langchain_groq import ChatGroq

from campusbites_faq import FAQS

load_dotenv()

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2,
    max_retries=3,
)

MENU = {
    "idli": 20,
    "dosa": 35,
    "upma": 25,
    "poori": 40,
    "veg fried rice": 60,
    "tea": 10,
    "coffee": 15,
}

HOURS = "8 AM to 5 PM"

ALIASES = {
    "idlis": "idli",
    "dosas": "dosa",
    "pooris": "poori",
    "upmas": "upma",
    "coffees": "coffee",
    "teas": "tea",
}


def normalize_item(item: str) -> str:
    """Normalize simple plural menu names."""
    return ALIASES.get(item.lower().strip(), item.lower().strip())


# PersistentClient keeps the FAQ collection on disk between application runs.
chroma_client = chromadb.PersistentClient(path="data/chroma_db")
faq_collection = chroma_client.get_or_create_collection(name="campusbites_faq")
faq_collection.upsert(
    ids=list(FAQS.keys()),
    documents=list(FAQS.values()),
)


@tool
def get_price(item: str, qty: int = 1) -> str:
    """Calculate the total price in rupees for a menu item and quantity."""
    item = normalize_item(item)

    if item not in MENU:
        return f"'{item}' is not on the CampusBites menu."

    if type(qty) is not int or qty <= 0:
        return "Quantity must be a positive integer."

    return f"{qty} x {item} = Rs {MENU[item] * qty}"


@tool
def is_open(day: str = "") -> str:
    """Return general CampusBites opening hours; specific-day hours are unconfirmed."""
    if day.strip():
        return (
            f"General opening hours are {HOURS}. Opening hours specifically "
            f"for {day.strip()} are not confirmed; please ask the canteen manager."
        )

    return f"CampusBites opening hours are {HOURS}."


@tool
def search_faq(question: str) -> str:
    """Search CampusBites policies and frequently asked questions."""
    results = faq_collection.query(query_texts=[question], n_results=3)
    documents = (results.get("documents") or [[]])[0]

    if not documents:
        return "I couldn't find a confirmed answer in the CampusBites FAQ."

    return "\n".join(documents)


def save_order(order: dict, path: str = "data/orders.csv") -> None:
    """Append one owner-approved order; never overwrite existing order data."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    is_new = not file_path.exists() or file_path.stat().st_size == 0
    fieldnames = ["name", "item", "qty", "date", "total"]

    with file_path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if is_new:
            writer.writeheader()
        writer.writerow({key: order[key] for key in fieldnames})
