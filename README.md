# mount-agent (llm-agent branch)

A minimal WSO2 Agent Manager Chat Agent that calls an org-level LLM Service
Provider, wired up exactly the way
[Configure LLM Providers for an Agent](https://wso2.github.io/agent-manager/docs/v1.0.0-rc1/guides/configure-agent-llm-configuration/)
describes for a Platform-hosted agent.

Exposes the standard Chat Agent interface (`POST /chat` on port 8000):
request `{"message": "...", "session_id": "...", "context": {}}`, response
`{"response": "..."}`. No config needed to build/deploy — the LLM binding is
attached afterwards, from the console, without a rebuild.

## Deploy

1. Add Agent → Platform-Hosted Agent → Source Code
2. Repository: `https://github.com/IsuruVithanage/mount-agent.git`, branch **`llm-agent`**, path `/`
3. Build type: Python, start command `python main.py`, language version 3.11
4. Agent Type: Chat Agent
5. Deploy. At this point it deploys and runs fine — `/chat` just replies that no provider is bound yet.

## Connect an LLM provider

Follow [Register an LLM Service Provider](https://wso2.github.io/agent-manager/docs/v1.0.0-rc1/guides/register-llm-service-provider/)
first if you don't have one registered at the org level yet, then on this agent:

1. Open the agent → **Configure** in the left sidebar.
2. **+ Add LLM Configuration** → **Select a Service Provider** → pick your provider → **Save**.
3. The **Environment Variables & Integration Guide** panel opens automatically, showing the two
   variable names the platform will inject (defaults to `OPENAI_URL` / `OPENAI_API_KEY` for an
   OpenAI-template provider — that's what `main.py` reads out of the box).
   - If you rename them here, update `LLM_URL_VAR` / `LLM_API_KEY_VAR` at the top of `main.py`
     to match, and push a new commit.
4. No rebuild needed — per the docs, a deployed agent gets the config injected into the running
   pod automatically.
5. Chat with the agent. If the response starts with "No LLM provider is bound to this agent yet",
   the env var names in `main.py` don't match what step 3 shows — that's the mismatch to fix.

## Notes

- Auth follows the doc's documented convention exactly: the OpenAI SDK's default
  `Authorization: Bearer ...` header is cleared and replaced with a custom `API-Key` header —
  see `call_llm()` in `main.py`.
- `LLM_MODEL` (optional env var) overrides the model name sent in the chat-completion request;
  the docs' own example passes an empty model string, since routing is decided by the provider
  configuration on the platform side, not by the agent.
