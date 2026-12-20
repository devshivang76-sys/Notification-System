import requests
from django.conf import settings


class EmailDeliveryResult:
    def __init__(self, status_code, text):
        self.status_code = status_code
        self.text = text

    def json(self):
        return {"error": self.text}


def send_email_notification(to_email, subject, content):
    if not settings.BREVO_API_KEY or not settings.BREVO_FROM_EMAIL:
        print("EMAIL NOT SENT: BREVO_API_KEY or BREVO_FROM_EMAIL is missing")
        return EmailDeliveryResult(500, "Brevo email credentials are not configured")

    url = "https://api.brevo.com/v3/smtp/email"

    headers = {
        "accept": "application/json",
        "api-key": settings.BREVO_API_KEY,
        "content-type": "application/json",
    }

    data = {
        "sender": {
            "email": settings.BREVO_FROM_EMAIL,
            "name": "Notification System",
        },
        "to": [{"email": to_email}],
        "subject": subject,
        "htmlContent": content,
    }

    try:
        return requests.post(url, headers=headers, json=data, timeout=10)
    except requests.RequestException as error:
        print("EMAIL DELIVERY ERROR:", error)
        return EmailDeliveryResult(500, str(error))