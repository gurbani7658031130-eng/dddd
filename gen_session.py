from telethon.sync import TelegramClient
from telethon.sessions import StringSession
import os
import getpass

ENV_PATH = ".env"


def read_env_file(path: str) -> tuple[list[str], dict[str, str]]:
    if not os.path.isfile(path):
        return [], {}
    lines = []
    data: dict[str, str] = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            lines.append(line)
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, val = stripped.split("=", 1)
            data[key.strip()] = val.strip()
    return lines, data


def set_env_value(lines: list[str], key: str, value: str) -> list[str]:
    new_lines = []
    found = False
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k = stripped.split("=", 1)[0].strip()
            if k == key:
                new_lines.append(f"{key}={value}\n")
                found = True
                continue
        new_lines.append(line)
    if not found:
        if new_lines and not new_lines[-1].endswith("\n"):
            new_lines[-1] = new_lines[-1] + "\n"
        new_lines.append(f"{key}={value}\n")
    return new_lines


def remove_env_key(lines: list[str], key: str) -> list[str]:
    new_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k = stripped.split("=", 1)[0].strip()
            if k == key:
                continue
        new_lines.append(line)
    return new_lines


lines, env = read_env_file(ENV_PATH)

api_id_raw = os.getenv("API_ID") or env.get("API_ID") or ""
api_hash = os.getenv("API_HASH") or env.get("API_HASH") or ""
phone_env = os.getenv("PHONE_NUMBER") or env.get("PHONE_NUMBER") or ""
otp_env = os.getenv("OTP_CODE") or env.get("OTP_CODE") or ""
twofa_env = os.getenv("TWOFA_PASSWORD") or env.get("TWOFA_PASSWORD") or ""

if not api_id_raw:
    api_id_raw = input("Enter API_ID: ").strip()
if not api_hash:
    api_hash = input("Enter API_HASH: ").strip()

API_ID = int(api_id_raw)
API_HASH = api_hash

phone = phone_env.strip() or input("Enter phone number (with country code, e.g. +15551234567): ").strip()


def code_callback() -> str:
    nonlocal_otp = code_callback.otp  # type: ignore[attr-defined]
    if nonlocal_otp:
        code_callback.otp = ""  # consume once
        return nonlocal_otp
    return input("Enter the OTP code: ").strip()


def password_callback() -> str:
    if twofa_env:
        return twofa_env
    return getpass.getpass("Enter 2FA password (if enabled): ")


code_callback.otp = otp_env.strip()  # type: ignore[attr-defined]


with TelegramClient(StringSession(), API_ID, API_HASH) as client:
    client.start(phone=phone, code_callback=code_callback, password=password_callback)
    session_string = client.session.save()

lines = set_env_value(lines, "SESSION_STRING", session_string)
if otp_env:
    lines = remove_env_key(lines, "OTP_CODE")
with open(ENV_PATH, "w", encoding="utf-8") as f:
    f.writelines(lines)

print("\nSaved SESSION_STRING to .env")
if otp_env:
    print("Removed OTP_CODE from .env")
