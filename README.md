# AgentSentinel AI

Policy enforcement and approval gateway for AI agent tool calls.

## Business problem

Teams need to decide whether an agent may act, who can approve an outbound action, and what decision was recorded.

## Intended users

AI platform engineers, integration engineers and security reviewers.

## Implemented capabilities

FastAPI evaluation and execution endpoints, shared caller and reviewer keys, request-bound approvals, SQLite audit events, a Python SDK, and synthetic CRM, refund and email adapters.

## System architecture

```mermaid
flowchart LR
    Caller[Agent or Python SDK] --> API[FastAPI]
    API --> Policy[Tool policy]
    Policy --> DB[(SQLite approvals and audit)]
    Reviewer[Reviewer] --> API
    Policy --> Adapter[Synthetic adapter]
```

## Technology stack

Python, FastAPI, Pydantic, SQLite, HTTPX, Docker and pytest.

## Repository structure

[`AgentSentinel-AI/`](AgentSentinel-AI/) is the canonical project. It contains the server, SDK, tests, dashboard, Docker configuration and [design notes](AgentSentinel-AI/docs/ARCHITECTURE.md).

## Quick start

From a fresh clone, activate a Python virtual environment before installing dependencies. The terminal examples below use separate shell commands from the same start directory unless the snippet changes directory.

```bash
cd AgentSentinel-AI
python -m pip install -r requirements.txt
```

## Reproducible demonstration

Run from the project directory containing the installed source. For the repositories with a nested app, follow the working directory shown in the command.

```bash
SENTINEL_DB="$(mktemp)" python -m examples.demo
```

### Example input and output

The demo uses a separate temporary database. It evaluates a CRM read, a bulk export, an email and an oversized refund. The read executes against the synthetic adapter, the email requires approval, and bulk export and oversized refund are blocked. The terminal output includes audit-event count.

## Testing

Install pytest if your project requirements did not already install it.

```bash
python -m pytest -q
```

## Security and privacy

Set separate SENTINEL_API_KEY and SENTINEL_REVIEWER_KEY values in the process environment for API access. Keep the SQLite audit store local. Shared keys provide role separation, and the caller-supplied subject is an application label. See [security notes](AgentSentinel-AI/docs/SECURITY.md).

## Deployment boundaries

With the keys exported, run `uvicorn agentsentinel.api:app --host 127.0.0.1 --port 8080`. The nested Compose file is configured for loopback and takes variables from its .env file.

## Known limitations

Adapters simulate effects. Audit records are local SQLite rows. The demo uses a single-gateway trust model.

## Roadmap

Add authenticated caller identity, tighter request limits and external audit export before evaluating broader deployment.

## License

[MIT](AgentSentinel-AI/LICENSE).
