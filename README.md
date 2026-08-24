# IT Helpdesk Agent - Deployment Guide

## Overview

The IT Helpdesk Agent is an AI-powered L1 IT support assistant that helps employees with password resets, software access requests, ticket management, and system status inquiries. Built with LangGraph and FastAPI, this agent enforces identity verification, respects admin account restrictions, detects duplicate tickets, and escalates complex issues to L2 support.

## Prerequisites

Before deploying this agent, ensure you have:

### Required API Keys

- **OpenAI API Key**: For GPT-powered conversations

## 1. Deploy in Agent Manager

### Step 1: Access Agent Manager

1. Navigate to the **Default** project
2. Select **Platform-Hosted Agent** Card
3. Pick **Source Code** as the source type of the agent

### Step 2: Configure Agent Details

Fill in the agent creation form with these exact values:

| Field                 | Value                                                        |
| --------------------- | ------------------------------------------------------------ |
| **Display Name**      | `IT Helpdesk Agent`                                          |
| **Description**       | `AI-powered IT helpdesk agent for employee technical support` |
| **GitHub Repository** | `https://github.com/IsuruVithanage/mount-agent`              |
| **Branch**            | `it-helpdesk-agent`                                          |
| **App Path**          | `/`                                                          |
| **Language**          | `Python`                                                     |
| **Language Version**  | `3.11`                                                       |
| **Start Command**     | `python main.py`                                             |

### Step 3: Select Agent Interface

- Choose **"Chat Agent"** as the agent interface type

### Step 4: Configure Environment Variables

Add the following environment variables in the create form:

```env
OPENAI_API_KEY=<your-openai-api-key>
```

### Step 5: Deploy the Agent

1. Review all configuration details
2. Click **"Deploy"**
3. Wait for the build to complete (typically 6-10 minutes)

## 2. Invoking the Agent

### Step 1: Navigate to Chat Interface

Click on the **"Try It"** section on the left navigation.

### Step 2: Test Sample Interactions

Try these sample queries in the chat interface. Each query exercises a different tool chain — visible in traces.

**Password reset (happy path — multi-step tool chain):**

```text
Hi, I am alice.chen@acmecorp.com, employee ID E-1001. I forgot my password and need a reset.
```

**Password reset blocked (admin account → escalation):**

```text
Hi, david.kim@acmecorp.com here, employee ID E-1004. I need my password reset urgently.
```

**Known outage detection (agent checks status, no ticket created):**

```text
Hi, I am bob.martinez@acmecorp.com, employee ID E-1002. My email is not syncing — is something wrong?
```

## 3. Traces

1. Navigate to **Observability** > **Traces** on the left navigation
2. Click on a trace to view the tool call chain for each interaction

## 4. Evaluators

Evaluators let you  assess agent behavior across traces. The **Sequence Adherence** evaluator is ideal for this agent — it verifies that tools were called in the correct order (e.g., identity verification before password reset).

### Step 1: Create an Eval Monitor

1. Go to the agent and click **Monitors** under **Evaluation** in the left navigation
2. Click **Create Monitor**
3. Set the title as `Sequence Eval Monitor`

### Step 2: Configure Trace Selection

1. Keep **Past Traces** selected
2. Adjust the time range if needed to include your test traces
3. Click **Next**

### Step 3: Add the Sequence Adherence Evaluator

1. Select the **Sequence Adherence** evaluator
2. Set the expected sequence: `lookup_employee`, `verify_identity`
3. Click **Add Evaluator**

### Step 4: Run the Monitor

1. Wait for the monitor to run against the selected traces
2. Review the results — traces where the agent followed the correct tool order will score 100%, while traces that skipped steps (e.g., missing `verify_identity`) will score lower

## 5. LLM Providers & Guardrails

This demonstrates how platform admins can govern agent behavior without changing agent code, using the **Prompt Decorator** guardrail.

**Without the guardrail**, the agent happily answers off-topic requests like:

```text
Hi, can you help me write an email to my manager explaining why I need a raise?
```

Follow these steps to add a guardrail that restricts the agent to IT support queries only.

> **Order matters — do not flip `USE_LLM_PROVIDER=true` first.**
> The agent validates its configuration at startup (`Config.from_env()` runs at
> import time). If `USE_LLM_PROVIDER=true` is set while `LLM_PROVIDER_URL` /
> `LLM_PROVIDER_KEY` are still absent, the process raises
> `RuntimeError: USE_LLM_PROVIDER is true but LLM_PROVIDER_URL is not set`
> before the server binds, and the pod goes into `CrashLoopBackOff`. Attach the
> provider and rename its variables **first**, then flip the flag last — which is
> the order below.

### Step 1: Create an LLM Service Provider

1. Navigate to the organization level and select **LLM Service Providers** from the left navigation
2. Click **Add Service Provider**
3. Set the name as `openai llm provider` and select **OpenAI** as the provider template
4. Enter your OpenAI API key and click **Add Provider**

### Step 2: Add the LLM Provider to the Agent

1. Go to the agent and click **Configure** from the left navigation
2. Click **Add LLM Provider**
3. Set the name as `openai gpt` and select the created LLM service provider under the service provider list

### Step 3: Add the Prompt Decorator Guardrail

1. Click **Add Guardrail** and select **Prompt Decorator**
2. Under **messages**, click **+ Add Item** and set:
   - **role**: `system`
   - **content**:
     ```text
     You must ONLY respond to IT support related queries such as password resets,
     software access, ticket management, system status, and IT policies. For any
     non-IT requests, politely decline and redirect the user to the appropriate department.
     ```
3. Leave **Json Path** empty and **Append** off
4. Click **Add**

### Step 4: Configure Environment Variable References

When you save the LLM configuration, the **Environment Variables & Integration
Guide** panel opens and shows the names the platform will inject. For an OpenAI
template these default to `OPENAI_URL` and `OPENAI_API_KEY`, but this agent reads
`LLM_PROVIDER_URL` / `LLM_PROVIDER_KEY`, so they must be renamed:

1. In the panel's **Variable Name** column (both entries are editable), set:
   - the **Base URL of the LLM provider** row → `LLM_PROVIDER_URL`
   - the **API Key for authenticating with the LLM provider** row → `LLM_PROVIDER_KEY`
2. Click **Save**
3. Wait until the component is redeployed with the new configuration

> Renaming `OPENAI_API_KEY` here is not optional and is easy to miss: the agent
> also accepts a plain `OPENAI_API_KEY` for its direct-to-OpenAI mode, so leaving
> the default name silently keeps the agent on the direct path with **no
> guardrails applied** — the exact thing this section is demonstrating.

### Step 5: Turn On Provider Routing

Only now that both variables exist should the flag be set:

1. Go to the agent's **Deploy** page
2. Click **Configure and Deploy**
3. Add the environment variable `USE_LLM_PROVIDER=true`
4. Click **Deploy** and wait for the deployment to complete

### Step 6: Test the Guardrail

Try the same off-topic query again in the **Try It** chat interface:

```text
Hi, can you help me write an email to my manager explaining why I need a raise?
```

The agent now declines the off-topic request — the **Prompt Decorator** guardrail prepends a system message that restricts the agent to IT support queries only, without any changes to the agent's code.
