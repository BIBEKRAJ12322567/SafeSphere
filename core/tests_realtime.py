from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from config.choices import (
    CheckInStatus,
    DisasterType,
    EmergencyReportStatus,
    ResourceAvailability,
    ResourceType,
    Severity,
)
from core.models import Notification, notify_user
from core.weather import compute_advisory, fetch_district_weather
from disasters.models import Disaster, MissingPerson, SafetyCheckIn
from reports.models import EmergencyReport, HelpRequest
from resources.models import Resource

User = get_user_model()


class RealLifeFeaturesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_groups")
        cls.citizen = User.objects.create_user(username="cit1", password="Password123!")
        cls.admin = User.objects.create_superuser(
            username="adm1", email="adm1@example.com", password="Password123!"
        )
        from django.contrib.auth.models import Group

        cls.citizen.groups.add(Group.objects.get(name="Citizen"))
        cls.admin.groups.add(Group.objects.get(name="Admin"))

        cls.resource = Resource.objects.create(
            name="Central Relief Camp",
            resource_type=ResourceType.SHELTER,
            district="ludhiana",
            address="Model Town",
            contact_number="+919876543210",
            capacity=4,
            occupied_capacity=2,
        )
        cls.disaster = Disaster.objects.create(
            name="Sutlej Flood",
            disaster_type=DisasterType.FLOOD,
            district="ludhiana",
        )
        cls.report = EmergencyReport.objects.create(
            reporter=cls.citizen,
            title="Water rising fast",
            disaster_type=DisasterType.FLOOD,
            district="ludhiana",
            location="Near Bridge",
            description="Need boat",
            severity=Severity.CRITICAL,
            contact_phone="+919811112222",
            is_sos=True,
        )
        cls.help_req = HelpRequest.objects.create(
            requester=cls.citizen,
            category="food",
            description="Need food packets",
            location="Sector 4",
            district="ludhiana",
            severity=Severity.HIGH,
        )

    def setUp(self):
        # Weather results are cached for 15 minutes. Start and end every test
        # with an empty cache so results do not depend on test order.
        cache.clear()
        self.addCleanup(cache.clear)

    def test_shelter_occupancy_adjust_and_permissions(self):
        url = reverse("resources:resource_adjust_occupancy", kwargs={"pk": self.resource.pk})
        self.client.force_login(self.citizen)
        resp = self.client.post(url, {"action": "inc"})
        self.assertEqual(resp.status_code, 404)

        self.client.force_login(self.admin)
        self.client.post(url, {"action": "inc"})
        self.resource.refresh_from_db()
        self.assertEqual(self.resource.occupied_capacity, 3)
        self.assertEqual(self.resource.availability_status, ResourceAvailability.LIMITED)

        self.client.post(url, {"action": "inc"})
        self.resource.refresh_from_db()
        self.assertEqual(self.resource.occupied_capacity, 4)
        self.assertEqual(self.resource.availability_status, ResourceAvailability.FULL)

        self.client.post(url, {"action": "dec"})
        self.resource.refresh_from_db()
        self.assertEqual(self.resource.occupied_capacity, 3)

    def test_live_map_and_privacy_safe_json(self):
        self.assertEqual(self.client.get(reverse("core:live_map")).status_code, 200)
        resp = self.client.get(reverse("core:live_map_data"))
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(len(payload["resources"]) >= 1)
        self.assertTrue(len(payload["reports"]) >= 1)
        self.assertNotIn("+919811112222", resp.content.decode())

    def test_weather_advisory_thresholds_and_offline_fallback(self):
        self.assertEqual(compute_advisory(30, 20, 10)[1], "danger")
        self.assertEqual(compute_advisory(43, 0, 10)[1], "danger")
        self.assertEqual(compute_advisory(30, 0, 50)[1], "warning")
        self.assertEqual(compute_advisory(28, 0, 10)[1], "success")

        with patch("core.weather.urllib.request.urlopen", side_effect=OSError("offline")):
            data = fetch_district_weather("ludhiana")
            self.assertFalse(data["available"])

    def test_notifications_flow_and_report_trigger(self):
        self.client.force_login(self.admin)
        self.client.post(
            reverse("reports:report_status", kwargs={"pk": self.report.pk}),
            {"status": EmergencyReportStatus.UNDER_REVIEW},
        )
        self.assertTrue(Notification.objects.filter(recipient=self.citizen, is_read=False).exists())

        self.client.force_login(self.citizen)
        count_resp = self.client.get(reverse("core:notification_unread_count"))
        self.assertEqual(count_resp.json()["unread_count"], 1)

        self.assertEqual(self.client.get(reverse("core:notification_list")).status_code, 200)
        self.client.post(reverse("core:notification_mark_all"))
        self.assertEqual(
            self.client.get(reverse("core:notification_unread_count")).json()["unread_count"], 0
        )

    def test_csv_exports_and_emergency_card(self):
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get(reverse("reports:report_export_csv")).status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:emergency_card")).status_code, 200)

        self.client.force_login(self.admin)
        csv_resp = self.client.get(reverse("reports:report_export_csv"))
        self.assertEqual(csv_resp.status_code, 200)
        self.assertEqual(csv_resp["Content-Type"], "text/csv")
        self.assertIn("Water rising fast", csv_resp.content.decode())

        help_csv = self.client.get(reverse("reports:help_export_csv"))
        self.assertEqual(help_csv.status_code, 200)
        self.assertIn("Sector 4", help_csv.content.decode())

    def test_person_finder_and_missing_person_flow(self):
        SafetyCheckIn.objects.create(
            user=self.citizen, disaster=self.disaster, status=CheckInStatus.SAFE
        )
        resp = self.client.get(reverse("disasters:person_finder"), {"q": "cit1"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "cit1")

        self.client.force_login(self.citizen)
        self.client.post(
            reverse("disasters:missing_person_create"),
            {
                "full_name": "Rohan Singh",
                "age": 12,
                "district": "ludhiana",
                "last_seen_location": "Bus Stand",
                "description": "Blue jacket",
                "contact_phone": "+919876543211",
            },
        )
        mp = MissingPerson.objects.get(full_name="Rohan Singh")
        self.assertFalse(mp.is_found)
        self.client.post(reverse("disasters:missing_person_found", kwargs={"pk": mp.pk}))
        mp.refresh_from_db()
        self.assertTrue(mp.is_found)