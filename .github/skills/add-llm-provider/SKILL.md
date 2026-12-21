---
name: add-llm-provider
description: Step-by-step workflow to add and test a new LLM provider in AgentBench.
---

# Add a New LLM Provider

Follow this workflow when integrating a new model provider into `backend/app/providers/`.

## 1. Implement the Provider
1. Create `backend/app/providers/<name>_provider.py` subclassing `BaseModelProvider` from `backend/app/providers/base.py`.
2. Implement the required async generation/chat methods, returning standardized `LLMResponse` / token usage metadata.
3. Handle timeouts, rate limits, and API errors cleanly without leaking credentials in logs.

## 2. Register & Configure
1. Register the new provider in `backend/app/providers/factory.py`.
2. Add any required API key / base URL settings to `backend/app/config/settings.py`.
3. Document the new environment variables in `.env.example` (with placeholder values only).
4. If the provider uses a sensitive API key, ensure its env var name is stripped in `backend/app/sandbox/local_sandbox.py`.

## 3. Test & Verify
1. Add unit tests (with mocked HTTP/SDK responses) in `backend/tests/unit/test_providers.py`.
2. Run `pytest backend/tests` and `ruff check backend/ agentbench.py`.
