import os
import csv
import ssl
import time
import random
import smtplib
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

# ENV
load_dotenv()

EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
SMTP_SERVER = os.getenv("SMTP_SERVER")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
ATTACHMENT_PATH = "resume.pdf"
SEND_ATTACHMENT = os.getenv("SEND_ATTACHMENT", "false").lower() == "true"
DRY_RUN = os.getenv("DRY_RUN", "false").lower() == "true"

CSV_FILE = "contacts.csv"
LOG_FILE = "sent_log.csv"

# LOGGING
logging.basicConfig(level=logging.INFO)

# SUBJECT ROTATION
SUBJECTS = [
    "Exploring opportunities at {company}",
    "Quick introduction — Angular/FastAPI",
    "Reaching out regarding roles at {company}",
]

# MULTIPLE TEMPLATES (Anti-Spam)
TEMPLATES = [
"""Hi {name},

I came across {company} recently and wanted to introduce myself.
I work with Angular and FastAPI and am currently exploring new roles.

Would be happy to connect if relevant.

Best,
Vineet""",

"""Hello {name},

Hope you're doing well.

I'm a developer focused on Angular + FastAPI and was exploring teams like {company}.
Thought I'd reach out and say hello.

Regards,
Vineet""",
]

# FOLLOW-UP TEMPLATE
FOLLOWUP_TEMPLATE = """Hi {name},

Just wanted to quickly follow up on my previous message.
Sharing again in case it got buried in your inbox 🙂

Best,
Vineet
"""

# LOAD CONTACTS
def load_contacts():
    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

# LOAD SENT LOG
def load_log():
    if not os.path.exists(LOG_FILE):
        return {}

    data = {}
    with open(LOG_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            data[r["email"]] = r
    return data

# SAVE LOG
def save_log(email, stage):
    exists = os.path.exists(LOG_FILE)
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(["email", "stage", "date"])
        writer.writerow([email, stage, datetime.now().isoformat()])

# SMTP SERVER
def create_server():
    context = ssl.create_default_context()
    server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
    server.starttls(context=context)
    server.login(EMAIL_SENDER, EMAIL_PASSWORD)
    return server

# ATTACH RESUME
def attach_resume(msg):
    if not SEND_ATTACHMENT:
        return

    if not os.path.exists(ATTACHMENT_PATH):
        return

    with open(ATTACHMENT_PATH, "rb") as f:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(f.read())

    encoders.encode_base64(part)
    part.add_header(
        "Content-Disposition",
        f'attachment; filename="{ATTACHMENT_PATH}"'
    )
    msg.attach(part)

# BUILD EMAIL
def build_email(recipient, followup=False):
    msg = MIMEMultipart()

    subject = random.choice(SUBJECTS).format(**recipient)
    msg["Subject"] = subject
    msg["From"] = EMAIL_SENDER
    msg["To"] = recipient["email"]
    msg["Reply-To"] = EMAIL_SENDER
    msg["X-Mailer"] = "FormalX Outreach"

    if followup:
        body = FOLLOWUP_TEMPLATE.format(**recipient)
    else:
        body = random.choice(TEMPLATES).format(**recipient)

    msg.attach(MIMEText(body, "plain"))
    attach_resume(msg)

    return msg

# SEND MAIL
def send_mail(server, recipient, followup=False):

    msg = build_email(recipient, followup)

    if DRY_RUN:
        print("DRY RUN →", recipient["email"])
        return True

    server.sendmail(
        EMAIL_SENDER,
        recipient["email"],
        msg.as_string()
    )

    stage = "followup" if followup else "initial"
    save_log(recipient["email"], stage)

    print("✅ Sent:", recipient["email"])
    return True

# MAIN ENGINE
def run():

    print("🚀 LEVEL-2 AUTO MAILER STARTED\n")

    contacts = load_contacts()
    sent_log = load_log()

    server = None if DRY_RUN else create_server()

    for person in contacts:

        email = person["email"]
        log_entry = sent_log.get(email)

        followup_needed = False

        if log_entry:
            last_date = datetime.fromisoformat(log_entry["date"])

            # Send follow-up after 3 days
            if (
                log_entry["stage"] == "initial"
                and datetime.now() - last_date > timedelta(days=3)
            ):
                followup_needed = True
            else:
                continue

        send_mail(server, person, followup=followup_needed)

        # Human-like delay (15–40 sec)
        time.sleep(random.randint(15, 40))

    if server:
        server.quit()

    print("\n🎯 Level-2 Mailer Finished")

if __name__ == "__main__":
    run()
