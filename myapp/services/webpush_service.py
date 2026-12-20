import json

from pywebpush import webpush, WebPushException
from django.conf import settings


def send_web_push(subscription_info, title, message):

    if not settings.VAPID_SUBJECT or "replace-with" in settings.VAPID_SUBJECT:
        print("WEB PUSH NOT SENT: VAPID_SUBJECT is missing or not configured")
        return None

    if not settings.VAPID_PRIVATE_KEY.exists():
        print("WEB PUSH NOT SENT: VAPID private key file is missing")
        return None

    try:

        response = webpush(
            subscription_info=subscription_info,

            data=json.dumps({
                "title": title,
                "message": message,
            }),

            vapid_private_key=str(
                settings.VAPID_PRIVATE_KEY
            ),

            vapid_claims={
                "sub": settings.VAPID_SUBJECT,
            },
        )

        print("WEB PUSH SUCCESS")
        print("WEB PUSH RESPONSE:", response)

        return response

    except WebPushException as e:

        print("WEB PUSH ERROR:", e)

        if e.response:
            print(
                "WEB PUSH RESPONSE STATUS:",
                e.response.status_code
            )

            print(
                "WEB PUSH RESPONSE BODY:",
                e.response.text
            )

            if e.response.status_code in (404, 410):
                try:
                    from myapp.models import PushSubscription
                    endpoint = subscription_info.get("endpoint")
                    if endpoint:
                        deleted, _ = PushSubscription.objects.filter(endpoint=endpoint).delete()
                        print("REMOVED EXPIRED PUSH SUBSCRIPTION:", deleted)
                except Exception as cleanup_error:
                    print("SUBSCRIPTION CLEANUP ERROR:", cleanup_error)

        return None

    except Exception as e:

        print("WEB PUSH GENERAL ERROR:", e)

        return None
