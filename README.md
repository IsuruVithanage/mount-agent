# mount-agent

Minimal WSO2 Agent Manager sample agent — used to reproduce the file-mount
size-limit documentation bug in the v1.0.0-rc1 Quick Start.

Exposes the standard Chat Agent interface (`POST /chat` on port 8000), no
external dependencies.

## Deploy as a Platform-Hosted Agent

1. Add Agent → Platform-Hosted Agent → Source Code
2. Repository: `https://github.com/IsuruVithanage/mount-agent.git`, branch `main`, path `/`
3. Build type: Python, start command `python main.py`, language version 3.11
4. Agent Type: Chat Agent
5. Step 8, Mount Files — this is what's under test, see the parent folder's `RESULTS.md`
