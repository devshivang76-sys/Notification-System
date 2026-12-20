from django.db import migrations


def seed_whatsapp(apps, schema_editor):
    Trigger = apps.get_model("myapp", "Trigger")
    NotificationTemplate = apps.get_model("myapp", "NotificationTemplate")

    for slug, subject, content in (
        ("login", "Login Notification", "You logged in successfully."),
        ("logout", "Logout Notification", "You have successfully logged out."),
    ):
        trigger = Trigger.objects.filter(slug=slug, is_active=True).first()
        if trigger:
            NotificationTemplate.objects.update_or_create(
                trigger=trigger,
                channel="whatsapp",
                defaults={
                    "subject": subject,
                    "content": content,
                    "is_active": True,
                }
            )


def reverse_seed(apps, schema_editor):
    NotificationTemplate = apps.get_model("myapp", "NotificationTemplate")
    NotificationTemplate.objects.filter(channel="whatsapp").delete()


class Migration(migrations.Migration):

    dependencies = [
        ("myapp", "0005_whatsapprecipient"),
    ]

    operations = [
        migrations.RunPython(seed_whatsapp, reverse_seed),
    ]
