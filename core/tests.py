from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from config.choices import STATUS_BADGE_CLASSES
from core.templatetags.status_badges import badge_class, badge_label, status_badge


class HomePageTests(TestCase):
    def test_home_page_is_public(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "SafeSphere")
        self.assertContains(response, "call 112")

    def test_custom_404_page(self):
        response = self.client.get("/this-page-does-not-exist/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")


class DashboardTests(TestCase):
    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("core:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith("/accounts/login/"))
        self.assertIn("next=/dashboard/", response.url)

    def test_logged_in_user_sees_dashboard_shell(self):
        from django.contrib.auth import get_user_model

        user = get_user_model().objects.create_user(username="dashuser", password="Testpass123!")
        self.client.force_login(user)
        response = self.client.get(reverse("core:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dashboard")
        self.assertContains(response, "SOS reports")

    def test_custom_403_view(self):
        from django.contrib.auth.models import AnonymousUser
        from django.core.exceptions import PermissionDenied
        from django.test import RequestFactory

        from core.views import error_403

        request = RequestFactory().get("/forbidden/")
        request.user = AnonymousUser()
        response = error_403(request, PermissionDenied("denied"))
        self.assertEqual(response.status_code, 403)
        self.assertIn(b"Permission denied", response.content)


class BadgeFilterTests(SimpleTestCase):
    def test_known_status_maps_to_bootstrap_class(self):
        self.assertEqual(badge_class("critical"), "danger")
        self.assertEqual(badge_class("in_progress"), "info")

    def test_unknown_status_falls_back_to_secondary(self):
        self.assertEqual(badge_class("mystery"), "secondary")

    def test_label_is_human_readable(self):
        self.assertEqual(badge_label("under_review"), "Under Review")

    def test_status_badge_is_safe_html(self):
        html = status_badge("resolved")
        self.assertIn('<span class="badge bg-success">', html)
        self.assertIn("Resolved", html)

    def test_all_choice_values_have_a_badge(self):
        from config.choices import (
            AlertStatus,
            DamageReportStatus,
            DisasterStatus,
            EmergencyReportStatus,
            HazardReportStatus,
            HelpRequestStatus,
            ResourceAvailability,
            Severity,
            VolunteerTaskStatus,
        )

        choices = (
            Severity,
            DisasterStatus,
            AlertStatus,
            EmergencyReportStatus,
            HelpRequestStatus,
            VolunteerTaskStatus,
            HazardReportStatus,
            DamageReportStatus,
            ResourceAvailability,
        )
        values = {value for enum in choices for value, _label in enum.choices}
        self.assertTrue(values.issubset(STATUS_BADGE_CLASSES.keys()))


class PhoneValidatorTests(SimpleTestCase):
    def test_valid_numbers(self):
        from core.validators import validate_phone_number

        for number in ("9876543210", "+919876543210", "+1 1234567890".replace(" ", "")):
            validate_phone_number(number)

    def test_invalid_numbers(self):
        from django.core.exceptions import ValidationError

        from core.validators import validate_phone_number

        for number in ("12345", "abcdefghij", "++9876543210", "98765432101234"):
            with self.assertRaises(ValidationError):
                validate_phone_number(number)

    def test_blank_is_allowed(self):
        from core.validators import validate_phone_number

        validate_phone_number("")
