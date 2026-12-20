from rest_framework import viewsets
from .services.webpush_service import send_web_push
from .models import Trigger, NotificationTemplate, PushSubscription, WhatsAppRecipient, UserNotificationPreference
from .services.whatsapp_service import send_whatsapp_notification
from rest_framework.authentication import SessionAuthentication
from .serializers import TriggerSerializer, NotificationTemplateSerializer
from rest_framework.authentication import SessionAuthentication
from django.middleware.csrf import get_token

from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes
)
from django.views.decorators.csrf import csrf_exempt
from rest_framework.response import Response
from .services.email_service import send_email_notification
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from rest_framework.permissions import AllowAny
from rest_framework.permissions import IsAdminUser,IsAuthenticated
from django.views.decorators.csrf import ensure_csrf_cookie
from django.conf import settings
import os
from dotenv import load_dotenv
import json


class TriggerViewSet(viewsets.ModelViewSet):
    queryset = Trigger.objects.all()
    serializer_class = TriggerSerializer
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAdminUser]


class NotificationTemplateViewSet(viewsets.ModelViewSet):
    queryset = NotificationTemplate.objects.all()
    serializer_class = NotificationTemplateSerializer
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAdminUser]
    
    
@api_view(['GET'])
def test_email(request):

    trigger = Trigger.objects.filter(
        slug="login",
        is_active=True
    ).first()

    if not trigger:
        return Response(
            {"error": "Login trigger not found"},
            status=404
        )

    template = NotificationTemplate.objects.filter(
        trigger=trigger,
        channel="email",
        is_active=True
    ).first()

    if not template:
        return Response(
            {"error": "Email template is OFF or not found"},
            status=404
        )

    response = send_email_notification(
        to_email="sahanipriyanka969@gmail.com",
        subject=template.subject or "Notification System Test",
        content=template.content
    )

    return Response({
        "status_code": response.status_code,
        "response": response.json(),
        "trigger": trigger.name,
        "template": template.content,
        "diagnostics": {
            "brevo_sender": settings.BREVO_FROM_EMAIL,
            "api_key_prefix": settings.BREVO_API_KEY[:8] if settings.BREVO_API_KEY else None,
            "api_key_length": len(settings.BREVO_API_KEY or "")
        }
    })

@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def get_csrf_token(request):

    token = get_token(request)
    print(token,'-----------------------------------')

    return Response({
        "csrfToken": token
    })  
    
@ensure_csrf_cookie
@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def admin_login(request):

    username = request.data.get("username")
    password = request.data.get("password")

    user = authenticate(
        username=username,
        password=password
    )

    if user is None:
        return Response(
            {"error": "Invalid username or password"},
            status=400
        )

    if not user.is_staff:
        return Response(
            {"error": "Admin access required"},
            status=403
        )

    login(request, user)


    return Response({
        "message": "Admin login successful",
        "username": user.username
    })    
    


# ---------------- LOGIN USER ----------------

@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def login_user(request):

    username = request.data.get("username")
    password = request.data.get("password")

    # Authenticate user
    user = authenticate(
        username=username,
        password=password
    )
    if user is None:
        return Response(
            {"error": "Invalid username or password"},
            status=400
        )

    # Login user
    login(request, user)

    preference = get_user_preferences(user)

    # Initialize WhatsApp response
    whatsapp_response = None
    whatsapp_phone = None

    # Find active Login trigger
    trigger = Trigger.objects.filter(
        slug="login",
        is_active=True
    ).first()

    if trigger:

        # -------- LOGIN EMAIL --------

        email_template = NotificationTemplate.objects.filter(
            trigger=trigger,
            channel="email",
            is_active=True
        ).first()

        if email_template and user.email and preference.email_enabled:

            try:
                email_response = send_email_notification(
                    to_email=user.email,
                    subject=email_template.subject or "Login Notification",
                    content=render_template_text(email_template.content, user)
                )

                print("LOGIN EMAIL STATUS:", email_response.status_code)
                print("LOGIN EMAIL RESPONSE:", email_response.text)

            except Exception as e:
                print("LOGIN EMAIL ERROR:", repr(e))

        # -------- LOGIN WEB PUSH --------

        push_template = NotificationTemplate.objects.filter(
            trigger=trigger,
            channel="web_push",
            is_active=True
        ).first()

        if push_template and preference and preference.web_push_enabled:

            subscriptions = PushSubscription.objects.filter(
                user=user
            )

            for subscription in subscriptions:

                subscription_info = {
                    "endpoint": subscription.endpoint,
                    "keys": {
                        "p256dh": subscription.p256dh,
                        "auth": subscription.auth,
                    }
                }

                try:
                    response = send_web_push(
                        subscription_info=subscription_info,
                        title=render_template_text(push_template.subject or "Login Notification", user),
                        message=render_template_text(push_template.content, user)
                    )

                    if response is None:
                        subscription.delete()
                        print("REMOVED EXPIRED LOGIN PUSH SUBSCRIPTION:", subscription.endpoint[:30])

                except Exception as e:
                    print("LOGIN WEB PUSH ERROR:", repr(e))

        # -------- LOGIN WHATSAPP --------

        whatsapp_phone = get_whatsapp_phone(user)

        whatsapp_template = NotificationTemplate.objects.filter(
            trigger=trigger,
            channel="whatsapp",
            is_active=True
        ).first()

        print("========== LOGIN WHATSAPP DEBUG ==========")
        print("User:", user.username)
        print("WhatsApp enabled:", preference.whatsapp_enabled)
        print("Phone number:", whatsapp_phone)
        print("WhatsApp template:", whatsapp_template)

        if (
            whatsapp_template
            and preference.whatsapp_enabled
            and whatsapp_phone
        ):

            try:
                whatsapp_response = send_whatsapp_notification(
                    phone_number=whatsapp_phone,
                    message=render_template_text(whatsapp_template.content, user)
                )

                print(
                    "LOGIN WHATSAPP STATUS:",
                    whatsapp_response.status_code
                )

                print(
                    "LOGIN WHATSAPP RESPONSE:",
                    whatsapp_response.text
                )

            except Exception as e:
                print("LOGIN WHATSAPP ERROR:", repr(e))

        else:
            print("WhatsApp notification skipped.")

        print("========== END WHATSAPP DEBUG ==========")

    # -------- FINAL API RESPONSE --------

    return Response({
        "message": "Login successful",
        "username": user.username,
        "email": user.email,
        "whatsapp": {
            "phone_number": whatsapp_phone,
            "status_code": (
                whatsapp_response.status_code
                if whatsapp_response else None
            ),
            "response": (
                whatsapp_response.json()
                if whatsapp_response and hasattr(whatsapp_response, "json")
                else None
            )
        }
    })


# ---------------- LOGOUT USER ----------------

@api_view(['POST'])
def logout_user(request):

    # Get user before logout
    username = request.data.get("username")

    user = User.objects.filter(
        username=username
    ).first()

    # Logout user
    logout(request)
    preference = get_user_preferences(user) if user else None

    # Find active Logout trigger
    trigger = Trigger.objects.filter(
        slug="logout",
        is_active=True
    ).first()

    if trigger:

        # -------- LOGOUT EMAIL --------

        email_template = NotificationTemplate.objects.filter(
            trigger=trigger,
            channel="email",
            is_active=True
        ).first()

        if email_template and user and user.email and preference.email_enabled:

            response = send_email_notification(
                to_email=user.email,
                subject=render_template_text(email_template.subject or "Logout Notification", user),
                content=render_template_text(email_template.content, user)
            )

            print("LOGOUT EMAIL STATUS:", response.status_code)
            print("LOGOUT EMAIL RESPONSE:", response.text)

        # -------- LOGOUT WEB PUSH --------

        push_template = NotificationTemplate.objects.filter(
            trigger=trigger,
            channel="web_push",
            is_active=True
        ).first()

        if push_template and preference and preference.web_push_enabled:

            subscriptions = PushSubscription.objects.filter(
                user=user
            )

            for subscription in subscriptions:

                subscription_info = {
                    "endpoint": subscription.endpoint,
                    "keys": {
                        "p256dh": subscription.p256dh,
                        "auth": subscription.auth,
                    }
                }

                response = send_web_push(
                    subscription_info=subscription_info,
                    title=render_template_text(push_template.subject or "Logout Notification", user),
                    message=render_template_text(push_template.content, user)
                )

                if response is None:
                    subscription.delete()
                    print("REMOVED EXPIRED LOGOUT PUSH SUBSCRIPTION:", subscription.endpoint[:30])

        # -------- LOGOUT WHATSAPP --------

        whatsapp_response = None
        whatsapp_phone = None

        whatsapp_template = NotificationTemplate.objects.filter(
            trigger=trigger,
            channel="whatsapp",
            is_active=True
        ).first()

        if whatsapp_template and preference.whatsapp_enabled:

            whatsapp_phone = get_whatsapp_phone(user)

            if whatsapp_phone:
                whatsapp_response = send_whatsapp_notification(
                    phone_number=whatsapp_phone,
                    message=render_template_text(whatsapp_template.content, user)
                )
                print("LOGOUT WHATSAPP STATUS:", whatsapp_response.status_code)
                print("LOGOUT WHATSAPP RESPONSE:", whatsapp_response.text)

    return Response({
        "message": "Logout successful",
        "whatsapp": {
            "phone_number": whatsapp_phone,
            "status_code": whatsapp_response.status_code if whatsapp_response else None,
            "response": whatsapp_response.json() if whatsapp_response and hasattr(whatsapp_response, "json") else None
        }
    })

#-----------api for save PushSubscription---------------------------
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def save_push_subscription(request):

    if not request.user.is_authenticated:
        return Response(
            {"error": "Please login first."},
            status=401
        )

    subscription = request.data

    endpoint = subscription.get("endpoint")
    keys = subscription.get("keys", {})

    p256dh = keys.get("p256dh")
    auth = keys.get("auth")

    if not endpoint or not p256dh or not auth:
        return Response(
            {"error": "Invalid subscription data"},
            status=400
        )

    push_subscription, created = PushSubscription.objects.update_or_create(
        endpoint=endpoint,
        defaults={
            "user": request.user,
            "p256dh": p256dh,
            "auth": auth,
        }
    )

    return Response({
        "message": "Push subscription saved successfully",
        "created": created
    })
    
#-------------------------------------------------------
# 
@api_view(['GET'])
def test_web_push(request):
    subscriptions = PushSubscription.objects.order_by('-created_at')

    if not subscriptions.exists():
        return Response(
            {"error": "No push subscription found"},
            status=404
        )

    trigger = Trigger.objects.filter(
        slug="login",
        is_active=True
    ).first()

    if not trigger:
        return Response(
            {"error": "Login trigger not found"},
            status=404
        )

    template = NotificationTemplate.objects.filter(
        trigger=trigger,
        channel="web_push",
        is_active=True
    ).first()

    if not template:
        return Response(
            {"error": "Web Push template not found"},
            status=404
        )

    successful = 0
    failed = 0

    for subscription in subscriptions:
        subscription_info = {
            "endpoint": subscription.endpoint,
            "keys": {
                "p256dh": subscription.p256dh,
                "auth": subscription.auth,
            }
        }

        response = send_web_push(
            subscription_info=subscription_info,
            title=template.subject or "Notification",
            message=template.content
        )

        if response is None:
            failed += 1
        else:
            successful += 1

    if successful == 0:
        return Response(
            {"error": "No active push subscription accepted the notification", "failed": failed},
            status=500
        )

    return Response({
        "message": "Web push sent successfully",
        "successful": successful,
        "failed": failed,
        "trigger": trigger.name,
        "template": template.content
    })
    
    
@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def register_user(request):

    username = request.data.get("username")
    email = request.data.get("email")
    password = request.data.get("password")
    phone_number = request.data.get("phone_number", "").strip()

    if not username or not email or not password:
        return Response(
            {"error": "Username, email and password are required."},
            status=400
        )

    if User.objects.filter(username=username).exists():
        return Response(
            {"error": "Username already exists."},
            status=400
        )

    if User.objects.filter(email=email).exists():
        return Response(
            {"error": "Email already exists."},
            status=400
        )

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password
    )

    if phone_number:
        WhatsAppRecipient.objects.update_or_create(
            user=user,
            defaults={"phone_number": phone_number, "is_active": True}
        )

    return Response(
        {
            "message": "Registration successful",
            "username": user.username,
            "email": user.email
        },
        status=201
    )


def get_whatsapp_phone(user=None):
    if user:
        recipient = WhatsAppRecipient.objects.filter(
            user=user,
            is_active=True
        ).first()

        if recipient:
            return recipient.phone_number

    return (
        getattr(settings, "TWILIO_WHATSAPP_TO", None)
        or settings.WHATSAPP_TEST_PHONE
    )

@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def test_whatsapp(request):
    trigger = Trigger.objects.filter(slug="login", is_active=True).first()
    if not trigger:
        return Response({"error": "Login trigger not found"}, status=404)

    template = NotificationTemplate.objects.filter(
        trigger=trigger,
        channel="whatsapp",
        is_active=True
    ).first()

    if not template:
        return Response({"error": "WhatsApp template is OFF or not found"}, status=404)

    env_path = settings.BASE_DIR / "project" / ".env"
    load_dotenv(env_path, override=True)

    settings.WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
    settings.WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
    settings.WHATSAPP_TEMPLATE_NAME = os.getenv("WHATSAPP_TEMPLATE_NAME")
    settings.WHATSAPP_PROVIDER = os.getenv("WHATSAPP_PROVIDER", "twilio").lower()
    settings.TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
    settings.TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
    settings.TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM")
    settings.TWILIO_WHATSAPP_TO = os.getenv("TWILIO_WHATSAPP_TO")
    settings.TWILIO_CONTENT_SID = os.getenv("TWILIO_CONTENT_SID")
    settings.TWILIO_CONTENT_VARIABLES = os.getenv("TWILIO_CONTENT_VARIABLES")
    settings.TWILIO_LOGIN_CONTENT_SID = os.getenv("TWILIO_LOGIN_CONTENT_SID")
    settings.TWILIO_LOGOUT_CONTENT_SID = os.getenv("TWILIO_LOGOUT_CONTENT_SID")

    phone_number = (
        os.getenv("TWILIO_WHATSAPP_TO")
        or os.getenv("WHATSAPP_TEST_PHONE")
    )

    response = send_whatsapp_notification(
        phone_number=phone_number,
        message=render_template_text(template.content)
    )

    return Response({
        "status_code": response.status_code,
        "response": response.json() if hasattr(response, "json") else {"message": response.text},
        "trigger": trigger.name,
        "template": template.content,
        "phone_number": phone_number
    })

def get_user_preferences(user):
    preference, _ = UserNotificationPreference.objects.get_or_create(user=user)
    return preference


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAdminUser])
def admin_users(request):
    users = []

    for user in User.objects.filter(is_active=True).order_by('username'):
        preference, _ = UserNotificationPreference.objects.get_or_create(user=user)

        whatsapp = WhatsAppRecipient.objects.filter(user=user).first()
        push_subscription_count = PushSubscription.objects.filter(user=user).count()

        users.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "is_staff": user.is_staff,
            "is_active": user.is_active,
            "whatsapp_phone": whatsapp.phone_number if whatsapp else None,
            "whatsapp_recipient_active": whatsapp.is_active if whatsapp else False,
            "web_push_subscriptions": push_subscription_count,
            "email_enabled": preference.email_enabled,
            "web_push_enabled": preference.web_push_enabled,
            "whatsapp_enabled": preference.whatsapp_enabled,
        })

    return Response(users)


@api_view(['PATCH'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAdminUser])
def update_user_notification_preferences(request, user_id):
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response({"error": "User not found"}, status=404)

    preference, _ = UserNotificationPreference.objects.get_or_create(user=user)

    for field in ("email_enabled", "web_push_enabled", "whatsapp_enabled"):
        if field in request.data:
            setattr(preference, field, bool(request.data[field]))

    preference.save()

    return Response({
        "message": "Notification preferences updated",
        "user_id": user.id,
        "email_enabled": preference.email_enabled,
        "web_push_enabled": preference.web_push_enabled,
        "whatsapp_enabled": preference.whatsapp_enabled,
    })

def render_template_text(text, user=None):
    """Render saved template text without changing it when no placeholders exist."""
    rendered = text or ""
    if user:
        replacements = {
            "{{username}}": user.username or "",
            "{{email}}": user.email or "",
            "{{first_name}}": user.first_name or "",
            "{{last_name}}": user.last_name or "",
        }
        for placeholder, value in replacements.items():
            rendered = rendered.replace(placeholder, value)
    return rendered

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def admin_logout(request):
    logout(request)
    return Response({"message": "Admin logout successful"})