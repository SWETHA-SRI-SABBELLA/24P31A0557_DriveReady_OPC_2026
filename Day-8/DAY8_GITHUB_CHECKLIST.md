# CampusBites — Day 8 GitHub checklist

This is the CampusBites adaptation of the Day 8 mentor build, "An AI workforce
with a supervisor".

## Day 8 files

- `campusbites_faq.py` — verified CampusBites FAQ facts.
- `tools.py` — keeps the Groq model, menu and append-only order saver; adds
  persistent ChromaDB FAQ search, price and opening-hours tools.
- `agents.py` — Sales & Support, Marketing, owner approval, Operations and
  decline workers.
- `team.py` — shared `TeamState`, structured supervisor decision, safety rules,
  routing and LangGraph workflow.
- `app.py` — console runner, owner approval resume, logging and recursion guard.

Keep your existing `data/orders.csv`. The order saver appends rows and does not
replace existing records. The ChromaDB collection is stored in `data/chroma_db/`.

## Important Day 8 workflow

1. A customer question goes to Sales & Support.
2. A complete order is extracted and validated by Sales.
3. The supervisor routes it to the owner-approval interrupt.
4. If the owner says `yes`, Operations appends the order and prepares an invoice.
5. If the owner says `no`, the decline worker responds and the CSV is unchanged.
6. An explicit `Owner:` request goes to Marketing, which drafts but never publishes.

Day 8 adds owner approval before saving. This is a new safety gate on top of the
earlier Day 4 training prototype's customer `CONFIRM` example. Do not use the
old `CONFIRM` rule as a substitute for owner approval in this Day 8 workflow.

## Run

Activate the existing virtual environment in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m py_compile .\campusbites_faq.py .\tools.py .\agents.py .\team.py .\app.py
python .\app.py
```

The app needs the existing `.env` file with `GROQ_API_KEY`. Never upload `.env`.

## Five manual checks from the Day 8 brief

1. Customer asks `Do you deliver?`
   - Sales answers from the FAQ.
   - No owner approval is requested.
2. Customer says `I'm Ravi, 2 dosas for 24 December`.
   - Sales prepares the complete order.
   - Owner says `yes`.
   - Operations appends one row to `data/orders.csv` and prints an invoice.
3. Repeat a complete order and answer `no`.
   - The request is declined.
   - `data/orders.csv` must not gain a row.
4. Enter `Owner: Write a short post about our dosa menu`.
   - Marketing drafts a post.
   - Nothing is published and no order is saved.
5. Open `team.log`.
   - Confirm supervisor and worker decisions are logged.
   - Check that no API key or other secret appears.

Use a copy of the project or back up `data/orders.csv` before manual order tests,
because an approved test order appends a row.

## Before pushing

- Keep `.env` out of Git.
- Keep `team.log` out of Git if it contains customer details.
- Keep `data/chroma_db/` out of Git; it is a generated local vector database.
- Do not delete or replace `data/orders.csv`.
- Keep `graph_day7_backup.py` and `graph_day8_before_changes.py` as local backups.
- `app.py` imports `graph` from `team.py`. The older `graph.py` is not used by
  this Day 8 entry point; leave it untouched unless you intentionally clean up
  old Day 7 files later.
