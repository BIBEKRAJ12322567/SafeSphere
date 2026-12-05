from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from config.choices import (
    STATUS_BADGE_CLASSES,
    AlertStatus,
    DisasterType,
    EmergencyReportStatus,
    HelpCategory,
    HelpRequestStatus,
    Severity,
)
from disasters.models import Alert, Disaster
from core.templatetags.status_badges import badge_class, badge_label, status_badge


class HomePageTests(TestCase):
    def test_home_page_is_public(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "SafeSphere")
        self.assertContains(response, "call 112")

    def test_home_shows_active_alert(self):
        disaster = Disaster.objects.create(
            name="Flood", disaster_type=DisasterType.FLOOD, district="ludhiana"
        )
        alert = Alert.objects.create(
            disaster=disaster,
            title="Active home alert",
            message="m",
            instructions="i",
            severity=Severity.HIGH,
            status=AlertStatus.ACTIVE,
        )

        response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, alert.title)
        self.assertEqual(len(response.context["recent_alerts"]), 1)

    def test_home_hides_non_active_alert(self):
        disaster = Disaster.objects.create(
            name="Flood", disaster_type=DisasterType.FLOOD, district="ludhiana"
        )
        alert = Alert.objects.create(
            disaster=disaster,
            title="Resolved home alert",
            message="m",
            instructions="i",
            severity=Severity.HIGH,
            status=AlertStatus.RESOLVED,
        )

        response = self.client.get(reverse("core:home"))

        self.assertNotContains(response, alert.title)

    def test_custom_404_page(self):
        response = self.client.get("/this-page-does-not-exist/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")


class LastVisitCookieTests(TestCase):
    def test_first_visit_sets_cookie_with_no_welcome_message(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Welcome back")
        self.assertIn("last_visit", self.client.cookies)
        self.assertEqual(
            self.client.cookies["last_visit"]["max-age"], 30 * 24 * 60 * 60
        )
        self.assertTrue(self.client.cookies["last_visit"]["httponly"])

    def test_second_visit_shows_formatted_last_visit(self):
        self.client.get(reverse("core:home"))
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "Welcome back, last visit:")
        import re

        self.assertRegex(
            response.content.decode(), r"\d{2}-\d{2}-\d{4} \d{2}:\d{2} (AM|PM)"
        )

    def test_last_visit_is_converted_to_local_timezone(self):
        # 23:30 UTC on 1 Jan is 05:00 AM on 2 Jan in Asia/Kolkata (UTC+5:30).
        self.client.cookies["last_visit"] = "2026-01-01T23:30:00+00:00"
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "Welcome back, last visit: 02-01-2026 05:00 AM")

    def test_invalid_cookie_does_not_break_home(self):
        self.client.cookies["last_visit"] = "not-a-date"
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Welcome back")


class ErrorHandlerTests(TestCase):
    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
    def test_500_handler_runs_no_database_queries(self):
        from django.test import RequestFactory

        from core.views import error_500

        request = RequestFactory().get("/boom/")
        with self.assertNumQueries(0):
            response = error_500(request)
        self.assertEqual(response.status_code, 500)
        self.assertIn(b"Back to homepage", response.content)
        self.assertIn(b'href="/"', response.content)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
    def test_404_and_500_pages_work_with_debug_false(self):
        from django.test import RequestFactory

        from core.views import error_500

        missing = self.client.get("/definitely-not-a-page/")
        self.assertEqual(missing.status_code, 404)
        self.assertTemplateUsed(missing, "404.html")
        self.assertContains(missing, "Page not found", status_code=404)

        response = error_500(RequestFactory().get("/boom/"))
        self.assertEqual(response.status_code, 500)
        self.assertContains(response, "Something went wrong", status_code=500)
        self.assertNotContains(response, "Traceback", status_code=500)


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


class Phase8DashboardTests(TestCase):
    def setUp(self):
        self.client.raise_request_exception = False
        User = get_user_model()
        self.citizen = User.objects.create_user(username="citizen", password="SafePass123!")
        self.other = User.objects.create_user(username="other", password="SafePass123!")
        self.volunteer = User.objects.create_user(username="helper", password="SafePass123!")
        self.admin = User.objects.create_user(
            username="staffadmin", password="SafePass123!", is_staff=True
        )
        call_command("setup_groups", verbosity=0)
        self.volunteer.groups.add(Group.objects.get(name="Volunteer"))
        self.admin.groups.add(Group.objects.get(name="Admin"))

    def make_alert(self, title, status=AlertStatus.ACTIVE, severity=Severity.HIGH):
        return Alert.objects.create(
            disaster=self.disaster(), title=title, message="m",
            instructions="i", severity=severity, status=status,
        )

    def disaster(self):
        from disasters.models import Disaster

        obj, _created = Disaster.objects.get_or_create(
            name="Flood", defaults={"disaster_type": DisasterType.FLOOD, "district": "ludhiana"}
        )
        return obj

    def make_report(self, reporter, title, is_sos=False, status=EmergencyReportStatus.PENDING):
        from reports.models import EmergencyReport

        return EmergencyReport.objects.create(
            reporter=reporter, title=title, description="d", location="Ludhiana",
            disaster_type=DisasterType.FLOOD, severity=Severity.CRITICAL if is_sos else Severity.HIGH,
            is_sos=is_sos, status=status,
        )

    def make_help(self, requester, description, status=HelpRequestStatus.PENDING, category=HelpCategory.FOOD):
        from reports.models import HelpRequest

        return HelpRequest.objects.create(
            requester=requester, category=category, description=description,
            location="Patiala", district="patiala", severity=Severity.MEDIUM, status=status,
        )

    def test_zero_state_shows_zero_counts_and_empty_messages(self):
        self.client.force_login(self.citizen)
        response = self.client.get(reverse("core:dashboard"))
        self.assertEqual(response.status_code, 200)
        counts = response.context["counts"]
        self.assertEqual(
            [counts[k] for k in ("active_alerts", "total_reports", "sos_reports", "volunteers", "open_help")],
            [0, 0, 0, 0, 0],
        )
        self.assertContains(response, "No records yet")

    def test_counts_match_created_data_from_orm(self):
        from resources.models import VolunteerProfile

        self.make_alert("Active alert")
        self.make_alert("Resolved alert", status=AlertStatus.RESOLVED)
        self.make_report(self.citizen, "Report one")
        self.make_report(self.other, "SOS report", is_sos=True)
        VolunteerProfile.objects.create(user=self.volunteer, skills="First aid")
        self.make_help(self.citizen, "Open request")
        self.make_help(self.other, "Closed request", status=HelpRequestStatus.FULFILLED)

        self.client.force_login(self.citizen)
        counts = self.client.get(reverse("core:dashboard")).context["counts"]
        self.assertEqual(counts["active_alerts"], 1)
        self.assertEqual(counts["total_reports"], 2)
        self.assertEqual(counts["sos_reports"], 1)
        self.assertEqual(counts["volunteers"], 1)
        self.assertEqual(counts["open_help"], 1)

        home_counts = self.client.get(reverse("core:home")).context["counts"]
        self.assertEqual(home_counts, counts)

    def test_citizen_cannot_see_other_users_data_on_dashboard(self):
        self.make_report(self.citizen, "MY_REPORT_TITLE")
        self.make_report(self.other, "OTHER_REPORT_TITLE")
        self.make_help(self.citizen, "MY_REQUEST_TITLE", category=HelpCategory.WATER)
        self.make_help(self.other, "OTHER_REQUEST_TITLE", category=HelpCategory.FOOD)

        self.client.force_login(self.citizen)
        response = self.client.get(reverse("core:dashboard"))
        self.assertContains(response, "MY_REPORT_TITLE")
        self.assertContains(response, "Water help")
        self.assertNotContains(response, "OTHER_REPORT_TITLE")
        self.assertNotContains(response, "Food help")
        titles = [r.title for r in response.context["recent_reports"]]
        self.assertEqual(titles, ["MY_REPORT_TITLE"])
        own_help = [h.description for h in response.context["own_requests"]]
        self.assertEqual(own_help, ["MY_REQUEST_TITLE"])

    def test_role_specific_content(self):
        self.make_report(self.volunteer, "VOLUNTEER_OWN_REPORT")
        self.make_help(self.volunteer, "VOLUNTEER_OWN_REQUEST")
        self.make_report(self.citizen, "ADMIN_SEES_THIS_PENDING")
        self.make_report(self.other, "ADMIN_SEES_THIS_SOS", is_sos=True)
        self.make_report(self.other, "OTHER_USER_SECRET_REPORT")

        self.client.force_login(self.volunteer)
        volunteer_page = self.client.get(reverse("core:dashboard"))
        self.assertContains(volunteer_page, "VOLUNTEER_OWN_REPORT")
        self.assertContains(volunteer_page, 'href="/volunteers/tasks/"')
        self.assertNotContains(volunteer_page, "Pending reports (all users)")

        self.client.force_login(self.citizen)
        citizen_page = self.client.get(reverse("core:dashboard"))
        self.assertNotContains(citizen_page, 'href="/volunteers/tasks/"')
        self.assertNotContains(citizen_page, "OTHER_USER_SECRET_REPORT")

        self.client.force_login(self.admin)
        admin_page = self.client.get(reverse("core:dashboard"))
        self.assertContains(admin_page, "Pending reports (all users)")
        self.assertContains(admin_page, "Pending help requests (all users)")
        pending_titles = [r.title for r in admin_page.context["pending_reports"]]
        self.assertEqual(pending_titles[0], "ADMIN_SEES_THIS_SOS")
        self.assertIn("ADMIN_SEES_THIS_PENDING", pending_titles)
        self.assertIn("OTHER_USER_SECRET_REPORT", pending_titles)

    def test_recent_reports_panel_hidden_for_citizen(self):
        self.make_report(self.other, "OTHER_PANEL_REPORT")
        self.client.force_login(self.citizen)
        response = self.client.get(reverse("core:dashboard"))
        self.assertNotContains(response, "Five most recent emergency reports")
        self.assertNotContains(response, "OTHER_PANEL_REPORT")
        self.assertContains(response, "Your reports")

    def test_recent_reports_panel_visible_for_admin(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("core:dashboard"))
        self.assertContains(response, "Five most recent emergency reports")

    def test_home_shows_counts_only_not_personal_data(self):
        self.make_report(self.citizen, "PRIVATE_REPORT_TITLE")
        response = self.client.get(reverse("core:home"))
        self.assertNotContains(response, "PRIVATE_REPORT_TITLE")
        self.assertNotContains(response, self.citizen.username)
        self.assertContains(response, "Emergency reports")

    def test_all_existing_models_are_registered_with_admin_options(self):
        from django.contrib import admin

        from accounts.models import Profile
        from disasters.models import Alert, Disaster, SafetyGuide
        from reports.models import EmergencyReport, HelpRequest
        from resources.models import Resource, VolunteerProfile

        models = (
            Profile, Disaster, Alert, SafetyGuide,
            EmergencyReport, HelpRequest, Resource, VolunteerProfile,
        )
        for model in models:
            self.assertTrue(admin.site.is_registered(model), model.__name__)
            model_admin = admin.site._registry[model]
            self.assertTrue(model_admin.list_display, model.__name__)
            self.assertTrue(model_admin.list_filter, model.__name__)
            self.assertTrue(model_admin.search_fields, model.__name__)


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
