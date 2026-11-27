"""SRS-alignment fields for resources (no existing migration is modified)."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("resources", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="resource",
            name="capacity",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="resource",
            name="availability_status",
            field=models.CharField(
                choices=[
                    ("available", "Available"),
                    ("limited", "Limited"),
                    ("full", "Full"),
                    ("closed", "Closed"),
                ],
                default="available",
                max_length=20,
            ),
        ),
    ]
