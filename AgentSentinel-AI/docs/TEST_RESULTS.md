# Local verification — 19 October 2026

Executed in the repository root:

```text
$ python -m pytest -q
..............                                                           [100%]
14 passed in 1.04s
```

Tests exercise allow/deny paths, unknown actions, API authentication, separate reviewer authentication, approval expiry and rejection, single-use exact-input binding, request idempotency, persistence of audit events, and protection against calling a blocked synthetic tool. **No browser test or real n8n instance test was run.** Synthetic adapters do not contact third-party providers.
