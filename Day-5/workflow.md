# CampusBites workflow (before Day 6)

```mermaid
flowchart TD
    A[Customer message + thread ID] --> B{Explicit CONFIRM?}
    B -->|Yes| C{Pending preview for this thread?}
    C -->|No| D[No pending order]
    C -->|Yes| E[Check sheet headers and consume preview]
    E --> F[Append exact test order to Google Sheets]
    F --> G[Report save result]
    B -->|No| H[Clear stale preview and load thread history]
    H --> I[Single LLM agent]
    I --> J[Price / menu / hours tools]
    I --> K[search_faq: retrieve from ChromaDB]
    I --> L[log_order: validate complete order]
    J --> M[Generate grounded answer]
    K --> M
    L --> N{Valid preview?}
    N -->|Yes| O[Show preview and wait for CONFIRM]
    N -->|No| P[Ask for missing or corrected details]
    M --> Q[Return response]
```

Conversation state: InMemorySaver + thread_id. Pending previews: dictionary keyed by thread ID. Both are temporary, not authentication or durable storage. The test sheet stores confirmed fictional records only. Unknown policies are referred to the canteen manager. The figure illustrates the intended flow, including separate confirmation; tool selection depends on the model.
