# CampusBites — Day 8: An AI Workforce with a Supervisor

CampusBites is a fictional campus-canteen assistant used as a training project. This Day 8 version demonstrates a small AI team coordinated by a supervisor. It does not place real canteen orders.

## What the team does

- **Supervisor:** chooses which worker should handle the request and records the routing reason.
- **Sales & Support:** answers menu, price, opening-hours and policy questions; gathers and validates order details.
- **Marketing:** drafts social-media content when the owner requests it. It never publishes.
- **Owner approval:** pauses a complete order and asks the owner to approve or decline it.
- **Operations:** only after owner approval, appends the test order to the CSV file and prepares an invoice.
- **Decline:** responds when the owner rejects an order; no order is saved.

## CampusBites menu

| Item | Unit price |
|---|---:|
| Idli | Rs 20 |
| Dosa | Rs 35 |
| Upma | Rs 25 |
| Poori | Rs 40 |
| Veg fried rice | Rs 60 |
| Tea | Rs 10 |
| Coffee | Rs 15 |

General opening hours: **8 AM to 5 PM**. Day-specific and holiday hours are not confirmed.

## Files

- `campusbites_faq.py` — verified CampusBites FAQ facts used to populate the vector collection.
- `tools.py` — Groq chat model, menu, persistent ChromaDB FAQ collection, `search_faq`, `get_price`, `is_open`, and append-only `save_order`.
- `agents.py` — Sales & Support, Marketing, owner-approval interrupt, Operations and decline functions.
- `team.py` — shared graph state, structured supervisor decision, routing rules and compiled LangGraph workflow.
- `app.py` — console entry point, approval resume using the same thread ID, logging and recursion guard.
- `DAY8_GITHUB_CHECKLIST.md` — manual test plan and GitHub precautions.

## Requirements

Use the existing project virtual environment and install the dependencies required by the project. The code expects compatible versions of:

- `langchain`
- `langchain-groq`
- `langgraph`
- `chromadb`
- `python-dotenv`
- `pydantic`
- `typing-extensions`

The application also needs a valid Groq API key in the existing `.env` file. The key is read by `ChatGroq` through `load_dotenv()`.

## Setup and run on Windows PowerShell

From the project root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m py_compile .\campusbites_faq.py .\tools.py .\agents.py .\team.py .\app.py
python .\app.py
```

If your virtual environment is not already present, create it and install your project's requirements before running the app. Do not upload `.env` or your API key to GitHub.

## Example interactions

Customer question:

```text
Do you deliver to hostels?
```

The Sales agent should use the FAQ and explain that hostel delivery is not confirmed.

Complete test-order request:

```text
I'm Ravi. I want 2 dosas for pickup on 24 December.
```

Sales prepares the order details and total. The graph pauses for owner approval. Answer `yes` to let Operations append the order and prepare an invoice, or `no` to decline it without saving.

Owner marketing request:

```text
Owner: Draft a short social-media post about our dosa menu.
```

Marketing creates a draft for review; it does not publish anything.

## Data and GitHub safety

- Preserve the existing `data/orders.csv`; approved test orders are appended to it.
- The ChromaDB database is created under `data/chroma_db/`.
- Keep `.env`, `team.log`, `.venv/`, `__pycache__/` and `data/chroma_db/` out of Git.
- Do not commit API keys, private credentials or customer-sensitive logs.
- Keep your Day 7 and Day 8 backup files safe.
- The older `graph.py` is not the entry point for this Day 8 workflow; `app.py` imports `graph` from `team.py`. Leave older files untouched unless you intentionally reorganize the project.

## Day 8 test checklist

1. Ask a customer FAQ question and confirm no approval prompt appears.
2. Submit a complete test order and approve it; check that one row is appended and an invoice is shown.
3. Submit another complete order and decline it; verify that no row is appended.
4. Submit an `Owner:` marketing request; verify that a draft is returned and nothing is published.
5. Review `team.log` for supervisor and worker routing messages. Ensure no secrets are logged.

**Important:** The earlier Day 4 training exercise mentioned customer `CONFIRM`. This Day 8 workflow adds an explicit owner-approval gate before the Operations worker saves an order. Customer confirmation is not a substitute for owner approval.
