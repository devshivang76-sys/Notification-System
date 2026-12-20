from django.db import migrations


def seed_notifications(apps, schema_editor):
    Trigger = apps.get_model("myapp", "Trigger")
    NotificationTemplate = apps.get_model("myapp", "NotificationTemplate")

    for slug, name in (
        ("login", "Login"),
        ("logout", "Logout"),
    ):
        trigger, _ = Trigger.objects.update_or_create(
            slug=slug,
            defaults={"name": name, "is_active": True},
        )

        NotificationTemplate.objects.update_or_create(
            trigger=trigger,
            channel="email",
            defaults={
                "subject": f"{name} Notification",
                "content": "You have successfully logged out." if slug == "logout" else "You logged in successfully.",
                "is_active": True,
            },
        )

        NotificationTemplate.objects.update_or_create(
            trigger=trigger,
            channel="web_push",
            defaults={
                "subject": f"{name} Notification",
                "content": "You have successfully logged out." if slug == "logout" else "Welcome back! You logged in successfully.",
                "is_active": True,
            },
        )


def remove_seed(apps, schema_editor):
    Trigger = apps.get_model("myapp", "Trigger")
    Trigger.objects.filter(slug__in=("login", "logout")).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("myapp", "0003_pushsubscription"),
    ]

    operations = [
        migrations.RunPython(seed_notifications, remove_seed),
    ]
