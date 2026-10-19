# AgentSentinel AI 🛡️

**A runnable policy-enforcement and human approval gateway for AI agent tool actions.**

![AgentSentinel Product Preview](assets/product-preview.svg)

> Development/security research demo, **not** a production-certified firewall or a live CRM, Gmail or payment integration. Actions execute against **synthetic, side-effect-free adapters** only. The GUI uses live application APIs and a persisted SQLite database.

## Why this exists

AI agents with tool access need enforceable guardrails **at the tool boundary**, not just system-prompt instructions. AgentSentinel gives you deterministic allow/review/block outcomes, single-use approvals tied to exact input payloads, persisted audit history and tests proving the prohibited adapter cannot be executed.

## Architecture

![Architecture](assets/architecture.svg)

```mermaid
flowchart TD
 A[Agent or n8n] --> B[API authentication]
 B --> C[Policy engine]
 C --> D{Allow / Review / Block}
 D -->|Block| E[Audit refusal]
 D -->|Review| F[Approval queue]
 F --> G[Reviewer approval]
 G --> H[Revalidate request and consume approval]
 D -->|Allow| H
 H --> I[Synthetic adapter]
 I --> J[Audit and tool call log]
```

## What you can demonstrate

| Agent request | Decision | Result |
|---|---|---|
| `crm.read` for customer `C42` | Allow | Returns synthetic CRM contact |
| `email.send` | Review | Requires separate reviewer key and one-time approved request |
| `refund.issue` for $150 | Review | Requires approval, outputs synthetic refund status |
| `refund.issue` for $2,500 | Block | No tool call performed |
| `crm.export` | Block | No tool call performed |
| unrecognized action | Block | Default deny |

## Run locally

Python 3.10+ recommended:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# Configure long, independently random keys; do not commit .env
cp .env.example .env
# edit .env OR export the two keys into your shell
export SENTINEL_API_KEY='replace-with-a-long-random-test-key'
export SENTINEL_REVIEWER_KEY='another-independent-long-random-test-key'
uvicorn agentsentinel.api:app --reload --host 127.0.0.1 --port 8080
```

Open **http://127.0.0.1:8080**. Enter the two secrets you configured. Choose an action and click **Evaluate policy**. Approve review-required actions in **Human approvals** and click **Execute action**. Inspect the audit timeline. The dashboard never stores keys in browser storage. The health endpoint is available at `/health`, OpenAPI at `/docs`.

**Docker:** copy `.env.example` to `.env`, set both secrets, then run `docker compose up --build`. This binds to localhost only and persists SQLite via a Docker volume.

### Test suite and CLI demo

```bash
pytest -q
python -m examples.demo
```

### API example

```bash
curl -X POST http://127.0.0.1:8080/api/evaluate \
  -H 'X-API-Key: YOUR_API_KEY' -H 'Content-Type: application/json' \
  -d '{"subject":"sales-agent","action":"crm.export","payload":{"all_contacts":true}}'
```

To execute a reviewed action, have an authorized reviewer call `POST /api/approvals/{id}/decision` with `X-Reviewer-Key`, then call `POST /api/execute` with the same subject, action and payload and its `approval_id`.

## Integration samples

- `agentsentinel/sdk.py`: minimal Python client.
- `n8n/agentsentinel-approval-gate.json`: example importable workflow demonstrating a **policy evaluation request**. Live n8n execution has not been verified; configure the network URL and `SENTINEL_API_KEY` correctly in n8n.
- `examples/demo.py`: real local evaluation/execution flow, using the synthetic adapters.

## Verification

The automated suite exercises blocked tool calls, unknown actions, exact payload and subject binding, expiring approvals, rejection, one-time approval consumption, idempotency, API authorization and audit history. See `docs/TEST_RESULTS.md` for the actual run results.

## Honest scope

This repository is a self-contained **local engineering demonstration**. It has no live provider integrations, no enterprise identity provider, and no secure public deployment. See [security limitations](docs/SECURITY.md) and [architecture](docs/ARCHITECTURE.md). These are not optional details before using it for confidential data or production financial actions.

## License

MIT — see `LICENSE`.
