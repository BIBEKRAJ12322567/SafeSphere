"""SRS-alignment fields for reports (no existing migration is modified)."""

from django.db import migrations, models

import core.validators


class Migration(migrations.Migration):
    dependencies = [
        ("reports", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="emergencyreport",
            name="title",
            field=models.CharField(default="", max_length=150),
        ),
        migrations.AddField(
            model_name="emergencyreport",
            name="contact_phone",
            field=models.CharField(
                blank=True,
                default="",
                max_length=15,
                validators=[core.validators.validate_phone_number],
            ),
        ),
        migrations.AddField(
            model_name="helprequest",
            name="contact_phone",
            field=models.CharField(
                blank=True,
                default="",
                max_length=15,
                validators=[core.validators.validate_phone_number],
            ),
        ),
        migrations.AlterField(
            model_name="emergencyreport",
            name="title",
            field=models.CharField(max_length=150),
        ),
        migrations.AlterField(
            model_name="emergencyreport",
            name="contact_phone",
            field=models.CharField(
                blank=True,
                max_length=15,
                validators=[core.validators.validate_phone_number],
            ),
        ),
        migrations.AlterField(
            model_name="helprequest",
            name="contact_phone",
            field=models.CharField(
                blank=True,
                max_length=15,
                validators=[core.validators.validate_phone_number],
            ),
        ),
    ]
