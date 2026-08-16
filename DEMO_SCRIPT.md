# RELAY — 2-minute demo

## 0:00–0:15 — Hook

Say:

"An AI agent can detect a production emergency. But if nobody is looking at its chat window, the emergency is still invisible. RELAY solves that communication gap."

## 0:15–0:35 — Normal event

Send:

"There is a small increase in API latency, but customers are not affected."

Show:

LOW / MONITOR

Say:

"RELAY does not spam the team. It keeps low-risk events local."

## 0:35–1:05 — Critical event

Send:

"Production payment API is returning 500 errors for 38% of requests. Customers cannot complete payments."

Show:

CRITICAL
ESCALATION TRIGGERED
Communication plan: telegram, discord, email

Say:

"Now the agent recognizes a customer-impacting production failure and changes its communication strategy."

## 1:05–1:25 — Acknowledgement

Send:

/ack

Show:

ACKNOWLEDGED

Say:

"Once a human takes ownership, the incident state changes."

## 1:25–1:45 — Resolution

Send:

/resolve

Show:

RESOLVED

## 1:45–2:00 — Caspian proof

Show the terminal and explain:

"Both Telegram and Discord are connected through Caspian. There is one on_message handler, not separate bot logic for each platform. Caspian handles the communication layer while RELAY handles the decision-making."

End with:

"RELAY: Think once. Reach everyone who matters."
