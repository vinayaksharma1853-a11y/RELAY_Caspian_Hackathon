import os
import logging
from dotenv import load_dotenv
from caspian_sdk import CommClient

from relay_agent import RelayAgent

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

def require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value

def main():
    """
    RELAY uses one Caspian handler for multiple channels.
    Start with Telegram + Discord. Email can be added later with:
        client.connect_email(username="relay-agent")
    """
    client = CommClient()

    telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
    discord_token = os.getenv("DISCORD_BOT_TOKEN")

    connected = []
    if telegram_token:
        client.connect_telegram(bot_token=telegram_token)
        connected.append("Telegram")

    if discord_token:
        client.connect_discord(bot_token=discord_token)
        connected.append("Discord")

    if not connected:
        raise RuntimeError(
            "Set TELEGRAM_BOT_TOKEN and/or DISCORD_BOT_TOKEN. "
            "The hackathon requires at least two supported channels, so configure both for the final demo."
        )

    agent = RelayAgent(client)

    @client.on_message
    def handle(message):
        try:
            text = (message.text or "").strip()
            if not text:
                return

            channel = getattr(message, "channel", None) or "unknown"
            sender = (message.sender or {}).get("address", "?")

            logging.info("INBOUND channel=%s sender=%s text=%r", channel, sender, text)

            response = agent.handle(text=text, channel=str(channel), sender=str(sender))
            message.reply(response)

            logging.info(
                "RELAY severity=%s incident=%s action=%s channels=%s",
                response.severity,
                response.incident_id,
                response.action,
                ",".join(response.channels),
            )
        except Exception as exc:
            logging.exception("Handler failed")
            message.reply(
                "RELAY encountered an internal error. "
                "Check the terminal logs for details."
            )

    print("=" * 68)
    print("RELAY — AI Emergency Escalation Agent")
    print("=" * 68)
    print("Connected channels:", ", ".join(connected))
    print("One Caspian handler is serving every connected channel.")
    print("Try a critical incident such as:")
    print("  Production payment API is returning 500 errors for 38% of requests.")
    print("Try commands: /status, /ack, /resolve, /help")
    print("Listening... Ctrl+C to stop.")
    print("=" * 68)

    client.listen()

if __name__ == "__main__":
    main()
