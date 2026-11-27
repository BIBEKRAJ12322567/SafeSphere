"""SRS-alignment fields for disasters (no existing migration is modified).

The slug is added nullable first, backfilled from title, then made unique so
teams with existing data can migrate safely.
"""

from django.db import migrations, models
from django.utils.text import slugify


def populate_slugs(apps, schema_editor):
    SafetyGuide = apps.get_model("disasters", "SafetyGuide")
    for guide in SafetyGuide.objects.all().iterator():
        if guide.slug:
            continue
        base = slugify(guide.title)[:150] or "guide"
        slug, number = base, 2
        while SafetyGuide.objects.filter(slug=slug).exclude(pk=guide.pk).exists():
            suffix = f"-{number}"
            slug = f"{base[: 160 - len(suffix)]}{suffix}"
            number += 1
        guide.slug = slug
        guide.save(update_fields=["slug"])


class Migration(migrations.Migration):
    dependencies = [
        ("disasters", "0002_alter_alert_options_alter_disaster_options"),
    ]

    operations = [
        migrations.AddField(
            model_name="safetyguide",
            name="slug",
            field=models.SlugField(blank=True, max_length=160, null=True),
        ),
        migrations.RunPython(populate_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="safetyguide",
            name="slug",
            field=models.SlugField(blank=True, max_length=160, unique=True),
        ),
        migrations.AddField(
            model_name="alert",
            name="affected_location",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
        migrations.AddField(
            model_name="alert",
            name="instructions",
            field=models.TextField(default=""),
        ),
        migrations.AlterField(
            model_name="alert",
            name="affected_location",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AlterField(
            model_name="alert",
            name="instructions",
            field=models.TextField(),
        ),
    ]
