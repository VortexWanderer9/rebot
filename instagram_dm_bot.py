#!/usr/bin/env python3
"""Instagram DM bot for sending messages to selected friends.

Usage:
  python instagram_dm_bot.py --username YOUR_USERNAME --message "Hello" --recipients friend1,friend2

Notes:
  - This script uses instagrapi and stores a local session file.
  - Instagram may restrict or block automated access. Use responsibly.
"""

import argparse
import os
import sys
from pathlib import Path

try:
    from instagrapi import Client
    from instagrapi.exceptions import LoginRequired, ClientError
except ImportError:
    print("Missing required package. Install dependencies with: pip install -r requirements.txt")
    sys.exit(1)


def build_parser():
    parser = argparse.ArgumentParser(description="Send Instagram direct messages to selected friends.")
    parser.add_argument("--username", required=True, help="Instagram username")
    parser.add_argument("--message", required=True, help="Message text to send")
    parser.add_argument(
        "--recipients",
        required=True,
        help="Comma-separated Instagram usernames to message",
    )
    parser.add_argument(
        "--recipients-file",
        help="Path to a file containing one Instagram username per line",
    )
    parser.add_argument(
        "--password",
        help="Instagram password. If not passed, the script prompts for it.",
    )
    parser.add_argument(
        "--session-dir",
        default=".",
        help="Directory to store Instagram session files",
    )
    return parser


def load_session(client: Client, username: str, session_dir: Path) -> bool:
    session_file = session_dir / f"{username}_session.json"
    if session_file.exists():
        try:
            client.load_settings(str(session_file))
            client.login(username, None)
            return True
        except Exception:
            return False
    return False


def save_session(client: Client, username: str, session_dir: Path) -> None:
    session_file = session_dir / f"{username}_session.json"
    session_dir.mkdir(parents=True, exist_ok=True)
    client.dump_settings(str(session_file))
    print(f"Saved session to: {session_file}")


def read_recipients(args):
    recipients = []
    if args.recipients:
        recipients.extend([username.strip() for username in args.recipients.split(",") if username.strip()])
    if args.recipients_file:
        with open(args.recipients_file, "r", encoding="utf-8") as handle:
            recipients.extend([line.strip() for line in handle if line.strip()])
    return sorted(set(recipients))


def main():
    parser = build_parser()
    args = parser.parse_args()

    recipients = read_recipients(args)
    if not recipients:
        print("No recipient usernames were provided.")
        parser.print_help()
        sys.exit(1)

    password = args.password or os.environ.get("IG_PASSWORD")
    if not password:
        try:
            import getpass
            password = getpass.getpass(prompt="Instagram password: ")
        except Exception:
            print("Unable to prompt for password. Pass it with --password or IG_PASSWORD.")
            sys.exit(1)

    session_dir = Path(args.session_dir)
    client = Client()

    logged_in = False
    if load_session(client, args.username, session_dir):
        try:
            logged_in = client.login(args.username, password)
        except Exception:
            logged_in = False

    if not logged_in:
        try:
            client.login(args.username, password)
            logged_in = True
        except Exception as exc:
            print(f"Login failed: {exc}")
            sys.exit(1)

    save_session(client, args.username, session_dir)

    for target_username in recipients:
        print(f"Sending message to {target_username}...")
        try:
            user_id = client.user_id_from_username(target_username)
            client.direct_send(args.message, [user_id])
            print(f"Message sent to {target_username}")
        except ClientError as exc:
            print(f"Failed to send to {target_username}: {exc}")
        except Exception as exc:
            print(f"Unexpected error for {target_username}: {exc}")

    client.logout()
    print("Done.")


if __name__ == "__main__":
    main()
