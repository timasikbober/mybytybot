import os

BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))

CHANNEL_ID = os.environ.get("CHANNEL_ID", "@your_channel")
CHANNEL_LINK = os.environ.get("CHANNEL_LINK", "https://t.me/your_channel")

SUB_CHANNEL_ID = os.environ.get("SUB_CHANNEL_ID", "@your_sub_channel")
SUB_CHANNEL_LINK = os.environ.get("SUB_CHANNEL_LINK", "https://t.me/your_sub_channel")
