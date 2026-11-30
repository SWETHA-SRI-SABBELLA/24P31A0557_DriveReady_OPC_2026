# Day 6 – Workflows, Planning and LangGraph

## Project: CampusBites Multi-Agent Assistant

CampusBites is a fictional campus canteen assistant developed using LangGraph, LangChain, Groq and ChromaDB.

## Concepts Learned

- Workflows vs AI agents
- Chain-of-Thought, ReAct and Plan-and-Execute
- Intent classification
- LangGraph state management
- Nodes and edges
- Conditional routing
- Graph visualisation and streaming
- Specialised agents inside workflows

## Implementation

The workflow classifies customer messages into three categories:

- **FAQ:** Answers questions using pricing tools and RAG.
- **Order:** Collects customer details and generates validated order previews.
- **Other:** Handles greetings and unrelated questions.

## Technologies Used

- Python
- LangChain
- LangGraph
- Groq LLM
- ChromaDB
- Pydantic
- Google Colab

## Test Results

| Metric | Result |
|---|---|
| Total tests | 10 |
| Passed | 10 |
| Failed | 0 |
| Errors | 0 |
| Routing test pass rate | 100% |

All ten generated responses were also manually reviewed for consistency with CampusBites business facts.

## Safety and Limitations

The workflow generates order previews without automatically saving orders. Unknown business policies are referred to the canteen manager.

The workflow currently handles each customer message independently without persistent conversation memory.

## Next Steps

Implement conversation memory, LangGraph checkpointers, interrupts and human-in-the-loop approval on Day 7.
