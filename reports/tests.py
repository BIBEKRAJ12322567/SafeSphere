import io

from PIL import Image

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from config.choices import DisasterType, HelpCategory, HelpRequestStatus, Severity
from core.validators import validate_report_image
from disasters.models import Disaster

from .models import EmergencyReport, HelpRequest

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
