"""Apply the shared phone validator to resource and volunteer contact numbers."""

from django.db import migrations, models

import core.validators


class Migration(migrations.Migration):
    dependencies = [
        ("resources", "0002_alignment_fields"),
    ]

    operations = [
        migrations.AlterField(
            model_name="resource",
            name="contact_number",
            field=models.CharField(
                max_length=15, validators=[core.validators.validate_phone_number]
            ),
        ),
        migrations.AlterField(
            model_name="volunteerprofile",
            name="phone",
            field=models.CharField(
                blank=True, max_length=15, validators=[core.validators.validate_phone_number]
            ),
        ),
    ]
