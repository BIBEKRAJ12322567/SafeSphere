"""Add required disaster_type to EmergencyReport.

Existing rows are backfilled with 'other' by the one-off default; the default
is then removed from the migration state so the field is genuinely required.
"""

from django.db import migrations, models

DISASTER_TYPE_CHOICES = [
    ("flood", "Flood"),
    ("earthquake", "Earthquake"),
    ("cyclone", "Cyclone"),
    ("landslide", "Landslide"),
    ("fire", "Fire"),
    ("heatwave", "Heatwave"),
    ("pandemic", "Pandemic"),
    ("other", "Other"),
]


class Migration(migrations.Migration):
    dependencies = [
        ("reports", "0002_alignment_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="emergencyreport",
            name="disaster_type",
            field=models.CharField(choices=DISASTER_TYPE_CHOICES, default="other", max_length=20),
            preserve_default=False,
        ),
    ]
