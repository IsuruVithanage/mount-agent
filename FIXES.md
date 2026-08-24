# Fixes applied vs. the upstream sample

This branch is a copy of `samples/it-helpdesk-agent` from
[wso2/agent-manager](https://github.com/wso2/agent-manager) (rc1), with the
issues below fixed. Recorded here so each change can be reviewed on its own and
pushed back upstream if the team agrees.

## 1. README's own step order crashes the agent — **functional bug**

**Severity: high.** Section 5 ("LLM Providers & Guardrails") told you to set
`USE_LLM_PROVIDER=true` and deploy as **Step 1**, then create and attach the LLM
provider in Steps 2–3, then rename its env vars in Step 5.

`config.py` validates at import time (`CONFIG = Config.from_env()` at
`app.py` module level). With the flag on and `LLM_PROVIDER_URL` not yet present,
startup raises before the server binds:

```
RuntimeError: USE_LLM_PROVIDER is true but LLM_PROVIDER_URL is not set
```

Reproduced locally:

```bash
USE_LLM_PROVIDER=true OPENAI_API_KEY=sk-dummy python3 -c "from config import Config; Config.from_env()"
# RuntimeError: USE_LLM_PROVIDER is true but LLM_PROVIDER_URL is not set
```

So anyone following the README in order gets a `CrashLoopBackOff` at Step 1 and
stays broken until Step 5 — while the README says "wait for the deployment to
complete", which never healthily happens.

**Fix:** resequenced the section so the provider is created, attached, and its
variables renamed *before* the flag is flipped, and added an explicit warning
about why the order matters. The fail-fast validation in `config.py` was left
as-is — startup validation is correct per the repo's own engineering rules; it
was the documented order that was wrong.

## 2. Silent no-guardrail fallback when the rename is missed — **documentation gap**

The platform injects `OPENAI_URL` / `OPENAI_API_KEY` by default for an OpenAI
template, but this agent reads `LLM_PROVIDER_URL` / `LLM_PROVIDER_KEY`. The
README mentioned the rename but buried it and named the fields imprecisely.

The failure mode is quiet and misleading: because the agent *also* accepts a
plain `OPENAI_API_KEY` for its direct-to-OpenAI path, leaving the default name
keeps it running happily on the direct path with **no guardrails applied** —
i.e. the demo appears to work while demonstrating the opposite of its point.

**Fix:** described the panel and field labels as they actually appear, and called
out the silent-fallback consequence.

## 3. Hardcoded model — **robustness**

`MODEL = "gpt-4o-mini"` was a module constant with no override. The gateway
proxies the model parameter straight through to the upstream provider, so the
right model varies per provider/deployment.

**Fix:** `MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")` — same default,
now overridable per deployment.

## 4. Stale docstring in `agent.py` — **correctness of docs**

The module docstring documented a flag that does not exist:

```
When ``LLM_PROVIDER=agent-manager``, requests are routed through ...
```

The actual flag, in `config.py`, is `USE_LLM_PROVIDER=true`.

**Fix:** docstring corrected to match the code.

## 5. "Locked" dependencies that were not locked — **build reproducibility**

`requirements.txt` was commented "Versions locked from a clean install of the
LangChain 1.x ecosystem", but the four LangChain packages used bare `>=`
constraints. The platform rebuilds from source on every deploy, so a future
major release would be pulled in on an ordinary redeploy of unchanged code —
precisely what the neighbouring `wrapt==1.17.3` pin exists to prevent (a major
bump there already broke AM's auto-instrumentation).

**Fix:** added major-version upper bounds (`<2` / `<1`) so the stated intent
matches the actual constraints. The pinned `fastapi` / `uvicorn` / `pydantic` /
`wrapt` lines were already exact and are unchanged.

## Not changed

- `clients/_data.py` resolves data paths from `__file__`, so it is
  CWD-independent and correct under `python main.py`. Verified, left alone.
- `api_key="not-used"` in `agent.py` is **correct as written** and was kept.
  Worth noting: this sample gets right what the rc1 docs get wrong — the
  Integration Guide snippet in
  `guides/configure-agent-llm-configuration.mdx` and in the console panel uses
  `api_key=""`, which current OpenAI SDKs reject outright with "Missing
  credentials". This sample's non-empty placeholder is the working pattern, and
  is good evidence that the doc snippet is the thing that needs fixing.

## Verification

```
Config.from_env() with flag+vars set      -> OK (use_llm_provider=True)
Config.from_env() default direct mode     -> OK (use_llm_provider=False)
LLM_MODEL override wiring                 -> present
python -m compileall .                    -> all modules compile
```
