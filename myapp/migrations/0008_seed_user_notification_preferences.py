from django.db import migrations


def seed_preferences(apps, schema_editor):
    User = apps.get_model("auth", "User")
    Preference = apps.get_model("myapp", "UserNotificationPreference")

    for user in User.objects.filter(is_active=True):
        Preference.objects.get_or_create(
            user=user,
            defaults={
                "email_enabled": True,
                "web_push_enabled": True,
                "whatsapp_enabled": True,
            },
        )


def remove_preferences(apps, schema_editor):
    Preference = apps.get_model("myapp", "UserNotificationPreference")
    Preference.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("myapp", "0007_usernotificationpreference"),
    ]

    operations = [
        migrations.RunPython(seed_preferences, remove_preferences),
    ]
