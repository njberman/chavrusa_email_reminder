import smtplib
import ssl
from getpass import getpass
from email.message import EmailMessage
from imap_tools import MailBox, AND
import time
import datetime
from dotenv import load_dotenv
import os

imap_server = "imap.gmail.com"
seen_uids = set()

load_dotenv()

sender_email = os.environ["SENDER_EMAIL"]
sender_password = os.environ["SENDER_PASSWORD"]
nato_email = os.environ["NATO_EMAIL"]
nato_number = os.environ["NATO_NUMBER"]
shapps_email = os.environ["SHAPPS_EMAIL"]
shapps_number = os.environ["SHAPPS_NUMBER"]

receivers = [{"name": "Netanel Berman", "email": nato_email, "number": nato_number}, {"name": "Zevi Shapiro", "email": shapps_email, "number": shapps_number}]

def send(msg, sender_email, debug=True):
    if debug:
        smtp_server = "localhost"
        port = 8025
        with smtplib.SMTP(smtp_server, port) as server:
            server.send_message(msg)

    else:
        smtp_server = "smtp.gmail.com"
        port = 465

        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(
            smtp_server, port, context=context
        ) as server:
            server.login(sender_email, sender_password)
            server.send_message(msg)

def check_inbox():
    with MailBox(imap_server).login(sender_email, sender_password) as mailbox:
        for msg in mailbox.fetch(AND(seen=False)):
            if msg.uid not in seen_uids:
                seen_uids.add(msg.uid)

                if msg.subject.lower() == "re: chavrusa reminder" and "cancel" in msg.html.lower():
                    return ["cancel", next((index for (index, d) in enumerate(receivers) if d["email"] == msg.from_), None)]

        return ["nothing", -1]


if __name__ == "__main__":
    i = 0
    dates_sent = []
    while True:
        now = datetime.datetime.now()
        date_now = f"{now.day}/{now.month}/{now.year}"

        tomorrow = datetime.datetime.now() + datetime.timedelta(days=1)
        date_tomorrow = f"{tomorrow.day}/{tomorrow.month}/{tomorrow.year}"

        if date_now not in dates_sent:
            dates_sent.append(date_now)

            for i, receiver in zip(range(len(receivers)), receivers):
                msg = EmailMessage()
                msg["to"] = receiver["email"]
                msg["from"] = sender_email
                msg["subject"] = "Chavrusa Reminder"

                with open('./email/reminder.html', 'r') as f:
                    msg_content = f.read()

                    msg_content = msg_content.replace("--INSERT NAME HERE--", receiver["name"])
                    msg_content = msg_content.replace("--INSERT OTHER NAME HERE--", receivers[len(receivers) - i - 1]["name"])
                    msg_content = msg_content.replace("--INSERT DATE HERE--", f"{date_tomorrow}, tomorrow")
                    msg_content = msg_content.replace("--INSERT TIME HERE--", "17:30, at Ohr Chodosh" if now.strftime("%A") == "Friday" else "around 11am, straight after Beis")

                    msg.set_content(msg_content, subtype="html")
                    send(msg, sender_email, False)

                    print(f"### Chavrusa Reminder successfully sent to {receiver["name"]} at {receiver["email"]}\n")
                    continue

            print("\n")


        print("\033[A\033[K", end="")
        print(f"### Now listening for new emails ---{i} seconds---")

        if i % 5 == 0:
            result, index = check_inbox()
            if result == "cancel":
                this_guy = receivers[index]
                other_guy = receivers[len(receivers) - index - 1]

                print(f"### Cancel email received from {this_guy["name"]} at {this_guy["email"]}")

                msg = EmailMessage()
                msg["to"] = other_guy["email"]
                msg["from"] = sender_email
                msg["subject"] = "Chavrusa Cancellation Notice"

                with open('./email/cancellation.html', 'r') as f:
                    msg_content = f.read()

                    msg_content = msg_content.replace("--INSERT NAME HERE--", other_guy["name"])
                    msg_content = msg_content.replace("--INSERT OTHER NAME HERE--", this_guy["name"])
                    msg_content = msg_content.replace("--INSERT OTHER EMAIL HERE--", this_guy["email"])
                    msg_content = msg_content.replace("--INSERT OTHER NUMBER HERE--", this_guy["number"])

                    msg.set_content(msg_content, subtype="html")
                    send(msg, sender_email, False)
                    print(f"### Chavrusa Cancellation Notice successfully sent to {other_guy["name"]} at {other_guy["email"]}\n")

            elif result == "nothing":
                print(f"### No new emails to report \n")

        time.sleep(1)
        i += 1
