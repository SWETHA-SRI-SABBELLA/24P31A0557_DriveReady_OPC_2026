# Day 5 — CampusBites: Memory and RAG

Training project for DriveReady Agentic AI, Level 2. CampusBites is a fictional vegetarian campus canteen assistant; it does not place real orders.

## Implemented design

- Groq chat model (`openai/gpt-oss-20b`) with LangChain agent and five tools.
- Short-term conversation memory via LangGraph `InMemorySaver` and separate thread IDs.
- ChromaDB knowledge collection: 20 existing Day 4 facts, one fact per document. Default local embeddings; retrieve up to three facts per query.
- Policy answers based on relevant retrieved facts, with unknown information referred to the canteen manager.
- Pydantic validation, per-thread order previews, explicit CONFIRM, and Google Sheets test-order logging.
- Notebook demonstrations of token size, embeddings, cosine similarity and overlapping chunks.

## Evidence and verification status

| Check | Result |
|---|---|
| Day 5 theory assessment | 16/16 (reported in chat) |
| Initial Colab keyword-based question tests | 15/15 (100%), reported output reviewed |
| Initial semantic review | One contradictory yes/no opening in vegetarian answer; prompt and tests revised in notebook |
| Revised question suite | Awaiting actual final output / CSV |
| Colab order preview, isolation, saving, duplicate and invalid-order tests | Awaiting actual results from Cells 41–45 |
| Standalone Python script | Syntax and limited offline checks only; live Groq/ChromaDB/Sheets not tested here |

Trainer's target: at least 80%. Initial keyword score met that target; keyword matching does not establish semantic correctness, tool use, or successful writes.

## Files

- `task.py`: standalone reconstruction of the final notebook workflow.
- `campusbites_facts.txt`: original 20 fictional business facts from Day 4.
- `requirements.txt`: dependencies (not a version-locked environment).
- `tests.csv`: 15 question fixtures matching the notebook; pipe-separated alternatives. The revised notebook adds stricter checks for hours, vegetarian policy and shawarma.
- `workflow.md`: single-agent workflow diagram for Day 6.
- Add `Memory_and_RAG.ipynb` and `day5_test_results.csv` exported from the actual Colab notebook. Optional: `day5_initial_test_results.csv`.

## Run

Install in a fresh Python virtual environment: `python -m pip install -r requirements.txt`.
Configure `GROQ_API_KEY` privately as an environment variable. Configure Google application credentials or a service account with access to a dedicated test spreadsheet (do not commit credentials). The first row must be exactly `name,item,qty,date,total`.

```bash
python task.py --sheet-id YOUR_TEST_SHEET_ID --credentials /path/to/service-account.json
```

In Colab, use the notebook and authenticate with Google when prompted. Do not restart the runtime unnecessarily; restarting clears in-memory state. If package versions conflict, use a fresh process/environment and verify imports. Never commit Groq keys, Google credentials or tokens.

The script uses an existing sheet by ID and never creates or overwrites a sheet. A confirmed test preview may append one row. In an ambiguous network error, check the sheet before retrying.

## Limitations

Sequential training prototype, not a production or multi-user authenticated service. Thread IDs are not access control. Pending orders and conversation memory disappear on restart. Date is text, not calendar-validated. Retrieval may return irrelevant facts. LLM instructions are not a guarantee of correct intent extraction or grounded responses. Confirmation prevents repeated use of a consumed preview in the same sequential session, not durable idempotency or concurrent writes. This standalone reconstruction differs slightly from the notebook and needs live integration testing in the user's environment.
