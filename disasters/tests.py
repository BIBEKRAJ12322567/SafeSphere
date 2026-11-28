from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from config.choices import (
    AlertStatus,
    CheckInStatus,
    ContactCategory,
    DisasterStatus,
    DisasterType,
    HelpRequestStatus,
    Severity,
)

from .models import (
    Alert,
    ChecklistItem,
    Disaster,
    EmergencyContact,
    RecoveryUpdate,
    SafetyCheckIn,
    SafetyGuide,
    UserChecklistProgress,
)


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


class ShouldTierModelTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username="member", password="SafePass123!")
        self.guide = SafetyGuide.objects.create(
            title="Flood guide", disaster_type=DisasterType.FLOOD, content="Stay safe"
        )
        self.disaster = Disaster.objects.create(
            name="Flood", disaster_type=DisasterType.FLOOD, district="ludhiana"
        )

    def test_checklist_item_belongs_to_guide(self):
        item = ChecklistItem.objects.create(guide=self.guide, title="Store water")
        self.assertEqual(item.guide, self.guide)
        self.assertIn(item, self.guide.checklist_items.all())
        self.assertIn("Flood guide", str(item))

    def test_one_progress_row_per_user_and_item(self):
        item = ChecklistItem.objects.create(guide=self.guide, title="Store water")
        UserChecklistProgress.objects.create(user=self.user, item=item)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UserChecklistProgress.objects.create(user=self.user, item=item)

    def test_contact_phone_is_validated(self):
        from django.core.exceptions import ValidationError

        contact = EmergencyContact(
            user=self.user, name="Police", phone="123", category=ContactCategory.POLICE
        )
        with self.assertRaises(ValidationError):
            contact.full_clean()

    def test_one_checkin_per_user_per_disaster(self):
        SafetyCheckIn.objects.create(
            user=self.user, disaster=self.disaster, status=CheckInStatus.SAFE
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                SafetyCheckIn.objects.create(user=self.user, disaster=self.disaster)

    def test_checkin_defaults_and_recovery_update_ordering(self):
        checkin = SafetyCheckIn.objects.create(user=self.user, disaster=self.disaster)
        self.assertEqual(checkin.status, CheckInStatus.SAFE)
        old = RecoveryUpdate.objects.create(
            disaster=self.disaster, title="Old", message="m"
        )
        new = RecoveryUpdate.objects.create(
            disaster=self.disaster, title="New", message="m"
        )
        self.assertEqual(list(RecoveryUpdate.objects.all()), [new, old])


class Phase8ShouldBase(TestCase):
    def setUp(self):
        self.client.raise_request_exception = False
        User = get_user_model()
        self.citizen = User.objects.create_user(username="citizen", password="SafePass123!")
        self.other = User.objects.create_user(username="other", password="SafePass123!")
        self.admin = User.objects.create_user(
            username="staffadmin", password="SafePass123!", is_staff=True
        )
        call_command("setup_groups", verbosity=0)
        self.admin.groups.add(Group.objects.get(name="Admin"))
        self.guide = SafetyGuide.objects.create(
            title="Flood guide", disaster_type=DisasterType.FLOOD, content="Stay safe"
        )
        self.item1 = ChecklistItem.objects.create(guide=self.guide, title="Store water", sort_order=1)
        self.item2 = ChecklistItem.objects.create(guide=self.guide, title="Keep documents dry", sort_order=2)
        self.active = Disaster.objects.create(
            name="Active flood", disaster_type=DisasterType.FLOOD, district="ludhiana"
        )

    def contact_payload(self, **overrides):
        data = {
            "user": self.admin.pk,
            "name": "Police control room",
            "phone": "9876543210",
            "category": ContactCategory.POLICE,
            "description": "Emergency police line",
        }
        data.update(overrides)
        return data

    def recovery_payload(self, **overrides):
        data = {"disaster": self.active.pk, "title": "Relief camp open", "message": "Camp at school"}
        data.update(overrides)
        return data


class Phase8ChecklistTests(Phase8ShouldBase):
    def test_login_required_and_tick_untick(self):
        url = reverse("disasters:checklist")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.citizen)
        response = self.client.post(url, {"item_id": self.item1.pk})
        self.assertRedirects(response, url)
        self.assertTrue(
            UserChecklistProgress.objects.filter(user=self.citizen, item=self.item1).exists()
        )
        page = self.client.get(url)
        self.assertEqual(page.context["done"], 1)
        self.assertEqual(page.context["total"], 2)
        self.assertEqual(page.context["percent"], 50)

        self.client.post(url, {"item_id": self.item1.pk})
        self.assertFalse(UserChecklistProgress.objects.exists())


class Phase8ContactTests(Phase8ShouldBase):
    def test_login_required_and_grouped_list(self):
        url = reverse("disasters:contact_list")
        self.assertEqual(self.client.get(url).status_code, 302)
        EmergencyContact.objects.create(
            user=self.admin, name="Fire", phone="9876543210", category=ContactCategory.FIRE
        )
        self.client.force_login(self.citizen)
        page = self.client.get(url)
        self.assertContains(page, "Fire")
        self.assertNotContains(page, "New contact")
        self.assertFalse(page.context["can_edit"])

    def test_admin_crud_and_invalid_phone(self):
        self.client.force_login(self.admin)
        create_url = reverse("disasters:contact_create")
        response = self.client.post(create_url, self.contact_payload(), follow=True)
        self.assertContains(response, "created")
        contact = EmergencyContact.objects.get(name="Police control room")
        self.client.post(
            reverse("disasters:contact_update", args=[contact.pk]),
            self.contact_payload(name="Police HQ"),
        )
        contact.refresh_from_db()
        self.assertEqual(contact.name, "Police HQ")
        bad = self.client.post(create_url, self.contact_payload(name="Bad", phone="123"))
        self.assertEqual(bad.status_code, 200)
        self.assertFalse(EmergencyContact.objects.filter(name="Bad").exists())
        delete_url = reverse("disasters:contact_delete", args=[contact.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 200)
        self.client.post(delete_url)
        self.assertFalse(EmergencyContact.objects.filter(pk=contact.pk).exists())

    def test_citizen_cannot_edit(self):
        self.client.force_login(self.citizen)
        for name in ("contact_create",):
            self.assertEqual(self.client.get(reverse(f"disasters:{name}")).status_code, 403)
        contact = EmergencyContact.objects.create(
            user=self.admin, name="Fire", phone="9876543210", category=ContactCategory.FIRE
        )
        for name, args in (("contact_update", [contact.pk]), ("contact_delete", [contact.pk])):
            self.assertEqual(
                self.client.get(reverse(f"disasters:{name}", args=args)).status_code, 403
            )

    def test_citizen_and_volunteer_get_403_on_contact_create_update_delete(self):
        User = get_user_model()
        contact = EmergencyContact.objects.create(
            user=self.admin, name="Police", phone="9876543210", category=ContactCategory.POLICE
        )
        volunteer = User.objects.create_user(username="helper", password="SafePass123!")
        volunteer.groups.add(Group.objects.get(name="Volunteer"))

        create_url = reverse("disasters:contact_create")
        update_url = reverse("disasters:contact_update", args=[contact.pk])
        delete_url = reverse("disasters:contact_delete", args=[contact.pk])
        for user in (self.citizen, volunteer):
            self.client.force_login(user)
            self.assertEqual(self.client.get(create_url).status_code, 403)
            self.assertEqual(
                self.client.post(create_url, self.contact_payload()).status_code, 403
            )
            self.assertEqual(self.client.get(update_url).status_code, 403)
            self.assertEqual(
                self.client.post(update_url, self.contact_payload()).status_code, 403
            )
            self.assertEqual(self.client.get(delete_url).status_code, 403)
            self.assertEqual(self.client.post(delete_url).status_code, 403)
        self.assertTrue(EmergencyContact.objects.filter(pk=contact.pk).exists())


class Phase8CheckInTests(Phase8ShouldBase):
    def test_login_required_and_no_active_disaster(self):
        url = reverse("disasters:check_in")
        self.assertEqual(self.client.get(url).status_code, 302)
        Disaster.objects.all().update(status=DisasterStatus.RESOLVED)
        self.client.force_login(self.citizen)
        page = self.client.get(url)
        self.assertContains(page, "Check-in is unavailable")
        self.assertFalse(page.context["active_disasters"])

    def test_update_or_create_safe_and_need_help(self):
        self.client.force_login(self.citizen)
        url = reverse("disasters:check_in")
        self.client.post(
            url, {"disaster": self.active.pk, "status": CheckInStatus.SAFE, "note": "ok"}
        )
        self.assertEqual(SafetyCheckIn.objects.filter(user=self.citizen).count(), 1)
        self.client.post(
            url,
            {"disaster": self.active.pk, "status": CheckInStatus.NEED_HELP, "note": "help"},
        )
        self.assertEqual(SafetyCheckIn.objects.filter(user=self.citizen).count(), 1)
        checkin = SafetyCheckIn.objects.get(user=self.citizen)
        self.assertEqual(checkin.status, CheckInStatus.NEED_HELP)
        self.assertEqual(checkin.note, "help")

    def test_admin_counts_on_checkin_page_and_dashboard(self):
        SafetyCheckIn.objects.create(
            user=self.citizen, disaster=self.active, status=CheckInStatus.SAFE
        )
        SafetyCheckIn.objects.create(
            user=self.other, disaster=self.active, status=CheckInStatus.NEED_HELP
        )
        self.client.force_login(self.admin)
        page = self.client.get(reverse("disasters:check_in"))
        self.assertContains(page, "Need Help")
        dashboard = self.client.get(reverse("core:dashboard"))
        self.assertContains(dashboard, "Check-ins per disaster")
        self.assertContains(dashboard, "1 Need Help")


class Phase8RecoveryTests(Phase8ShouldBase):
    def test_public_list_and_detail_show_newest_first(self):
        RecoveryUpdate.objects.create(disaster=self.active, title="First", message="m")
        RecoveryUpdate.objects.create(disaster=self.active, title="Second", message="m")
        listing = self.client.get(reverse("disasters:recovery_list"))
        self.assertEqual(listing.status_code, 200)
        self.assertEqual([u.title for u in listing.context["updates"]], ["Second", "First"])
        detail = self.client.get(reverse("disasters:disaster_detail", args=[self.active.pk]))
        self.assertContains(detail, "Recovery updates")
        self.assertContains(detail, "Second")
        self.client.force_login(self.citizen)
        self.assertContains(
            self.client.get(reverse("core:dashboard")), "Latest recovery updates"
        )

    def test_admin_crud_and_citizen_refused(self):
        create_url = reverse("disasters:recovery_create")
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get(create_url).status_code, 403)

        self.client.force_login(self.admin)
        response = self.client.post(create_url, self.recovery_payload(), follow=True)
        self.assertContains(response, "published")
        update = RecoveryUpdate.objects.get(title="Relief camp open")
        self.client.post(
            reverse("disasters:recovery_update", args=[update.pk]),
            self.recovery_payload(title="Camp moved"),
        )
        update.refresh_from_db()
        self.assertEqual(update.title, "Camp moved")
        delete_url = reverse("disasters:recovery_delete", args=[update.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 200)
        self.client.post(delete_url)
        self.assertFalse(RecoveryUpdate.objects.filter(pk=update.pk).exists())

    def test_contact_delete_permission_does_not_allow_recovery_delete(self):
        User = get_user_model()
        user = User.objects.create_user(username="contacteditor", password="SafePass123!")
        contact_permission = Permission.objects.get(
            content_type__app_label="disasters", codename="delete_emergencycontact"
        )
        user.user_permissions.add(contact_permission)
        update = RecoveryUpdate.objects.create(
            disaster=self.active, title="Protected", message="m"
        )

        self.client.force_login(user)
        self.assertTrue(user.has_perm("disasters.delete_emergencycontact"))
        self.assertFalse(user.has_perm("disasters.delete_recoveryupdate"))
        url = reverse("disasters:recovery_delete", args=[update.pk])
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertTrue(RecoveryUpdate.objects.filter(pk=update.pk).exists())
