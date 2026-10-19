# Architecture

```mermaid
flowchart TD
 A[AI agent or n8n] --> B[Authenticated Gateway API]
 B --> C[Deterministic Policy Engine]
 C --> D{Decision}
 D -->|Block| E[Deny and Audit]
 D -->|Review| F[SQLite Approval Queue]
 F --> G[Reviewer Dashboard]
 G --> H[Single-use approval]
 H --> I[Revalidated execution endpoint]
 D -->|Allow| I
 I --> J[Synthetic tool adapters]
 I --> K[SQLite tool calls and audit]
```

The client cannot send a trusted policy decision to `/api/execute`; the backend revalidates each action and the exact approval payload. The proof-of-concept adapters cannot send real messages, refunds or CRM mutations.
