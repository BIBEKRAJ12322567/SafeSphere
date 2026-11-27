from django.contrib import admin
from django.test import TestCase

from config.choices import DisasterStatus, DisasterType, Severity

from .models import Alert, Disaster, SafetyGuide


class DisasterModelTests(TestCase):
    def make_disaster(self, **overrides):
        data = {
            "name": "Flood in Ludhiana",
            "disaster_type": DisasterType.FLOOD,
            "district": "ludhiana",
            "location": "Main city",
            "description": "Heavy rain",
        }
        data.update(overrides)
        return Disaster.objects.create(**data)

    def test_defaults_and_str(self):
        disaster = self.make_disaster()
        self.assertEqual(disaster.status, DisasterStatus.ACTIVE)
        self.assertEqual(disaster.severity, Severity.MEDIUM)
        self.assertIsNone(disaster.start_date)
        self.assertEqual(str(disaster), "Flood in Ludhiana")

    def test_newest_first_ordering(self):
        older = self.make_disaster(name="Older")
        newer = self.make_disaster(name="Newer")
        self.assertEqual(list(Disaster.objects.all()), [newer, older])

    def test_status_and_severity_choices_are_frozen(self):
        self.assertEqual(
            [value for value, _label in DisasterStatus.choices], ["active", "resolved"]
        )
        self.assertEqual(
            [value for value, _label in Severity.choices],
            ["low", "medium", "high", "critical"],
        )


class AlertModelTests(TestCase):
    def setUp(self):
        self.disaster = Disaster.objects.create(
            name="Cyclone", disaster_type=DisasterType.CYCLONE, district="gurdaspur"
        )

    def test_alert_links_to_disaster_and_cascades(self):
        alert = Alert.objects.create(
            disaster=self.disaster,
            title="Evacuate low-lying areas",
            message="Move to the shelter",
            instructions="Follow the evacuation route.",
            affected_location="Low-lying wards",
            severity=Severity.HIGH,
        )
        self.assertEqual(alert.disaster, self.disaster)
        self.assertEqual(list(self.disaster.alerts.all()), [alert])
        self.disaster.delete()
        self.assertFalse(Alert.objects.filter(pk=alert.pk).exists())

    def test_alert_defaults_and_newest_first(self):
        old = Alert.objects.create(
            disaster=self.disaster, title="Old", message="m", instructions="Wait.", severity=Severity.LOW
        )
        new = Alert.objects.create(
            disaster=self.disaster, title="New", message="m", instructions="Leave now.",
            severity=Severity.CRITICAL
        )
        self.assertEqual(old.status, DisasterStatus.ACTIVE)
        self.assertEqual(list(Alert.objects.all()), [new, old])


class SafetyGuideModelTests(TestCase):
    def test_guide_creation_str_and_auto_slug(self):
        guide = SafetyGuide.objects.create(
            title="Before a flood",
            disaster_type=DisasterType.FLOOD,
            content="Keep documents dry.",
        )
        self.assertEqual(str(guide), "Before a flood")
        self.assertEqual(guide.slug, "before-a-flood")
        self.assertEqual(SafetyGuide.objects.count(), 1)

    def test_slug_is_unique_even_for_same_title(self):
        first = SafetyGuide.objects.create(title="Earthquake kit", disaster_type=DisasterType.EARTHQUAKE, content="a")
        second = SafetyGuide.objects.create(title="Earthquake kit", disaster_type=DisasterType.EARTHQUAKE, content="b")
        self.assertEqual(first.slug, "earthquake-kit")
        self.assertEqual(second.slug, "earthquake-kit-2")

    def test_explicit_slug_is_preserved(self):
        guide = SafetyGuide.objects.create(
            title="Custom", disaster_type=DisasterType.FIRE, content="c", slug="my-own-slug"
        )
        self.assertEqual(guide.slug, "my-own-slug")


class DisasterAdminTests(TestCase):
    def test_models_are_registered_with_list_options(self):
        for model in (Disaster, Alert, SafetyGuide):
            self.assertTrue(admin.site.is_registered(model))
            model_admin = admin.site._registry[model]
            self.assertTrue(model_admin.list_display)
            self.assertTrue(model_admin.list_filter)
            self.assertTrue(model_admin.search_fields)
        self.assertEqual(
            admin.site._registry[SafetyGuide].prepopulated_fields, {"slug": ("title",)}
        )
