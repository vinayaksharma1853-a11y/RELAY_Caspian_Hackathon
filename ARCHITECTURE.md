# Architecture

```text
                    Human
                      |
             +--------+--------+
             |                 |
          Telegram           Discord
             |                 |
             +--------+--------+
                      |
                 CASPIAN SDK
                      |
             @client.on_message
                      |
                      v
              +---------------+
              | RELAY AGENT   |
              +---------------+
              | AI Analysis   |
              | Severity      |
              | Routing       |
              | State         |
              | Escalation    |
              +-------+-------+
                      |
             relay_state.json
```

## Design principle

Caspian is the communication layer.

RELAY is the reasoning layer.

The handler is intentionally channel-agnostic:

```python
@client.on_message
def handle(message):
    response = agent.handle(
        text=message.text,
        channel=message.channel,
        sender=message.sender,
    )
    message.reply(response)
```

Adding another supported channel should require another `connect_*()` call, not another agent handler.
