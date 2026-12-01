# Day 7 – VS Code, Hand-offs and Owner Approval

## Project – CampusBites

CampusBites is an AI-powered campus canteen assistant developed as part of the Drive Ready AI Agents OPC 2026 training program.

## Concepts Learned

- Python project setup in VS Code
- Virtual environments and secret management
- Separation of agent responsibilities
- State-based hand-offs
- Pydantic order validation
- LangGraph checkpointers
- Human-in-the-loop (HITL)
- Interrupt and resume functionality
- Conditional approval workflows

## Implementation

The CampusBites approval workflow consists of four nodes:

1. **Sales & Support:** Extracts customer details and prepares a validated order.
2. **Owner Approval:** Pauses execution and requests a human decision.
3. **Operations:** Saves approved orders into a local CSV file.
4. **Decline:** Rejects the order without saving it.

## Workflow

Customer Request → Sales & Support → Owner Approval

- Approved → Operations → Save Order → Confirmation
- Rejected → Decline → End

## Technologies Used

- Python
- VS Code
- LangChain
- LangGraph
- Groq API
- Pydantic
- Python-dotenv
- CSV

## Testing Scenarios

- Approve a valid order.
- Reject an order without modifying the CSV file.
- Reject an invalid menu item.
- Demonstrate duplicate saving when a side effect occurs before interrupt().
- Verify that saving occurs only after owner approval.

## Preparation for Day 8

### Marketing Agent

Attracts students by preparing promotional messages, food offers and menu recommendations.

### Sales & Support Agent

Answers customer queries, calculates prices and prepares validated order drafts.

### Operations Agent

Records approved orders and manages order fulfilment.

## Security and Limitations

API keys are stored privately in a .env file and excluded from GitHub using .gitignore.

The current implementation uses an in-memory checkpointer and terminal-based owner approval. Checkpoints do not survive application restarts.

## Next Steps

Introduce a supervisor-based multi-agent architecture coordinating Marketing, Sales & Support and Operations.
