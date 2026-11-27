from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from config.choices import AlertStatus, DisasterStatus, DisasterType, Severity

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


class Phase5PublicAccessTests(TestCase):
    def setUp(self):
        self.flood = Disaster.objects.create(
            name="Flood", disaster_type=DisasterType.FLOOD, district="ludhiana"
        )
        self.fire = Disaster.objects.create(
            name="Fire", disaster_type=DisasterType.FIRE, district="patiala"
        )
        self.guide = SafetyGuide.objects.create(
            title="Earthquake kit",
            disaster_type=DisasterType.EARTHQUAKE,
            content="Store water and a torch.",
        )

    def make_alert(self, title, disaster=None, status=AlertStatus.ACTIVE, severity=Severity.HIGH):
        return Alert.objects.create(
            disaster=disaster or self.flood,
            title=title,
            message="Take shelter.",
            instructions="Follow officials.",
            severity=severity,
            status=status,
        )

    def test_public_disaster_list_and_detail(self):
        response = self.client.get(reverse("disasters:disaster_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Flood")
        detail = self.client.get(reverse("disasters:disaster_detail", args=[self.flood.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "Flood")

    def test_unknown_disaster_and_alert_render_custom_404(self):
        for name, args in (("disaster_detail", [9999]), ("alert_detail", [9999])):
            response = self.client.get(reverse(f"disasters:{name}", args=args))
            self.assertEqual(response.status_code, 404)
            self.assertTemplateUsed(response, "404.html")

    def test_alert_list_hides_resolved_by_default_but_keeps_history(self):
        active = self.make_alert("Active one")
        resolved = self.make_alert("Resolved one", status=AlertStatus.RESOLVED)
        default = self.client.get(reverse("disasters:alert_list"))
        self.assertContains(default, active.title)
        self.assertNotContains(default, resolved.title)
        history = self.client.get(reverse("disasters:alert_list"), {"status": "resolved"})
        self.assertContains(history, resolved.title)
        self.assertNotContains(history, active.title)
        all_alerts = self.client.get(reverse("disasters:alert_list"), {"status": "all"})
        self.assertContains(all_alerts, active.title)
        self.assertContains(all_alerts, resolved.title)

    def test_alert_filter_by_disaster_type(self):
        self.make_alert("Flood alert", disaster=self.flood)
        self.make_alert("Fire alert", disaster=self.fire)
        response = self.client.get(
            reverse("disasters:alert_list"), {"disaster_type": DisasterType.FIRE}
        )
        self.assertContains(response, "Fire alert")
        self.assertNotContains(response, "Flood alert")

    def test_alert_list_pagination_is_ten_per_page(self):
        for index in range(12):
            self.make_alert(f"Alert {index}")
        first = self.client.get(reverse("disasters:alert_list"))
        self.assertEqual(len(first.context["page_obj"].object_list), 10)
        self.assertTrue(first.context["page_obj"].has_next())
        second = self.client.get(reverse("disasters:alert_list"), {"page": 2})
        self.assertEqual(len(second.context["page_obj"].object_list), 2)

    def test_disaster_and_guide_lists_are_also_ten_per_page(self):
        for index in range(12):
            Disaster.objects.create(
                name=f"Extra disaster {index}",
                disaster_type=DisasterType.FLOOD,
                district="moga",
            )
        disaster_page = self.client.get(reverse("disasters:disaster_list"))
        self.assertEqual(len(disaster_page.context["page_obj"].object_list), 10)
        self.assertTrue(disaster_page.context["page_obj"].has_next())

        for index in range(12):
            SafetyGuide.objects.create(
                title=f"Extra guide {index}",
                disaster_type=DisasterType.FIRE,
                content="Content",
            )
        guide_page = self.client.get(reverse("disasters:guide_list"))
        self.assertEqual(len(guide_page.context["page_obj"].object_list), 10)
        self.assertTrue(guide_page.context["page_obj"].has_next())

    def test_alert_detail_renders_instructions(self):
        alert = self.make_alert("Detailed alert")
        response = self.client.get(reverse("disasters:alert_detail", args=[alert.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Instructions")
        self.assertContains(response, "Follow officials.")

    def test_guide_search_type_filter_and_slug_detail(self):
        listing = self.client.get(reverse("disasters:guide_list"))
        self.assertContains(listing, "Earthquake kit")
        search = self.client.get(reverse("disasters:guide_list"), {"q": "water"})
        self.assertContains(search, "Earthquake kit")
        empty = self.client.get(reverse("disasters:guide_list"), {"type": DisasterType.FLOOD})
        self.assertContains(empty, "No guides available")
        detail = self.client.get(reverse("disasters:guide_detail", args=[self.guide.slug]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "Store water and a torch.")
        missing = self.client.get(reverse("disasters:guide_detail", args=["no-such-guide"]))
        self.assertEqual(missing.status_code, 404)
        self.assertTemplateUsed(missing, "404.html")


class Phase5BannerTests(TestCase):
    def setUp(self):
        self.disaster = Disaster.objects.create(
            name="Flood", disaster_type=DisasterType.FLOOD, district="ludhiana"
        )

    def make_alert(self, title, severity, status=AlertStatus.ACTIVE):
        return Alert.objects.create(
            disaster=self.disaster,
            title=title,
            message="Message",
            instructions="Instructions",
            severity=severity,
            status=status,
        )

    def test_only_critical_active_alerts_appear_in_banner(self):
        critical = self.make_alert("Critical flood", Severity.CRITICAL)
        self.make_alert("Resolved critical", Severity.CRITICAL, AlertStatus.RESOLVED)
        self.make_alert("High alert", Severity.HIGH)
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "CRITICAL ALERT")
        self.assertContains(response, critical.title)
        self.assertNotContains(response, "Resolved critical")
        self.assertNotContains(response, "High alert")

    def test_dismissal_is_post_only_and_session_scoped(self):
        alert = self.make_alert("Dismiss me", Severity.CRITICAL)
        url = reverse("disasters:alert_dismiss")
        self.assertEqual(self.client.get(url).status_code, 405)
        response = self.client.post(url, {"alert_id": alert.pk, "next": "/alerts/"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/alerts/")
        self.assertIn(alert.pk, self.client.session["dismissed_alert_ids"])
        self.assertNotContains(self.client.get(reverse("core:home")), alert.title)
        fresh_client = Client()
        self.assertContains(fresh_client.get(reverse("core:home")), alert.title)

    def test_unsafe_next_is_ignored(self):
        response = self.client.post(
            reverse("disasters:alert_dismiss"),
            {"alert_id": "1", "next": "https://evil.example/"},
        )
        self.assertEqual(response.url, reverse("core:home"))


class Phase5AdminCRUDTests(TestCase):
    def setUp(self):
        self.client.raise_request_exception = False
        User = get_user_model()
        self.citizen = User.objects.create_user(username="citizen", password="SafePass123!")
        self.admin = User.objects.create_user(
            username="staffadmin", password="SafePass123!", is_staff=True
        )
        call_command("setup_groups", verbosity=0)
        self.admin.groups.add(Group.objects.get(name="Admin"))
        self.disaster = Disaster.objects.create(
            name="Flood", disaster_type=DisasterType.FLOOD, district="ludhiana"
        )

    def disaster_payload(self, **overrides):
        data = {
            "name": "New cyclone",
            "disaster_type": DisasterType.CYCLONE,
            "district": "gurdaspur",
            "location": "Coast",
            "description": "Strong winds",
            "severity": Severity.HIGH,
            "status": DisasterStatus.ACTIVE,
            "start_date": "",
            "end_date": "",
        }
        data.update(overrides)
        return data

    def alert_payload(self, **overrides):
        data = {
            "disaster": self.disaster.pk,
            "title": "New alert",
            "message": "Please evacuate",
            "affected_location": "Low area",
            "instructions": "Move to higher ground",
            "severity": Severity.CRITICAL,
            "status": AlertStatus.ACTIVE,
        }
        data.update(overrides)
        return data

    def test_anonymous_admin_pages_redirect_to_login(self):
        for name in ("disaster_create", "alert_create"):
            response = self.client.get(reverse(f"disasters:{name}"))
            self.assertEqual(response.status_code, 302)
            self.assertIn("/accounts/login/", response.url)

    def test_citizen_has_no_admin_buttons_and_gets_403(self):
        self.client.force_login(self.citizen)
        for name in ("disaster_create", "alert_create"):
            self.assertEqual(self.client.get(reverse(f"disasters:{name}")).status_code, 403)
        listing = self.client.get(reverse("disasters:disaster_list"))
        self.assertNotContains(listing, "New disaster")

    def test_admin_can_create_edit_and_delete_disaster(self):
        self.client.force_login(self.admin)
        create_url = reverse("disasters:disaster_create")
        self.assertEqual(self.client.get(create_url).status_code, 200)
        response = self.client.post(create_url, self.disaster_payload())
        created = Disaster.objects.get(name="New cyclone")
        self.assertRedirects(
            response, reverse("disasters:disaster_detail", args=[created.pk])
        )

        update_url = reverse("disasters:disaster_update", args=[created.pk])
        self.assertEqual(self.client.get(update_url).status_code, 200)
        self.client.post(update_url, self.disaster_payload(name="Renamed cyclone"))
        created.refresh_from_db()
        self.assertEqual(created.name, "Renamed cyclone")

        delete_url = reverse("disasters:disaster_delete", args=[created.pk])
        confirm = self.client.get(delete_url)
        self.assertEqual(confirm.status_code, 200)
        self.assertTrue(Disaster.objects.filter(pk=created.pk).exists())
        response = self.client.post(delete_url)
        self.assertRedirects(response, reverse("disasters:disaster_list"))
        self.assertFalse(Disaster.objects.filter(pk=created.pk).exists())

    def test_admin_can_create_edit_and_delete_alert(self):
        self.client.force_login(self.admin)
        create_url = reverse("disasters:alert_create")
        response = self.client.post(create_url, self.alert_payload())
        created = Alert.objects.get(title="New alert")
        self.assertRedirects(response, reverse("disasters:alert_detail", args=[created.pk]))

        update_url = reverse("disasters:alert_update", args=[created.pk])
        self.client.post(update_url, self.alert_payload(title="Updated alert"))
        created.refresh_from_db()
        self.assertEqual(created.title, "Updated alert")

        delete_url = reverse("disasters:alert_delete", args=[created.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 200)
        self.client.post(delete_url)
        self.assertFalse(Alert.objects.filter(pk=created.pk).exists())

    def test_invalid_form_shows_errors_and_saves_nothing(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("disasters:disaster_create"), self.disaster_payload(name="")
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Disaster.objects.filter(name="New cyclone").exists())
