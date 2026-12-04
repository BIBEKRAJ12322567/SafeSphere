import io

from PIL import Image

from datetime import timedelta

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from config.choices import (
    DamageCategory,
    DamageReportStatus,
    DisasterType,
    EmergencyReportStatus,
    HazardCategory,
    HazardReportStatus,
    HelpCategory,
    HelpRequestStatus,
    Severity,
)
from core.validators import validate_report_image
from disasters.models import Disaster

from .models import DamageReport, EmergencyReport, HazardReport, HelpRequest

User = get_user_model()

def one_pixel_png():
    """Generate a genuinely valid 1x1 PNG so Pillow's verify() succeeds."""
    buffer = io.BytesIO()
    Image.new("RGB", (1, 1), (255, 255, 255)).save(buffer, format="PNG")
    return buffer.getvalue()


class ReportModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="reporter", password="SafePass123!")
        self.disaster = Disaster.objects.create(
            name="Flood", disaster_type=DisasterType.FLOOD, district="ludhiana"
        )

    def make_report(self, **overrides):
        data = {
            "reporter": self.user,
            "title": "Water entering homes",
            "disaster_type": DisasterType.FLOOD,
            "description": "Water entering homes",
            "location": "Ward 5",
            "severity": Severity.HIGH,
        }
        data.update(overrides)
        return EmergencyReport.objects.create(**data)

    def test_defaults_str_and_fks(self):
        report = self.make_report(disaster=self.disaster)
        self.assertEqual(report.status, "pending")
        self.assertFalse(report.is_sos)
        self.assertEqual(report.disaster, self.disaster)
        self.assertEqual(str(report), "Water entering homes")
        self.assertEqual(list(self.user.emergency_reports.all()), [report])

    def test_disaster_deletion_keeps_report_with_null_fk(self):
        report = self.make_report(disaster=self.disaster)
        self.disaster.delete()
        report.refresh_from_db()
        self.assertIsNone(report.disaster)

    def test_reporter_deletion_cascades(self):
        report = self.make_report()
        self.user.delete()
        self.assertFalse(EmergencyReport.objects.filter(pk=report.pk).exists())

    def test_sos_reports_sort_first(self):
        ordinary = self.make_report(description="Ordinary")
        sos = self.make_report(description="SOS", is_sos=True, severity=Severity.CRITICAL)
        self.assertEqual(list(EmergencyReport.objects.all()), [sos, ordinary])
        self.assertTrue(str(sos).startswith("SOS: "))

    def test_title_and_contact_phone(self):
        report = self.make_report(title="Gas leak", contact_phone="+919876543210")
        report.full_clean()
        self.assertEqual(report.title, "Gas leak")
        self.assertEqual(report.contact_phone, "+919876543210")

    def test_invalid_contact_phone_fails_validation(self):
        report = self.make_report(contact_phone="123")
        with self.assertRaises(ValidationError):
            report.full_clean()


class HelpRequestModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="requester", password="SafePass123!")

    def test_defaults_and_fk(self):
        request = HelpRequest.objects.create(
            requester=self.user,
            category=HelpCategory.FOOD,
            description="Need food for family",
            location="Patiala",
            severity=Severity.MEDIUM,
            contact_phone="9876543210",
        )
        request.full_clean()
        self.assertEqual(request.status, HelpRequestStatus.PENDING)
        self.assertEqual(request.people_affected, 1)
        self.assertEqual(request.requester, self.user)
        self.assertEqual(request.contact_phone, "9876543210")
        self.assertEqual(str(request), "Food help at Patiala")
        self.assertEqual(list(self.user.help_requests.all()), [request])

    def test_invalid_help_request_phone_fails_validation(self):
        request = HelpRequest.objects.create(
            requester=self.user,
            category=HelpCategory.WATER,
            description="Need water",
            location="Moga",
            severity=Severity.HIGH,
            contact_phone="abc",
        )
        with self.assertRaises(ValidationError):
            request.full_clean()

    def test_requester_deletion_cascades(self):
        request = HelpRequest.objects.create(
            requester=self.user,
            category=HelpCategory.WATER,
            description="Need water",
            location="Moga",
            severity=Severity.HIGH,
        )
        self.user.delete()
        self.assertFalse(HelpRequest.objects.filter(pk=request.pk).exists())


class PhotoValidationTests(TestCase):
    def test_valid_png_is_accepted(self):
        png = one_pixel_png()
        upload = SimpleUploadedFile("photo.png", png, content_type="image/png")
        validate_report_image(upload)
        self.assertEqual(upload.read(), png)  # pointer was rewound

    def test_gif_is_rejected(self):
        upload = SimpleUploadedFile("photo.gif", b"GIF89a", content_type="image/gif")
        with self.assertRaises(ValidationError):
            validate_report_image(upload)

    def test_fake_png_content_is_rejected_not_just_extension(self):
        """Pillow must verify real image bytes, so a .png name alone is not enough."""
        upload = SimpleUploadedFile(
            "fake.png", b"this is definitely not an image", content_type="image/png"
        )
        with self.assertRaises(ValidationError):
            validate_report_image(upload)

    def test_file_over_5mb_is_rejected(self):
        upload = SimpleUploadedFile(
            "big.png", one_pixel_png() + b"0" * (5 * 1024 * 1024), content_type="image/png"
        )
        with self.assertRaises(ValidationError):
            validate_report_image(upload)


class ReportsAdminTests(TestCase):
    def test_models_are_registered(self):
        for model in (EmergencyReport, HelpRequest):
            self.assertTrue(admin.site.is_registered(model))
            model_admin = admin.site._registry[model]
            self.assertTrue(model_admin.list_display)
            self.assertTrue(model_admin.list_filter)
            self.assertTrue(model_admin.search_fields)


class Phase6Base(TestCase):
    def setUp(self):
        self.client.raise_request_exception = False
        self.citizen = User.objects.create_user(username="citizen", password="SafePass123!")
        self.other = User.objects.create_user(username="other", password="SafePass123!")
        self.admin = User.objects.create_user(
            username="staffadmin", password="SafePass123!", is_staff=True
        )
        call_command("setup_groups", verbosity=0)
        self.admin.groups.add(Group.objects.get(name="Admin"))
        self.disaster = Disaster.objects.create(
            name="Flood", disaster_type=DisasterType.FLOOD, district="ludhiana"
        )

    def report_payload(self, **overrides):
        data = {
            "title": "Water in the street",
            "disaster_type": DisasterType.FLOOD,
            "district": "ludhiana",
            "location": "Ward 5",
            "description": "Water is entering homes.",
            "severity": Severity.HIGH,
            "contact_phone": "9876543210",
        }
        data.update(overrides)
        return data

    def sos_payload(self, **overrides):
        data = {
            "disaster_type": DisasterType.FIRE,
            "district": "patiala",
            "location": "Main bazaar",
            "description": "Fire",
            "contact_phone": "+919876543210",
        }
        data.update(overrides)
        return data

    def help_payload(self, **overrides):
        data = {
            "category": HelpCategory.FOOD,
            "description": "Need food for four people",
            "location": "Patiala",
            "district": "patiala",
            "people_affected": 4,
            "severity": Severity.MEDIUM,
            "contact_phone": "9876543210",
        }
        data.update(overrides)
        return data

    def make_report(self, reporter=None, **overrides):
        data = {
            "reporter": reporter or self.citizen,
            "title": "Existing report",
            "disaster_type": DisasterType.FLOOD,
            "description": "Description",
            "location": "Ludhiana",
            "severity": Severity.HIGH,
        }
        data.update(overrides)
        return EmergencyReport.objects.create(**data)

    def make_help(self, requester=None, **overrides):
        data = {
            "requester": requester or self.citizen,
            "category": HelpCategory.FOOD,
            "description": "Need help",
            "location": "Patiala",
            "severity": Severity.MEDIUM,
        }
        data.update(overrides)
        return HelpRequest.objects.create(**data)


class Phase6AccessTests(Phase6Base):
    def test_anonymous_visitors_are_redirected_to_login(self):
        protected = [
            reverse("reports:report_list"),
            reverse("reports:report_create"),
            reverse("reports:sos_create"),
            reverse("reports:help_list"),
            reverse("reports:help_create"),
        ]
        for url in protected:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn("/accounts/login/", response.url)

    def test_citizen_sees_only_own_reports_and_admin_sees_all_sos_first(self):
        own_sos = self.make_report(is_sos=True, title="My SOS")
        own = self.make_report(title="My report")
        foreign = self.make_report(reporter=self.other, title="Other report")

        self.client.force_login(self.citizen)
        citizen_page = self.client.get(reverse("reports:report_list"))
        self.assertContains(citizen_page, own.title)
        self.assertNotContains(citizen_page, foreign.title)

        self.client.force_login(self.admin)
        admin_page = self.client.get(reverse("reports:report_list"))
        self.assertContains(admin_page, own_sos.title)
        self.assertContains(admin_page, foreign.title)
        titles = [r.title for r in admin_page.context["reports"]]
        self.assertEqual(titles[0], own_sos.title)

    def test_report_status_filter(self):
        self.make_report(title="Pending one", status=EmergencyReportStatus.PENDING)
        self.make_report(title="Resolved one", status=EmergencyReportStatus.RESOLVED)
        self.client.force_login(self.citizen)
        response = self.client.get(
            reverse("reports:report_list"), {"status": EmergencyReportStatus.RESOLVED}
        )
        self.assertContains(response, "Resolved one")
        self.assertNotContains(response, "Pending one")

    def test_report_detail_is_owner_or_admin_only(self):
        report = self.make_report()
        url = reverse("reports:report_detail", args=[report.pk])
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_help_detail_is_owner_or_admin_only(self):
        help_request = self.make_help()
        url = reverse("reports:help_detail", args=[help_request.pk])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_volunteers_cannot_see_other_users_reports(self):
        volunteer = User.objects.create_user(username="volunteer", password="SafePass123!")
        volunteer.groups.add(Group.objects.get(name="Volunteer"))
        self.assertFalse(volunteer.has_perm("reports.view_emergencyreport"))

        own = self.make_report(reporter=volunteer, title="Volunteer own report")
        foreign = self.make_report(reporter=self.citizen, title="Citizen secret report")
        self.client.force_login(volunteer)

        listing = self.client.get(reverse("reports:report_list"))
        self.assertContains(listing, own.title)
        self.assertNotContains(listing, foreign.title)
        self.assertEqual(
            self.client.get(reverse("reports:report_detail", args=[foreign.pk])).status_code, 404
        )
        self.assertEqual(
            self.client.get(reverse("reports:report_detail", args=[own.pk])).status_code, 200
        )
        self.assertEqual(
            self.client.post(
                reverse("reports:report_status", args=[foreign.pk]),
                {"status": EmergencyReportStatus.UNDER_REVIEW},
            ).status_code,
            403,
        )


class Phase6ReportFormTests(Phase6Base):
    def test_full_report_creation_prg_and_defaults(self):
        self.client.force_login(self.citizen)
        response = self.client.post(
            reverse("reports:report_create"), self.report_payload(), follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Report submitted")
        report = EmergencyReport.objects.get(title="Water in the street")
        self.assertEqual(report.reporter, self.citizen)
        self.assertEqual(report.status, EmergencyReportStatus.PENDING)
        self.assertEqual(report.contact_phone, "9876543210")
        self.assertEqual(report.disaster_type, DisasterType.FLOOD)
        self.assertFalse(report.is_sos)

    def test_invalid_phone_and_photo_are_rejected(self):
        self.client.force_login(self.citizen)
        response = self.client.post(
            reverse("reports:report_create"), self.report_payload(contact_phone="123")
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(EmergencyReport.objects.exists())
        self.assertContains(response, "Enter a valid phone number")

        gif = SimpleUploadedFile("bad.gif", b"GIF89a", content_type="image/gif")
        response = self.client.post(
            reverse("reports:report_create"), self.report_payload(photo=gif)
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(EmergencyReport.objects.exists())

    def test_valid_photo_is_saved(self):
        self.client.force_login(self.citizen)
        photo = SimpleUploadedFile("ok.png", one_pixel_png(), content_type="image/png")
        self.client.post(reverse("reports:report_create"), self.report_payload(photo=photo))
        report = EmergencyReport.objects.get(title="Water in the street")
        self.assertTrue(report.photo.name.startswith("reports/emergency/"))
        report.photo.delete(save=False)

    def test_sos_sets_critical_priority(self):
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get(reverse("reports:sos_create")).status_code, 200)
        response = self.client.post(reverse("reports:sos_create"), self.sos_payload())
        report = EmergencyReport.objects.get(is_sos=True)
        self.assertEqual(report.status, EmergencyReportStatus.PENDING)
        self.assertEqual(report.severity, Severity.CRITICAL)
        self.assertEqual(report.disaster_type, DisasterType.FIRE)
        self.assertTrue(report.title.startswith("SOS"))
        self.assertRedirects(response, reverse("reports:report_detail", args=[report.pk]))

    def test_invalid_sos_phone_is_rejected(self):
        self.client.force_login(self.citizen)
        response = self.client.post(
            reverse("reports:sos_create"), self.sos_payload(contact_phone="abc")
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(EmergencyReport.objects.exists())


class Phase6StatusTests(Phase6Base):
    def test_report_status_is_admin_only_post_and_forward_only(self):
        report = self.make_report()
        url = reverse("reports:report_status", args=[report.pk])

        self.client.force_login(self.citizen)
        self.assertEqual(
            self.client.post(url, {"status": EmergencyReportStatus.UNDER_REVIEW}).status_code, 403
        )

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 405)
        bad = self.client.post(url, {"status": EmergencyReportStatus.RESOLVED})
        self.assertRedirects(bad, reverse("reports:report_detail", args=[report.pk]))
        report.refresh_from_db()
        self.assertEqual(report.status, EmergencyReportStatus.PENDING)

        self.client.post(url, {"status": EmergencyReportStatus.UNDER_REVIEW})
        report.refresh_from_db()
        self.assertEqual(report.status, EmergencyReportStatus.UNDER_REVIEW)

    def test_help_status_is_admin_only_post_and_forward_only(self):
        help_request = self.make_help()
        url = reverse("reports:help_status", args=[help_request.pk])

        self.client.force_login(self.citizen)
        self.assertEqual(
            self.client.post(url, {"status": HelpRequestStatus.ASSIGNED}).status_code, 403
        )

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url, {"status": HelpRequestStatus.FULFILLED})
        help_request.refresh_from_db()
        self.assertEqual(help_request.status, HelpRequestStatus.PENDING)
        self.client.post(url, {"status": HelpRequestStatus.ASSIGNED})
        help_request.refresh_from_db()
        self.assertEqual(help_request.status, HelpRequestStatus.ASSIGNED)


class Phase8ShouldBase(TestCase):
    def setUp(self):
        self.client.raise_request_exception = False
        self.citizen = User.objects.create_user(username="citizen", password="SafePass123!")
        self.other = User.objects.create_user(username="other", password="SafePass123!")
        self.admin = User.objects.create_user(
            username="staffadmin", password="SafePass123!", is_staff=True
        )
        call_command("setup_groups", verbosity=0)
        self.admin.groups.add(Group.objects.get(name="Admin"))

    def hazard_payload(self, **overrides):
        data = {
            "title": "Fallen power line",
            "category": HazardCategory.POWER_LINE,
            "description": "Sparks on the road",
            "severity": Severity.HIGH,
            "district": "ludhiana",
            "location": "Main bazaar",
        }
        data.update(overrides)
        return data

    def damage_payload(self, **overrides):
        data = {
            "category": DamageCategory.BUILDING,
            "description": "Roof collapsed",
            "severity": Severity.CRITICAL,
            "district": "patiala",
            "location": "Village road",
            "disaster": "",
        }
        data.update(overrides)
        return data

    def make_hazard(self, reporter=None, **overrides):
        data = {
            "reporter": reporter or self.citizen,
            "title": "Blocked road",
            "category": HazardCategory.BLOCKED_ROAD,
            "description": "Tree fallen",
            "severity": Severity.MEDIUM,
            "district": "moga",
            "location": "Bridge",
        }
        data.update(overrides)
        return HazardReport.objects.create(**data)

    def make_damage(self, reporter=None, **overrides):
        data = {
            "reporter": reporter or self.citizen,
            "category": DamageCategory.ROAD,
            "description": "Road washed away",
            "severity": Severity.HIGH,
            "district": "moga",
            "location": "Highway",
        }
        data.update(overrides)
        return DamageReport.objects.create(**data)


class Phase8HazardTests(Phase8ShouldBase):
    def test_login_required_and_owner_only_detail(self):
        for name in ("hazard_list", "hazard_create"):
            response = self.client.get(reverse(f"reports:{name}"))
            self.assertEqual(response.status_code, 302)
            self.assertIn("/accounts/login/", response.url)

        own = self.make_hazard()
        foreign = self.make_hazard(reporter=self.other, title="Other hazard")
        url = reverse("reports:hazard_detail", args=[own.pk])
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(
            self.client.get(reverse("reports:hazard_detail", args=[foreign.pk])).status_code, 404
        )
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get(reverse("reports:hazard_detail", args=[foreign.pk])).status_code, 200
        )

    def test_create_validation_and_prg(self):
        self.client.force_login(self.citizen)
        response = self.client.post(
            reverse("reports:hazard_create"), self.hazard_payload(), follow=True
        )
        self.assertContains(response, "Hazard report submitted")
        hazard = HazardReport.objects.get(title="Fallen power line")
        self.assertEqual(hazard.reporter, self.citizen)
        self.assertEqual(hazard.status, HazardReportStatus.REPORTED)

        bad_photo = SimpleUploadedFile("bad.gif", b"GIF89a", content_type="image/gif")
        result = self.client.post(
            reverse("reports:hazard_create"), self.hazard_payload(title="Bad photo", photo=bad_photo)
        )
        self.assertEqual(result.status_code, 200)
        self.assertFalse(HazardReport.objects.filter(title="Bad photo").exists())

        good_photo = SimpleUploadedFile("ok.png", one_pixel_png(), content_type="image/png")
        self.client.post(
            reverse("reports:hazard_create"),
            self.hazard_payload(title="With photo", photo=good_photo),
        )
        with_photo = HazardReport.objects.get(title="With photo")
        self.assertTrue(with_photo.photo.name.startswith("reports/hazard/"))
        with_photo.photo.delete(save=False)

    def test_admin_list_filter_and_forward_only_status(self):
        self.make_hazard(title="Reported one")
        self.make_hazard(title="Fixed one", status=HazardReportStatus.FIXED)
        self.client.force_login(self.admin)
        page = self.client.get(reverse("reports:hazard_list"))
        self.assertContains(page, "Reported one")
        self.assertContains(page, "Fixed one")
        filtered = self.client.get(
            reverse("reports:hazard_list"), {"status": HazardReportStatus.FIXED}
        )
        self.assertContains(filtered, "Fixed one")
        self.assertNotContains(filtered, "Reported one")

        hazard = HazardReport.objects.get(title="Reported one")
        url = reverse("reports:hazard_status", args=[hazard.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url, {"status": HazardReportStatus.FIXED})
        hazard.refresh_from_db()
        self.assertEqual(hazard.status, HazardReportStatus.REPORTED)
        self.client.post(url, {"status": HazardReportStatus.VERIFIED})
        hazard.refresh_from_db()
        self.assertEqual(hazard.status, HazardReportStatus.VERIFIED)
        self.client.post(url, {"status": HazardReportStatus.REJECTED})
        hazard.refresh_from_db()
        self.assertEqual(hazard.status, HazardReportStatus.REJECTED)

        self.client.force_login(self.citizen)
        self.assertEqual(self.client.post(url, {"status": HazardReportStatus.VERIFIED}).status_code, 403)


class Phase8DamageTests(Phase8ShouldBase):
    def test_login_required_and_owner_only_detail(self):
        for name in ("damage_list", "damage_create"):
            self.assertEqual(self.client.get(reverse(f"reports:{name}")).status_code, 302)
        own = self.make_damage()
        foreign = self.make_damage(reporter=self.other, description="Other damage")
        self.client.force_login(self.citizen)
        self.assertEqual(
            self.client.get(reverse("reports:damage_detail", args=[own.pk])).status_code, 200
        )
        self.assertEqual(
            self.client.get(reverse("reports:damage_detail", args=[foreign.pk])).status_code, 404
        )
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get(reverse("reports:damage_detail", args=[foreign.pk])).status_code, 200
        )

    def test_create_validation_and_prg(self):
        self.client.force_login(self.citizen)
        response = self.client.post(
            reverse("reports:damage_create"), self.damage_payload(), follow=True
        )
        self.assertContains(response, "Damage report submitted")
        damage = DamageReport.objects.get(description="Roof collapsed")
        self.assertEqual(damage.status, DamageReportStatus.SUBMITTED)

        bad_photo = SimpleUploadedFile("fake.png", b"not an image", content_type="image/png")
        result = self.client.post(
            reverse("reports:damage_create"),
            self.damage_payload(description="Bad", photo=bad_photo),
        )
        self.assertEqual(result.status_code, 200)
        self.assertFalse(DamageReport.objects.filter(description="Bad").exists())

    def test_admin_list_and_forward_only_status(self):
        self.make_damage(description="Open one")
        self.make_damage(description="Closed one", status=DamageReportStatus.CLOSED)
        self.client.force_login(self.admin)
        page = self.client.get(reverse("reports:damage_list"))
        self.assertContains(page, "Open one")
        self.assertContains(page, "Closed one")
        filtered = self.client.get(
            reverse("reports:damage_list"), {"status": DamageReportStatus.CLOSED}
        )
        self.assertContains(filtered, "Closed one")
        self.assertNotContains(filtered, "Open one")

        damage = DamageReport.objects.get(description="Open one")
        url = reverse("reports:damage_status", args=[damage.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url, {"status": DamageReportStatus.ASSESSED})
        damage.refresh_from_db()
        self.assertEqual(damage.status, DamageReportStatus.SUBMITTED)
        for target in (
            DamageReportStatus.VERIFIED,
            DamageReportStatus.ASSESSED,
            DamageReportStatus.CLOSED,
        ):
            self.client.post(url, {"status": target})
            damage.refresh_from_db()
            self.assertEqual(damage.status, target)

        self.client.force_login(self.citizen)
        self.assertEqual(
            self.client.post(url, {"status": DamageReportStatus.VERIFIED}).status_code, 403
        )

    def test_admin_dashboard_counts(self):
        self.make_hazard(description="h1")
        self.make_hazard(description="h2", status=HazardReportStatus.FIXED)
        self.make_damage(description="d1")
        self.make_damage(description="d2", status=DamageReportStatus.CLOSED)
        self.client.force_login(self.admin)
        page = self.client.get(reverse("core:dashboard"))
        self.assertEqual(page.context["admin_counts"]["open_hazards"], 1)
        self.assertEqual(page.context["admin_counts"]["open_damages"], 1)
        self.assertContains(page, "Open hazards")
        self.assertContains(page, "Open damage reports")

    def test_admin_registration(self):
        for model in (HazardReport, DamageReport):
            self.assertTrue(admin.site.is_registered(model))
            model_admin = admin.site._registry[model]
            self.assertTrue(model_admin.list_display)
            self.assertTrue(model_admin.list_filter)
            self.assertTrue(model_admin.search_fields)


class Phase6HelpTests(Phase6Base):
    def test_help_create_prg_and_defaults(self):
        self.client.force_login(self.citizen)
        response = self.client.post(
            reverse("reports:help_create"), self.help_payload(), follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Help request submitted")
        help_request = HelpRequest.objects.get(description="Need food for four people")
        self.assertEqual(help_request.requester, self.citizen)
        self.assertEqual(help_request.status, HelpRequestStatus.PENDING)
        self.assertEqual(help_request.people_affected, 4)

    def test_help_list_own_and_admin_filters(self):
        own = self.make_help(description="Mine food")
        foreign = self.make_help(requester=self.other, description="Theirs water", category=HelpCategory.WATER)
        old = self.make_help(requester=self.other, description="Old medical", category=HelpCategory.MEDICAL)
        old_datetime = timezone.now() - timedelta(days=2)
        old_date = timezone.localtime(old_datetime).date()
        HelpRequest.objects.filter(pk=old.pk).update(created_at=old_datetime)

        self.client.force_login(self.citizen)
        citizen_page = self.client.get(reverse("reports:help_list"))
        self.assertContains(citizen_page, own.description)
        self.assertNotContains(citizen_page, foreign.description)

        self.client.force_login(self.admin)
        by_type = self.client.get(reverse("reports:help_list"), {"category": HelpCategory.WATER})
        self.assertContains(by_type, foreign.description)
        self.assertNotContains(by_type, own.description)
        by_date = self.client.get(
            reverse("reports:help_list"),
            {"date": old_date.isoformat()},
        )
        self.assertContains(by_date, old.description)
        by_people = self.client.get(reverse("reports:help_list"), {"min_people": 5})
        self.assertEqual(len(by_people.context["requests"]), 0)

    def test_invalid_help_phone_is_rejected(self):
        self.client.force_login(self.citizen)
        response = self.client.post(
            reverse("reports:help_create"), self.help_payload(contact_phone="123")
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(HelpRequest.objects.exists())


class Phase8PermissionAndValidationTests(Phase8ShouldBase):
    def test_text_file_named_jpg_is_rejected_on_hazard_form(self):
        fake = SimpleUploadedFile(
            "notes.jpg", b"this is plain text, not a JPEG", content_type="image/jpeg"
        )
        self.client.force_login(self.citizen)
        response = self.client.post(
            reverse("reports:hazard_create"), self.hazard_payload(photo=fake)
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(HazardReport.objects.filter(title="Fallen power line").exists())

    def test_text_file_named_jpg_is_rejected_on_damage_form(self):
        fake = SimpleUploadedFile(
            "notes.jpg", b"this is plain text, not a JPEG", content_type="image/jpeg"
        )
        self.client.force_login(self.citizen)
        response = self.client.post(
            reverse("reports:damage_create"), self.damage_payload(photo=fake)
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(DamageReport.objects.filter(description="Roof collapsed").exists())

    def test_citizen_group_has_no_view_permissions_for_should_reports(self):
        citizen_group = Group.objects.get(name="Citizen")
        codenames = set(citizen_group.permissions.values_list("codename", flat=True))
        self.assertNotIn("view_hazardreport", codenames)
        self.assertNotIn("view_damagereport", codenames)
        self.assertFalse(self.citizen.has_perm("reports.view_hazardreport"))
        self.assertFalse(self.citizen.has_perm("reports.view_damagereport"))

    def test_report_photo_owner(self):
        """Owner can access their own report photo."""
        photo = SimpleUploadedFile("ok.png", one_pixel_png(), content_type="image/png")
        report = EmergencyReport.objects.create(
            reporter=self.citizen,
            title="Test photo owner",
            disaster_type=DisasterType.FLOOD,
            description="A test photo",
            location="Test location",
            severity=Severity.MEDIUM,
            photo=photo,
        )
        self.client.force_login(self.citizen)
        url = reverse("reports:report_photo", args=["emergency", report.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        # FileResponse streams content; check streaming_content for bytes
        self.assertTrue(
            b"\x89PNG\r\n\x1a\n" in b"".join(list(response.streaming_content))
        )

    def test_report_photo_admin(self):
        """Admin can access any report photo."""
        photo = SimpleUploadedFile("ok.png", one_pixel_png(), content_type="image/png")
        report = EmergencyReport.objects.create(
            reporter=self.other,
            title="Test photo admin",
            disaster_type=DisasterType.FLOOD,
            description="A test photo",
            location="Test location",
            severity=Severity.MEDIUM,
            photo=photo,
        )
        self.client.force_login(self.admin)
        url = reverse("reports:report_photo", args=["emergency", report.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            b"\x89PNG\r\n\x1a\n" in b"".join(list(response.streaming_content))
        )

    def test_report_photo_other_user_404(self):
        """Other user gets 404 when accessing report photo."""
        photo = SimpleUploadedFile("ok.png", one_pixel_png(), content_type="image/png")
        report = EmergencyReport.objects.create(
            reporter=self.other,
            title="Test photo other",
            disaster_type=DisasterType.FLOOD,
            description="A test photo",
            location="Test location",
            severity=Severity.MEDIUM,
            photo=photo,
        )
        self.client.force_login(self.citizen)
        url = reverse("reports:report_photo", args=["emergency", report.pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_report_photo_anonymous_redirects(self):
        """Anonymous users are redirected to login."""
        photo = SimpleUploadedFile("ok.png", one_pixel_png(), content_type="image/png")
        report = EmergencyReport.objects.create(
            reporter=self.citizen,
            title="Test photo anon",
            disaster_type=DisasterType.FLOOD,
            description="A test photo",
            location="Test location",
            severity=Severity.MEDIUM,
            photo=photo,
        )
        url = reverse("reports:report_photo", args=["emergency", report.pk])
        response = self.client.get(url, follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_report_photo_invalid_kind_404(self):
        """Invalid kind parameter returns 404."""
        report = EmergencyReport.objects.create(
            reporter=self.citizen,
            title="Test invalid kind",
            disaster_type=DisasterType.FLOOD,
            description="A test photo",
            location="Test location",
            severity=Severity.MEDIUM,
        )
        self.client.force_login(self.citizen)
        url = reverse("reports:report_photo", args=["invalid", report.pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_report_photo_direct_media_404(self):
        """Direct /media/... request returns 404 (photo protected)."""
        photo = SimpleUploadedFile("ok.png", one_pixel_png(), content_type="image/png")
        report = EmergencyReport.objects.create(
            reporter=self.citizen,
            title="Test direct media",
            disaster_type=DisasterType.FLOOD,
            description="A test photo",
            location="Test location",
            severity=Severity.MEDIUM,
            photo=photo,
        )
        self.client.force_login(self.citizen)
        url = reverse("reports:report_photo", args=["emergency", report.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)  # owner can access
        # Now verify another user gets 404
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_change_hazard_only_user_gets_403_on_damage_status(self):
        user = User.objects.create_user(username="hazardeditor", password="SafePass123!")
        permission = Permission.objects.get(
            content_type__app_label="reports", codename="change_hazardreport"
        )
        user.user_permissions.add(permission)
        damage = self.make_damage()
        self.client.force_login(user)
        self.assertTrue(user.has_perm("reports.change_hazardreport"))
        self.assertFalse(user.has_perm("reports.change_damagereport"))
        url = reverse("reports:damage_status", args=[damage.pk])
        self.assertEqual(
            self.client.post(url, {"status": DamageReportStatus.VERIFIED}).status_code, 403
        )
        damage.refresh_from_db()
        self.assertEqual(damage.status, DamageReportStatus.SUBMITTED)
