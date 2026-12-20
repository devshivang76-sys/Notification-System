import re
import json

import requests
from django.conf import settings


class WhatsAppDeliveryResult:
    def __init__(self, status_code, text):
        self.status_code = status_code
        self.text = text

    def json(self):
        try:
            return json.loads(self.text)
        except (ValueError, TypeError):
            return {"error": self.text}


def normalize_phone_number(phone_number):
    digits = re.sub(r"[^0-9]", "", phone_number or "")
    return digits or None


def format_twilio_number(phone_number):
    digits = normalize_phone_number(phone_number)
    if not digits:
        return None
    return f"whatsapp:+{digits}"


def send_whatsapp_notification(
    to_phone=None,
    content="",
    phone_number=None,
    message="",
    content_sid=None,
    content_variables=None
):
    if phone_number:
        to_phone = phone_number

    if message:
        content = message

    recipient = normalize_phone_number(to_phone)

    if not recipient:
        return WhatsAppDeliveryResult(
            400,
            "Recipient phone number is missing"
        )

    provider = getattr(settings, "WHATSAPP_PROVIDER", "twilio").lower()

    if provider == "twilio":
        try:
            from twilio.rest import Client
            from twilio.base.exceptions import TwilioRestException
        except ImportError:
            return WhatsAppDeliveryResult(
                500,
                "Twilio SDK is not installed"
            )

        account_sid = getattr(settings, "TWILIO_ACCOUNT_SID", None)
        auth_token = getattr(settings, "TWILIO_AUTH_TOKEN", None)
        twilio_from = getattr(settings, "TWILIO_WHATSAPP_FROM", None)

        if not account_sid or not auth_token or not twilio_from:
            return WhatsAppDeliveryResult(
                500,
                "Twilio WhatsApp credentials are not configured"
            )

        if not twilio_from.startswith("whatsapp:"):
            twilio_from = format_twilio_number(twilio_from)

        recipient_whatsapp = format_twilio_number(recipient)

        if not content:
            return WhatsAppDeliveryResult(
                400,
                "WhatsApp message content is empty"
            )

        try:
            client = Client(account_sid, auth_token)
            content_sid = content_sid or getattr(settings, "TWILIO_CONTENT_SID", None)

            if content_sid:
                if not content_variables:
                    content_variables = json.dumps({"1": content})

                create_kwargs = {
                    "from_": twilio_from,
                    "to": recipient_whatsapp,
                    "content_sid": content_sid,
                    "content_variables": content_variables,
                }

                twilio_message = client.messages.create(**create_kwargs)
            else:
                twilio_message = client.messages.create(
                    from_=twilio_from,
                    to=recipient_whatsapp,
                    body=content
                )

            print("WHATSAPP RECIPIENT:", recipient_whatsapp)
            print("WHATSAPP STATUS:", twilio_message.status)
            print("WHATSAPP SID:", twilio_message.sid)

            return WhatsAppDeliveryResult(
                201,
                json.dumps({
                    "sid": twilio_message.sid,
                    "status": twilio_message.status,
                    "to": twilio_message.to,
                    "provider": "twilio"
                })
            )

        except TwilioRestException as error:
            print("WHATSAPP DELIVERY ERROR:", str(error))
            status_code = getattr(error, "status", None) or 500
            return WhatsAppDeliveryResult(
                status_code,
                str(error)
            )

        except Exception as error:
            print("WHATSAPP DELIVERY ERROR:", str(error))
            return WhatsAppDeliveryResult(500, str(error))

    access_token = getattr(settings, "WHATSAPP_ACCESS_TOKEN", None)
    phone_number_id = getattr(settings, "WHATSAPP_PHONE_NUMBER_ID", None)

    if not access_token or not phone_number_id:
        return WhatsAppDeliveryResult(
            500,
            "WhatsApp Cloud API credentials are not configured"
        )

    template_name = getattr(settings, "WHATSAPP_TEMPLATE_NAME", None)
    template_language = getattr(settings, "WHATSAPP_TEMPLATE_LANGUAGE", "en_US")
    api_version = getattr(settings, "WHATSAPP_GRAPH_API_VERSION", "v21.0")

    url = f"https://graph.facebook.com/{api_version}/{phone_number_id}/messages"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    if template_name:
        payload = {
            "messaging_product": "whatsapp",
            "to": recipient,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": template_language}
            }
        }
    else:
        payload = {
            "messaging_product": "whatsapp",
            "to": recipient,
            "type": "text",
            "text": {"preview_url": False, "body": content}
        }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=20)
        print("WHATSAPP RECIPIENT:", recipient)
        print("WHATSAPP STATUS:", response.status_code)
        print("WHATSAPP RESPONSE:", response.text)
        return response

    except requests.RequestException as error:
        print("WHATSAPP DELIVERY ERROR:", str(error))
        return WhatsAppDeliveryResult(500, str(error))

