from telethon import TelegramClient, events
from telethon.errors import AuthKeyDuplicatedError
from telethon.sessions import StringSession
from dotenv import load_dotenv
import os
import time
import base64
import binascii

load_dotenv(dotenv_path=".env")

# Read and clean env values
api_id_raw = os.getenv("API_ID", "").strip()
api_hash = os.getenv("API_HASH", "").strip()
session_string_raw = (os.getenv("SESSION_STRING", "") or os.getenv("STRING_SESSION", "")).strip()
session_strings_raw = os.getenv("SESSION_STRINGS", "").strip()
session_index_raw = os.getenv("SESSION_INDEX", "").strip()


def clean_env_value(value: str) -> str:
    value = value.strip()
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        value = value[1:-1].strip()
    # Remove any embedded whitespace/newlines from wrapped values
    value = "".join(value.split())
    return value


api_id_raw = clean_env_value(api_id_raw)
api_hash = clean_env_value(api_hash)
session_string_raw = clean_env_value(session_string_raw)
session_strings_raw = clean_env_value(session_strings_raw)
session_index_raw = clean_env_value(session_index_raw)


def parse_session_strings(value: str) -> list[str]:
    if not value:
        return []
    # Remove wrapping quotes from the whole list if present
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        value = value[1:-1].strip()
    parts = []
    for part in value.replace(";", ",").split(","):
        cleaned = clean_env_value(part)
        if cleaned:
            parts.append(cleaned)
    return parts


session_strings = parse_session_strings(session_strings_raw)
session_source = "SESSION_STRING/STRING_SESSION"
if session_strings:
    session_source = "SESSION_STRINGS"
    try:
        session_index = int(session_index_raw) if session_index_raw else 0
    except ValueError:
        raise SystemExit("SESSION_INDEX must be an integer.")
    if session_index < 0 or session_index >= len(session_strings):
        raise SystemExit("SESSION_INDEX is out of range for SESSION_STRINGS.")
    session_string = session_strings[session_index]
else:
    session_string = session_string_raw

if not api_id_raw or not api_hash:
    raise SystemExit("Missing API_ID or API_HASH in .env.")
if not session_string:
    raise SystemExit(f"Missing {session_source} in .env.")

# Light format check for session string (base64 URL-safe)
try:
    base64.urlsafe_b64decode(session_string + "=" * (-len(session_string) % 4))
except binascii.Error:
    raise SystemExit("SESSION_STRING format looks invalid. Re-generate it.")

API_ID = int(api_id_raw)
API_HASH = api_hash

client = TelegramClient(StringSession(session_string), API_ID, API_HASH)

VIDEO_FILE = "23.mp4"
COOLDOWN = 60  # seconds

last_trigger_time = {}
uploaded_video = None

if not os.path.isfile(VIDEO_FILE):
    raise SystemExit(f"Video file not found: {VIDEO_FILE}")


async def preload_video() -> None:
    global uploaded_video
    # Upload once on startup to avoid re-uploading on every reply
    uploaded_video = await client.upload_file(VIDEO_FILE)


@client.on(events.NewMessage(incoming=True))
async def handler(event):
    try:
        # Ignore bots when sender is a User. Channels won't have .bot
        sender = await event.get_sender()
        if sender and getattr(sender, "bot", False):
            return

        user_id = event.sender_id
        current_time = time.time()

        # cooldown check
        if user_id in last_trigger_time:
            if current_time - last_trigger_time[user_id] < COOLDOWN:
                return

        if event.is_private or event.mentioned:
            if uploaded_video is not None:
                await event.reply(file=uploaded_video)
            else:
                await event.reply(file=VIDEO_FILE)
            last_trigger_time[user_id] = current_time

    except Exception as e:
        print(e)


try:
    client.start()
    client.loop.run_until_complete(preload_video())
    client.run_until_disconnected()
except AuthKeyDuplicatedError:
    raise SystemExit(
        "AuthKeyDuplicatedError: this session is being used from another IP. "
        "Stop other instances or use a unique session per instance."
    )
