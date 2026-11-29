# Day 4 — Tools, Structured Output and Google Sheets

**DriveReady OPC 2026 | CampusBites | Roll number: 24P31A0557**

CampusBites is a fictional vegetarian campus canteen assistant. Day 4 extends the Day 3 agent with callable tools, validated order records and a Google Sheets test-order workflow. No real orders are placed.

## Learning outcomes

1. Why agents need tools for exact work and external actions.
2. Function calling: model selects a tool and arguments, Python executes it, and the result is returned to the model.
3. LangChain `@tool`, meaningful names, type hints and docstrings.
4. `create_agent`, tool calls and message traces.
5. Rate limits, bounded model retries and graceful exception handling.
6. Structured output with Pydantic (`BaseModel`, `Field`, `Literal`, `with_structured_output`).
7. Google authentication, `gspread`, worksheet headers and `append_row`.
8. End-to-end order preview, validation, confirmation and saving.

**Learner-reported quiz result: 16/16 across eight topics.**

## Architecture

```text
Customer message -> LangChain agent (Groq LLM + system prompt + history)
                         |-> get_price -> normalized MENU -> exact price
                         |-> check_availability -> menu membership
                         |-> is_open -> general opening hours
                         |-> log_order -> Pydantic Order -> pending preview
Customer types CONFIRM -> Python confirms exact preview -> Google Sheets
                                         |-> save result returned to customer
```

The standalone script separates the preview tool from the actual write so confirmation is handled by Python rather than another model decision. This is a small refactoring of the final Colab implementation, not a claim that the script itself has been live-tested. The `log_order` tool stages the record; `confirm_order()` validates the worksheet schema and writes the exact staged record only after explicit confirmation through `chat()`.

## Menu and business facts

| Item | Price (INR) |
|---|---:|
| Idli | 20 |
| Dosa | 35 |
| Upma | 25 |
| Poori | 40 |
| Veg fried rice | 60 |
| Tea | 10 |
| Coffee | 15 |

General hours: 8 AM to 5 PM. Vegetarian only; campus pickup; bulk orders need two hours' notice. Day-specific hours, live stock, hostel delivery, discounts and kitchen capacity are not confirmed.

## Official assignments and observed Colab results

### 1. Convert Python functions into tools

Implemented `get_price`, `check_availability`, `is_open` and `log_order` with clear docstrings and type hints. Menu membership is not the same as live stock availability.

### 2. Pydantic extraction on five messy messages

| Name | Item | Qty | Pickup date (text) | Total (INR) | Result |
|---|---|---:|---|---:|---|
| Ravi | dosa | 3 | 24th Dec | 105 | Pass |
| Priya | idli | 5 | 25 Dec | 100 | Pass |
| Arjun | coffee | 2 | tomorrow | 30 | Pass |
| Sravani | poori | 4 | Monday | 160 | Pass |
| Kiran | veg fried rice | 2 | Friday | 120 | Pass |

Observed: 5/5 correct on these five messages. This is a small test set, not a general accuracy guarantee. Pydantic validates types and allowed values; it does not independently verify the truth of extracted facts or calendar dates.

### 3. Google Sheets and log_order

A test spreadsheet was connected and a successful save was reported in the final Colab output:

```text
Test order saved successfully: 3 x idli for Priya, pickup on 25 Dec. Total: Rs 60.
Records before: 0
Records after: 1
New rows added: 1
{'name': 'Priya', 'item': 'idli', 'qty': 3, 'date': '25 Dec', 'total': 60}
```

Before the fixes, unsupported shawarma, missing date and zero quantity each added zero rows and had no pending order. The missing-date response nevertheless incorrectly rejected the plural `dosas`, so the storage-safety checks passed 3/3 but acceptable responses were 2/3 in that run. Final regression cells were reported completed by the learner, but their outputs were not supplied for review.

### 4. Vague tool description experiment

Same question: `How much do four dosas cost?`

| Condition | Selected tool | Observed answer |
|---|---|---|
| Clear tool name/description | get_price(item='dosa', qty=4) | Rs 140 (correct) |
| Vague name `tool1`, docstring `Does stuff.` | No call recorded | Pricing information unavailable (failed) |

This single comparison illustrates why descriptive tool names and docstrings matter. It does not prove that a vaguely described tool always fails. The normal tool was restored afterward.

### 5. Inspect the trace and count calls

Question: `What are your opening hours? And how much do three dosas cost?`

Initial trace: four AI messages and three tool messages. `is_open` succeeded, but `get_price` and `check_availability` received `dosas`, which was not an exact key in MENU. The initial final answer gave the correct hours but incorrectly rejected dosa.

After normalization and prompt correction: `is_open`, `check_availability(item='dosa')`, `get_price(item='dosa', qty=3)`; final answer correctly included 8 AM–5 PM and Rs 105. The corrected trace again contained four AI messages and three tool messages. Counts represent messages visible in the trace, not hidden API retry attempts.

## Debugging improvements

- Restored missing runtime imports and definitions after Colab interruptions.
- Normalized known plural menu names with an explicit alias map instead of accepting unknown items.
- Validated order fields again before staging a record.
- Used deterministic Python confirmation and retained the exact preview.
- Fixed mismatched worksheet headers; the standalone script checks the header instead of silently overwriting it.
- Avoided automatic retries of ambiguous writes, which could add duplicate records.

## Files

- `task.py` — standalone training agent and assignment demos.
- `requirements.txt` — Python dependencies.
- `tests.csv` — Day 3 keyword tests extended with Day 4 questions.
- `test_task.py` — local unit tests with a fake worksheet.
- `campusbites_facts.txt` — 20 separate business facts for Day 5 RAG.
- Add your own executed `Tools_Structured_Output_Google_Sheets.ipynb` to the same folder. The actual Day 4 notebook is not included in this package because its file was not provided.

## Run in Google Colab

Upload `task.py` to the Colab runtime (or use your existing notebook). This is a standalone version; it is not necessary to replace your working notebook.

```python
%pip install -q langchain langchain-groq groq pydantic gspread google-auth
```

```python
import os
from google.colab import userdata, auth
os.environ['GROQ_API_KEY'] = userdata.get('GROQ_API_KEY')
auth.authenticate_user()
import task

# Use the ID from your existing dedicated test sheet URL:
# https://docs.google.com/spreadsheets/d/<SHEET_ID>/edit
task.initialize(sheet_id='YOUR_TEST_SHEET_ID')
# Only if you need a NEW test spreadsheet, use instead:
# task.initialize(create_sheet=True)

print(task.chat("I'm Priya. I want 3 idlis for 25 Dec."))
# Review the exact pending preview before executing the next line.
# Only confirm if intentionally adding a test record; do not repeat an existing test.
# print(task.chat('CONFIRM'))
```

Optional demonstrations: `task.extraction_demo()`, `task.tool_description_experiment()`, `task.trace_demo()`.

## Run locally (VS Code / PowerShell)

```powershell
python -m pip install -r requirements.txt
python -m unittest -v test_task
```

For live usage, configure a Groq API key as the environment variable `GROQ_API_KEY`, and provide Google Application Default Credentials or an authorized service-account credentials file (share the dedicated test spreadsheet with the service-account email). Then run:

```powershell
python task.py --sheet-id YOUR_TEST_SHEET_ID --credentials PATH_TO_PRIVATE_CREDENTIALS_JSON
```

Add `--demos` to run the extraction, description experiment and trace demonstration before the interactive chat. Never commit API keys, service-account JSON, `.env`, or personal order records. Keep your test sheet private.

## Verification scope

- Colab outputs supplied by the learner: five successful extractions, one confirmed test-sheet write, clear/vague experiment, initial and corrected traces.
- Standalone submission: syntax compilation successful and **14/14 local unit tests passed** using an in-memory fake sheet; no live LangChain/Groq or Google Sheets API calls were performed on this version.
- `tests.csv` is a question/keyword test plan, not a file of verified test results. Run each question with a fresh conversation. For `CONFIRM`, reset the session first; for invalid and incomplete orders also check that no rows were added and no preview was staged. Check response meaning manually, not just keywords (the earlier plural bug passed the no-write check).
- No final live regression score is claimed because the outputs were not shared.

## Limitations and next steps

This is a single-user learning prototype with in-memory conversation state. Pydantic checks structure but cannot guarantee that an LLM never invents details. Customers must review the exact preview. Date strings are not calendar-validated; real-time stock, bulk notice enforcement, capacity planning, durable idempotency and multi-user concurrency are not implemented. A production system would need persistent session isolation, authorization, order IDs, durable transactions and stronger policy enforcement.

Day 5 preparation: `campusbites_facts.txt` contains 20 facts derived from the fictional project configuration and known limitations, one per line, for memory and retrieval-augmented generation (RAG).

Training reference: Day 4 — *Tools, structured output and Google Sheets*, Ai Agents Workshop. The bakery example is adapted to CampusBites.
