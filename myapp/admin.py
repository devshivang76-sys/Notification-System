from django.contrib import admin
from .models import Trigger, NotificationTemplate, WhatsAppRecipient, UserNotificationPreference


@admin.register(Trigger)
class TriggerAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'slug',
        'is_active',
        'created_at',
        'updated_at',
    )

    list_filter = (
        'is_active',
    )

    search_fields = (
        'name',
        'slug',
    )


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):

    list_display = (
        'trigger',
        'channel',
        'subject',
        'is_active',
        'created_at',
        'updated_at',
    )

    list_filter = (
        'trigger',
        'channel',
        'is_active',
    )

    search_fields = (
        'subject',
        'content',
    )


@admin.register(UserNotificationPreference)
class UserNotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'email_enabled', 'web_push_enabled', 'whatsapp_enabled', 'updated_at')
    list_filter = ('email_enabled', 'web_push_enabled', 'whatsapp_enabled')


@admin.register(WhatsAppRecipient)
class WhatsAppRecipientAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone_number', 'is_active', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('user__username', 'phone_number')