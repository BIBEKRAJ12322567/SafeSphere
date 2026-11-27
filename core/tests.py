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
        )
        values = {value for enum in choices for value, _label in enum.choices}
        self.assertTrue(values.issubset(STATUS_BADGE_CLASSES.keys()))
