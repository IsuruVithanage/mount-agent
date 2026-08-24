import http.server
import json
import os

PORT = 8000

# Names the platform injects for a "Platform-hosted" agent's LLM configuration
# (Configure -> + Add LLM Configuration -> Step 3: Set Environment Variable
# Names). These are the auto-generated defaults for the "openai" provider
# template. If you renamed them in the console, update the two lines below
# to match.
LLM_URL_VAR = "OPENAI_URL"
LLM_API_KEY_VAR = "OPENAI_API_KEY"

# A real model name is REQUIRED. The gateway proxies straight through to the
# upstream provider (here https://api.openai.com/v1), so the model parameter is
# forwarded verbatim and the upstream decides. The doc's example cURL in
# guides/configure-agent-llm-configuration.mdx passes "model": "" — that is
# rejected upstream with:
#   400 - you must provide a model parameter
# Override with the LLM_MODEL env var to use a different model.
MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")


def call_llm(message: str) -> str:
    url = os.environ.get(LLM_URL_VAR)
    api_key = os.environ.get(LLM_API_KEY_VAR)

    if not url or not api_key:
        return (
            f"No LLM provider is bound to this agent yet (missing {LLM_URL_VAR} / "
            f"{LLM_API_KEY_VAR}). In the console: Agent -> Configure -> "
            f"+ Add LLM Configuration, select a provider, and save."
        )

    # Per guides/configure-agent-llm-configuration.mdx: the gateway authenticates
    # via a custom "API-Key" header, not the OpenAI SDK's default Authorization
    # Bearer header — clear it explicitly.
    #
    # NOTE: the doc's snippet passes api_key="" here. That fails at runtime on
    # current openai SDK versions (verified on 3.3.1) with "Missing credentials.
    # Please pass an `api_key` ...", because the SDK rejects a falsy api_key
    # before any request leaves the process. A non-empty placeholder is required.
    # Its value is never sent: default_headers below blanks the Authorization
    # header the SDK would otherwise build from it.
    from openai import OpenAI

    client = OpenAI(
        base_url=url,
        api_key="unused-gateway-auth-uses-api-key-header",
        default_headers={"API-Key": api_key, "Authorization": ""},
    )

    completion = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": message}],
    )
    return completion.choices[0].message.content


class ChatHandler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/chat":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        message = body.get("message", "")

        try:
            reply = call_llm(message)
        except Exception as exc:  # surface the failure in the chat reply for easy debugging
            reply = f"LLM call failed: {exc}"

        payload = json.dumps({"response": reply}).encode()

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    http.server.HTTPServer(("0.0.0.0", PORT), ChatHandler).serve_forever()
