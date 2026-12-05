from io import StringIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from config.choices import Role
from resources.models import VolunteerProfile

from .forms import SignUpForm
from .models import Profile

User = get_user_model()


class LoginTests(TestCase):
    def test_login_page_uses_site_name_from_context_processor(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["site_name"], "SafeSphere")
        self.assertNotContains(response, "testserver")


class SignupTests(TestCase):
    def test_signup_page_is_public(self):
        response = self.client.get(reverse("accounts:signup"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Admin accounts are never created here")

    def test_admin_role_is_not_offered(self):
        choices = dict(SignUpForm().fields["role"].choices)
        self.assertEqual(set(choices), {Role.CITIZEN, Role.VOLUNTEER})

    def _signup_data(self, **overrides):
        data = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password1": "SafePass123!",
            "password2": "SafePass123!",
            "role": Role.CITIZEN,
            "phone": "9876543210",
            "address": "Main Road",
            "district": "ludhiana",
        }
        data.update(overrides)
        return data

    def test_valid_signup_creates_user_profile_and_group(self):
        Group.objects.get_or_create(name="Citizen")
        response = self.client.post(reverse("accounts:signup"), self._signup_data())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("accounts:login"))
        user = User.objects.get(username="newuser")
        self.assertTrue(user.check_password("SafePass123!"))
        self.assertEqual(user.profile.role, Role.CITIZEN)
        self.assertEqual(user.profile.phone, "9876543210")
        self.assertEqual(user.profile.district, "ludhiana")
        self.assertTrue(user.groups.filter(name="Citizen").exists())

    def test_volunteer_signup_assigns_volunteer_group(self):
        Group.objects.get_or_create(name="Volunteer")
        response = self.client.post(
            reverse("accounts:signup"),
            self._signup_data(username="volunteer1", role=Role.VOLUNTEER),
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="volunteer1")
        self.assertEqual(user.profile.role, Role.VOLUNTEER)
        self.assertTrue(user.groups.filter(name="Volunteer").exists())
        self.assertFalse(user.groups.filter(name="Citizen").exists())

    def test_invalid_password_saves_nothing(self):
        response = self.client.post(
            reverse("accounts:signup"),
            self._signup_data(password1="123", password2="123"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="newuser").exists())
        self.assertFalse(Profile.objects.exists())

    def test_duplicate_username_is_rejected(self):
        User.objects.create_user(username="newuser", password="SafePass123!")
        response = self.client.post(reverse("accounts:signup"), self._signup_data())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username="newuser").count(), 1)

    def test_authenticated_user_is_redirected_from_signup(self):
        user = User.objects.create_user(username="signedin", password="SafePass123!")
        self.client.force_login(user)
        response = self.client.get(reverse("accounts:signup"))
        self.assertRedirects(response, reverse("core:dashboard"))


class ProfileSignalTests(TestCase):
    def test_profile_created_for_shell_user(self):
        user = User.objects.create_user(username="shelluser", password="SafePass123!")
        self.assertTrue(Profile.objects.filter(user=user).exists())

    def test_role_change_moves_user_between_groups(self):
        citizen, _ = Group.objects.get_or_create(name="Citizen")
        volunteer, _ = Group.objects.get_or_create(name="Volunteer")
        user = User.objects.create_user(username="mover", password="SafePass123!")
        self.assertTrue(user.groups.filter(pk=citizen.pk).exists())

        profile = user.profile
        profile.role = Role.VOLUNTEER
        profile.save()
        user.refresh_from_db()
        self.assertTrue(user.groups.filter(pk=volunteer.pk).exists())
        self.assertFalse(user.groups.filter(pk=citizen.pk).exists())

    def test_signal_does_not_overwrite_staff_or_superuser(self):
        admin_group, _ = Group.objects.get_or_create(name="Admin")
        admin = User.objects.create_superuser(
            username="root", email="root@example.com", password="SafePass123!"
        )
        admin.groups.add(admin_group)
        profile = admin.profile
        profile.role = Role.CITIZEN
        profile.save()
        admin.refresh_from_db()
        self.assertTrue(admin.groups.filter(pk=admin_group.pk).exists())
        self.assertFalse(admin.groups.filter(name="Citizen").exists())


class SetupGroupsCommandTests(TestCase):
    def test_command_is_idempotent(self):
        call_command("setup_groups", verbosity=0)
        call_command("setup_groups", verbosity=0)
        self.assertEqual(Group.objects.count(), 3)
        for name in ("Citizen", "Volunteer", "Admin"):
            self.assertTrue(Group.objects.filter(name=name).exists())
        citizen = Group.objects.get(name="Citizen")
        self.assertTrue(
            citizen.permissions.filter(
                content_type__app_label="accounts", codename="change_profile"
            ).exists()
        )
        self.assertGreater(Group.objects.get(name="Admin").permissions.count(), 0)

    def test_citizen_and_volunteer_have_no_admin_content_permissions(self):
        call_command("setup_groups", verbosity=0)
        forbidden = {
            ("disasters", "emergencycontact"),
            ("disasters", "disaster"),
            ("disasters", "alert"),
            ("disasters", "safetyguide"),
            ("disasters", "recoveryupdate"),
            ("resources", "resource"),
            ("resources", "volunteertask"),
        }
        for group_name in ("Citizen", "Volunteer"):
            group = Group.objects.get(name=group_name)
            for permission in group.permissions.all():
                model = permission.codename.split("_", 1)[-1]
                self.assertNotIn(
                    (permission.content_type.app_label, model),
                    forbidden,
                    f"{group_name} must not hold {permission.content_type.app_label}.{permission.codename}",
                )

    def test_setup_groups_removes_stale_permissions(self):
        call_command("setup_groups", verbosity=0)
        group = Group.objects.get(name="Citizen")
        stale = Permission.objects.get(
            content_type__app_label="disasters", codename="delete_disaster"
        )
        group.permissions.add(stale)
        self.assertTrue(group.permissions.filter(pk=stale.pk).exists())
        call_command("setup_groups", verbosity=0)
        self.assertFalse(group.permissions.filter(pk=stale.pk).exists())


class AuthViewsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="member", email="member@example.com", password="SafePass123!"
        )

    def test_login_page_renders(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Log in")

    def test_login_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "member", "password": "SafePass123!"},
        )
        self.assertRedirects(response, reverse("core:dashboard"))

    def test_profile_requires_login(self):
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("next=/accounts/profile/", response.url)

    def test_profile_update(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("accounts:profile"),
            {
                "email": "new@example.com",
                "phone": "9999999999",
                "address": "New Address",
                "district": "patiala",
            },
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "new@example.com")
        self.assertEqual(self.user.profile.district, "patiala")

    def test_logout_ends_session(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/")
        protected = self.client.get(reverse("core:dashboard"))
        self.assertEqual(protected.status_code, 302)


@override_settings(
    DEBUG=True,
    SEED_ADMIN_USERNAME="seed_admin",
    SEED_ADMIN_EMAIL="seed@example.com",
    SEED_ADMIN_PASSWORD="SeedPass123!",
)
class SeedDemoDataTests(TestCase):
    MODELS = (
        User,
        Profile,
        Group,
    )

    def _counts(self):
        from disasters.models import (
            ChecklistItem,
            Disaster,
            EmergencyContact,
            RecoveryUpdate,
            SafetyGuide,
        )
        from reports.models import DamageReport, EmergencyReport, HazardReport, HelpRequest
        from resources.models import Resource, VolunteerProfile, VolunteerTask

        models = (
            User,
            Disaster,
            SafetyGuide,
            ChecklistItem,
            EmergencyContact,
            RecoveryUpdate,
            Resource,
            EmergencyReport,
            HelpRequest,
            HazardReport,
            DamageReport,
            VolunteerProfile,
            VolunteerTask,
        )
        return {model.__name__: model.objects.count() for model in models}

    def test_seed_is_idempotent(self):
        first_output = StringIO()
        call_command("seed_demo_data", verbosity=0, stdout=first_output)
        first = self._counts()
        self.assertGreater(first["Disaster"], 0)
        self.assertIn("Password for demo_citizen:", first_output.getvalue())
        self.assertNotIn("SeedPass123!", first_output.getvalue())

        second_output = StringIO()
        call_command("seed_demo_data", verbosity=0, stdout=second_output)
        self.assertEqual(self._counts(), first)
        self.assertNotIn("Password for demo_citizen:", second_output.getvalue())

        admin = User.objects.get(username="seed_admin")
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertEqual(admin.email, "seed@example.com")
        self.assertTrue(
            User.objects.get(username="demo_citizen").groups.filter(name="Citizen").exists()
        )
        volunteer = User.objects.get(username="demo_volunteer")
        self.assertTrue(volunteer.groups.filter(name="Volunteer").exists())
        self.assertTrue(VolunteerProfile.objects.filter(user=volunteer).exists())

    @override_settings(DEBUG=False)
    def test_refuses_to_seed_when_debug_is_false(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo_data", verbosity=0)

    def test_seed_demo_data_with_existing_admin_preserves_password(self):
        """Without --reset-admin-password, existing admin password is unchanged."""
        with override_settings(SEED_ADMIN_PASSWORD="NewPass123!"):
            admin = User.objects.create_user(
                username=settings.SEED_ADMIN_USERNAME,
                password="OldPass123!",
                is_staff=True,
                is_superuser=True,
            )
            original_password = admin.password
            call_command("seed_demo_data", verbosity=0)
            admin.refresh_from_db()
            self.assertTrue(admin.check_password("OldPass123!"))
            self.assertFalse(admin.check_password("NewPass123!"))

    def test_seed_demo_data_with_reset_admin_password(self):
        """With --reset-admin-password, existing admin password is reset."""
        with override_settings(SEED_ADMIN_PASSWORD="NewPass123!"):
            admin = User.objects.create_user(
                username=settings.SEED_ADMIN_USERNAME,
                password="OldPass123!",
                is_staff=True,
                is_superuser=True,
            )
            self.assertTrue(admin.check_password("OldPass123!"))
            call_command("seed_demo_data", "--reset-admin-password", verbosity=0)
            admin.refresh_from_db()
            self.assertTrue(admin.check_password("NewPass123!"))
            self.assertFalse(admin.check_password("OldPass123!"))

    def test_seed_demo_data_with_reset_admin_password_and_missing_password_raises_error(self):
        """With --reset-admin-password and empty SEED_ADMIN_PASSWORD, raises CommandError."""
        with override_settings(SEED_ADMIN_PASSWORD=""):
            with self.assertRaises(CommandError):
                call_command(
                    "seed_demo_data",
                    "--reset-admin-password",
                    verbosity=0,
                )
