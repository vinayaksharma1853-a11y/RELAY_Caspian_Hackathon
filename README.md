# RELAY — AI Emergency Escalation Agent

> **Think once. Reach everyone who matters.**

RELAY is an AI-powered operational incident agent built for the **Caspian AI Agent Hackathon**.

It solves a simple problem:

> An AI agent can detect an emergency, but an emergency is useless if the agent cannot reach the humans who need to act.

RELAY analyzes an incident, assigns severity, creates an incident ID, chooses a communication plan, tracks acknowledgement/resolution, and operates through **one Caspian handler across multiple communication channels**.

## Why this fits the hackathon

Caspian's core value is one agent identity across communication channels. RELAY turns that capability into a decision-making feature:

```text
                 INCIDENT
                     |
                     v
              +--------------+
              |  RELAY AGENT |
              |--------------|
              | Understand   |
              | Prioritize   |
              | Route        |
              | Escalate     |
              +------+-------+
                     |
          +----------+----------+
          |          |          |
       Telegram   Discord     Email
          NOW       TEAM      RECORD
```

The current prototype actively runs on Telegram + Discord through a single `@client.on_message` handler. The AI produces a communication plan that can be extended to proactive outbound dispatch when channel targets are configured.

## Features

- AI incident classification: CRITICAL / HIGH / MEDIUM / LOW / INFO
- Communication planning by severity
- Persistent incident IDs
- `/status`, `/ack`, `/resolve`, `/help`
- Shared local incident state
- One Caspian handler for Telegram + Discord
- OpenAI-backed reasoning with a deterministic fallback if no API key is available
- Hackathon-friendly terminal logs and demo flow

## Quick start

### 1. Create the project

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Caspian's official SDK documentation currently uses `pip install caspian-sdk`; its official Telegram and Discord starter templates use `connect_telegram()` / `connect_discord()` and one `on_message` handler.

### 2. Initialize Caspian

Install the CLI if necessary:

```bash
pipx install caspian-cli
```

Then:

```bash
caspian init
```

This writes the Caspian API configuration into `.env`.

### 3. Create Telegram bot

Use Telegram's BotFather to create a bot and put the token in:

```env
TELEGRAM_BOT_TOKEN=...
```

### 4. Create Discord bot

Create a Discord application/bot, invite it to your test server, and put the bot token in:

```env
DISCORD_BOT_TOKEN=...
```

### 5. Add AI key

```env
OPENAI_API_KEY=...
```

If you leave it empty, RELAY uses a deterministic fallback classifier so you can still test the Caspian integration.

### 6. Run

```bash
python main.py
```

## Demo script

### Test 1 — low severity

Send:

> "There is a small increase in API latency, but customers are not affected."

Expected:

```text
LOW / MONITOR
Current channel only
```

### Test 2 — critical

Send:

> "Production payment API is returning 500 errors for 38% of requests. Customers cannot complete payments."

Expected:

```text
CRITICAL
ESCALATION TRIGGERED

Communication plan:
telegram, discord, email
```

### Test 3 — acknowledgement

Send:

```text
/ack
```

Expected:

```text
ACKNOWLEDGED
RLY-XXXX
```

### Test 4 — resolution

Send:

```text
/resolve
```

Expected:

```text
RESOLVED
```

Repeat the critical scenario from Discord. The exact same handler processes it, demonstrating Caspian's multi-channel agent architecture.

## Suggested 90-second pitch

"Most AI agents can think, but they still wait for humans to open a chat window. RELAY is built around the missing step: communication decisions.

When an incident arrives, RELAY understands the impact, assigns a severity, creates an incident ID, and decides how broadly the message should be communicated.

A critical payment outage should not get the same treatment as a harmless latency warning. RELAY escalates critical incidents to Telegram, Discord and email in its communication plan, while low-priority events stay local.

The key is that this is one agent, not three bots. Caspian provides the communication layer and one handler serves the connected channels. RELAY provides the reasoning and escalation logic on top."

## Submission checklist

- Public GitHub repository
- `README.md` with architecture and demo
- Working Telegram integration
- Working Discord integration
- One Caspian handler
- Demo video under ~2 minutes
- No secrets committed
- Show the critical incident end-to-end
