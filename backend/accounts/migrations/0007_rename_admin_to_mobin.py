from django.db import migrations


def rename_admin(apps, schema_editor):
    """نام کاربری مالک از admin به Mobin تغییر می‌کند (درخواست مالک)."""
    User = apps.get_model("accounts", "User")
    if User.objects.filter(username="Mobin").exists():
        return
    User.objects.filter(username="admin").update(username="Mobin")


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0006_shop_inspection_enabled_shop_inspection_message_and_more"),
    ]

    operations = [
        migrations.RunPython(rename_admin, migrations.RunPython.noop),
    ]
