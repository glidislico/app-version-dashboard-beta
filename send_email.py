"""Email the version changes that check_versions.py saved in changes.json.

It needs two environment variables (GitHub secrets in the workflow):
  MAIL_ADDRESS   the Gmail address that sends and receives the email
  MAIL_PASSWORD  a Gmail app password, not the normal password
Set TEST_EMAIL=true to send a test message even when nothing changed.
"""
import json
import os
import smtplib
import sys
from email.message import EmailMessage
from pathlib import Path

CHANGES = Path(__file__).parent / "changes.json"


def build_message(changes, address, page_url):
    if changes:
        names = ", ".join(change["name"] for change in changes)
        subject = f"New app versions: {names}"
        lines = ["New versions were found:", ""]
        for change in changes:
            lines.append(f"{change['name']}: {change['previous']} -> {change['version']}")
            lines.append(f"  {change['link']}")
    else:
        subject = "App version dashboard: test email"
        lines = ["This is a test. Email from your dashboard works."]
    if page_url:
        lines += ["", f"Dashboard: {page_url}"]
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = address
    message["To"] = address
    message.set_content("\n".join(lines))
    return message


def main():
    changes = json.loads(CHANGES.read_text(encoding="utf-8")) if CHANGES.exists() else []
    if not changes and os.environ.get("TEST_EMAIL") != "true":
        print("No new versions, so no email.")
        return
    address = os.environ.get("MAIL_ADDRESS", "").strip()
    # Google shows app passwords in groups of four; the spaces are not needed.
    password = "".join(os.environ.get("MAIL_PASSWORD", "").split())
    if not address or not password:
        sys.exit("Email not sent: add the MAIL_ADDRESS and MAIL_PASSWORD secrets.")
    message = build_message(changes, address, os.environ.get("PAGE_URL"))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
        server.login(address, password)
        server.send_message(message)
    print("Email sent.")


if __name__ == "__main__":
    main()
