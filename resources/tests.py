from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from config.choices import (
    AlertStatus,
    Availability,
    DisasterType,
    HelpCategory,
    HelpRequestStatus,
    PUNJAB_DISTRICTS,
    ResourceAvailability,
    ResourceType,
    Severity,
    VolunteerTaskStatus,
)
from disasters.models import Alert, Disaster
from reports.models import HelpRequest

from .models import Resource, VolunteerProfile, VolunteerTask

User = get_user_model()


class ResourceModelTests(TestCase):
    def test_fields_defaults_and_str(self):
        resource = Resource.objects.create(
            name="City Hospital",
            resource_type=ResourceType.HOSPITAL,
            district="ludhiana",
            address="Main Road",
            contact_number="9876543210",
        )
        self.assertIsNone(resource.latitude)
        self.assertIsNone(resource.longitude)
        self.assertIsNone(resource.capacity)
        self.assertEqual(resource.availability_status, ResourceAvailability.AVAILABLE)
        self.assertEqual(resource.availability_notes, "")
        self.assertEqual(str(resource), "City Hospital (Hospital)")

    def test_capacity_and_availability_status(self):
        resource = Resource.objects.create(
            name="Relief Camp",
            resource_type=ResourceType.SHELTER,
            district="patiala",
            address="Ground",
            contact_number="9999999999",
            capacity=250,
            availability_status=ResourceAvailability.LIMITED,
        )
        resource.full_clean()
        self.assertEqual(resource.capacity, 250)
        self.assertEqual(resource.availability_status, "limited")
        self.assertEqual(
            [value for value, _label in ResourceAvailability.choices],
            ["available", "limited", "full", "closed"],
        )

    def test_coordinates_can_be_saved_without_extra_migration(self):
        resource = Resource.objects.create(
            name="Relief Camp",
            resource_type=ResourceType.SHELTER,
            district="patiala",
            address="Ground",
            contact_number="9999999999",
            latitude="30.901000",
            longitude="75.857300",
        )
        resource.refresh_from_db()
        self.assertEqual(str(resource.latitude), "30.901000")
        self.assertEqual(str(resource.longitude), "75.857300")

    def test_ordering_is_by_name(self):
        Resource.objects.create(
            name="Z Water", resource_type=ResourceType.WATER, district="moga",
            address="A", contact_number="1",
        )
        Resource.objects.create(
            name="A Food", resource_type=ResourceType.FOOD, district="moga",
            address="B", contact_number="2",
        )
        self.assertEqual([r.name for r in Resource.objects.all()], ["A Food", "Z Water"])


class VolunteerProfileModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="helper", password="SafePass123!")

    def test_defaults_and_str(self):
        profile = VolunteerProfile.objects.create(user=self.user, skills="First aid")
        self.assertEqual(profile.availability, Availability.ANY)
        self.assertEqual(profile.preferred_district, "")
        self.assertEqual(str(profile), "Volunteer: helper")
        self.assertEqual(self.user.volunteer_profile, profile)

    def test_one_profile_per_user_is_enforced_by_database(self):
        VolunteerProfile.objects.create(user=self.user, skills="Rescue")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                VolunteerProfile.objects.create(user=self.user, skills="Duplicate")

    def test_user_deletion_cascades_to_profile(self):
        profile = VolunteerProfile.objects.create(user=self.user, skills="Cooking")
        self.user.delete()
        self.assertFalse(VolunteerProfile.objects.filter(pk=profile.pk).exists())


class ResourcesAdminTests(TestCase):
    def test_models_are_registered(self):
        for model in (Resource, VolunteerProfile):
            self.assertTrue(admin.site.is_registered(model))
            model_admin = admin.site._registry[model]
            self.assertTrue(model_admin.list_display)
            self.assertTrue(model_admin.list_filter)
            self.assertTrue(model_admin.search_fields)


class Phase7Base(TestCase):
    def setUp(self):
        self.client.raise_request_exception = False
        self.citizen = User.objects.create_user(username="citizen", password="SafePass123!")
        self.volunteer = User.objects.create_user(username="helper", password="SafePass123!")
        self.admin = User.objects.create_user(
            username="staffadmin", password="SafePass123!", is_staff=True
        )
        call_command("setup_groups", verbosity=0)
        self.volunteer.groups.add(Group.objects.get(name="Volunteer"))
        self.admin.groups.add(Group.objects.get(name="Admin"))

    def make_resource(self, **overrides):
        data = {
            "name": "City Hospital",
            "resource_type": ResourceType.HOSPITAL,
            "district": "ludhiana",
            "address": "Main Road",
            "contact_number": "9876543210",
        }
        data.update(overrides)
        return Resource.objects.create(**data)

    def resource_payload(self, **overrides):
        data = {
            "name": "Relief Camp",
            "resource_type": ResourceType.SHELTER,
            "district": "patiala",
            "address": "Ground Road",
            "contact_number": "9876543210",
            "availability_status": ResourceAvailability.AVAILABLE,
            "availability_notes": "Open 24 hours",
            "capacity": 100,
            "latitude": "",
            "longitude": "",
        }
        data.update(overrides)
        return data

    def volunteer_payload(self, **overrides):
        data = {
            "skills": "First aid",
            "availability": Availability.WEEKENDS,
            "preferred_district": "ludhiana",
            "phone": "9876543210",
            "bio": "Retired nurse",
        }
        data.update(overrides)
        return data


class Phase7PublicResourceTests(Phase7Base):
    def test_public_list_and_detail(self):
        resource = self.make_resource(capacity=40)
        response = self.client.get(reverse("resources:resource_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, resource.name)
        detail = self.client.get(reverse("resources:resource_detail", args=[resource.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "Capacity: 40")
        missing = self.client.get(reverse("resources:resource_detail", args=[9999]))
        self.assertEqual(missing.status_code, 404)
        self.assertTemplateUsed(missing, "404.html")

    def test_search_type_and_district_filters(self):
        self.make_resource(name="City Hospital", resource_type=ResourceType.HOSPITAL, district="ludhiana")
        self.make_resource(name="Village Water", resource_type=ResourceType.WATER, district="moga")
        search = self.client.get(reverse("resources:resource_list"), {"q": "water"})
        self.assertContains(search, "Village Water")
        self.assertNotContains(search, "City Hospital")
        by_type = self.client.get(reverse("resources:resource_list"), {"type": ResourceType.HOSPITAL})
        self.assertContains(by_type, "City Hospital")
        self.assertNotContains(by_type, "Village Water")
        by_district = self.client.get(reverse("resources:resource_list"), {"district": "moga"})
        self.assertContains(by_district, "Village Water")
        self.assertNotContains(by_district, "City Hospital")

    def test_pagination_is_ten_per_page(self):
        for index in range(12):
            self.make_resource(name=f"Resource {index}")
        first = self.client.get(reverse("resources:resource_list"))
        self.assertEqual(len(first.context["page_obj"].object_list), 10)
        self.assertTrue(first.context["page_obj"].has_next())
        second = self.client.get(reverse("resources:resource_list"), {"page": 2})
        self.assertEqual(len(second.context["page_obj"].object_list), 2)

    def test_preferred_location_defaults_and_alert_filtering(self):
        self.make_resource(name="Ludhiana Hospital", district="ludhiana")
        self.make_resource(name="Moga Water", district="moga", resource_type=ResourceType.WATER)

        response = self.client.post(
            reverse("disasters:preferred_location"),
            {"district": "ludhiana", "next": reverse("resources:resource_list")},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session["preferred_district"], "ludhiana")
        page = self.client.get(reverse("resources:resource_list"))
        self.assertContains(page, "Ludhiana Hospital")
        self.assertNotContains(page, "Moga Water")

        override = self.client.get(reverse("resources:resource_list"), {"district": "moga"})
        self.assertContains(override, "Moga Water")

        cleared = self.client.post(
            reverse("disasters:preferred_location"),
            {"clear": "1", "next": reverse("resources:resource_list")},
        )
        self.assertEqual(cleared.status_code, 302)
        self.assertNotIn("preferred_district", self.client.session)

        disaster_l = Disaster.objects.create(
            name="Flood L", disaster_type=DisasterType.FLOOD, district="ludhiana"
        )
        disaster_m = Disaster.objects.create(
            name="Flood M", disaster_type=DisasterType.FLOOD, district="moga"
        )
        Alert.objects.create(
            disaster=disaster_l, title="Alert L", message="m", instructions="i", severity=Severity.HIGH
        )
        Alert.objects.create(
            disaster=disaster_m, title="Alert M", message="m", instructions="i", severity=Severity.HIGH
        )
        self.client.post(reverse("disasters:preferred_location"), {"district": "ludhiana"})
        alerts = self.client.get(reverse("disasters:alert_list"))
        self.assertContains(alerts, "Alert L")
        self.assertNotContains(alerts, "Alert M")

    def test_invalid_preferred_district_is_ignored(self):
        url = reverse("disasters:preferred_location")
        self.client.post(url, {"district": "ludhiana"})
        response = self.client.post(
            url, {"district": "not-a-district", "next": reverse("resources:resource_list")},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.session["preferred_district"], "ludhiana")
        self.assertNotContains(response, "valid Punjab district")

        fresh = Client()
        fresh.post(url, {"district": "nowhere"})
        self.assertNotIn("preferred_district", fresh.session)


class Phase7AdminResourceTests(Phase7Base):
    def test_admin_pages_require_permissions(self):
        create_url = reverse("resources:resource_create")
        self.assertEqual(self.client.get(create_url).status_code, 302)
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get(create_url).status_code, 403)
        self.assertNotContains(self.client.get(reverse("resources:resource_list")), "New resource")

    def test_admin_crud_and_validation(self):
        self.client.force_login(self.admin)
        create_url = reverse("resources:resource_create")
        response = self.client.post(create_url, self.resource_payload(), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "created")
        created = Resource.objects.get(name="Relief Camp")
        self.assertEqual(created.capacity, 100)

        bad_phone = self.client.post(
            create_url, self.resource_payload(name="Bad phone", contact_number="123")
        )
        self.assertEqual(bad_phone.status_code, 200)
        self.assertFalse(Resource.objects.filter(name="Bad phone").exists())

        bad_capacity = self.client.post(
            create_url, self.resource_payload(name="Negative", capacity=-1)
        )
        self.assertEqual(bad_capacity.status_code, 200)
        self.assertFalse(Resource.objects.filter(name="Negative").exists())

        update_url = reverse("resources:resource_update", args=[created.pk])
        self.client.post(update_url, self.resource_payload(name="Updated Camp", capacity=0))
        created.refresh_from_db()
        self.assertEqual(created.name, "Updated Camp")
        self.assertEqual(created.capacity, 0)

        delete_url = reverse("resources:resource_delete", args=[created.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 200)
        self.assertTrue(Resource.objects.filter(pk=created.pk).exists())
        self.client.post(delete_url)
        self.assertFalse(Resource.objects.filter(pk=created.pk).exists())


class Phase7VolunteerTests(Phase7Base):
    def test_volunteer_profile_create_update_and_prg(self):
        url = reverse("resources:volunteer_register")
        self.client.force_login(self.volunteer)
        response = self.client.post(url, self.volunteer_payload(), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "created")
        profile = VolunteerProfile.objects.get(user=self.volunteer)
        self.assertEqual(profile.skills, "First aid")

        self.client.post(url, self.volunteer_payload(skills="Rescue", phone="+919876543210"))
        self.assertEqual(VolunteerProfile.objects.filter(user=self.volunteer).count(), 1)
        profile.refresh_from_db()
        self.assertEqual(profile.skills, "Rescue")
        self.assertEqual(profile.phone, "+919876543210")

    def test_invalid_volunteer_phone_is_rejected(self):
        self.client.force_login(self.volunteer)
        response = self.client.post(
            reverse("resources:volunteer_register"), self.volunteer_payload(phone="abc")
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(VolunteerProfile.objects.exists())

    def test_citizens_are_refused_with_a_message(self):
        self.client.force_login(self.citizen)
        response = self.client.get(reverse("resources:volunteer_register"), follow=True)
        self.assertRedirects(response, reverse("core:dashboard"))
        self.assertContains(response, "Only volunteers")
        self.assertFalse(VolunteerProfile.objects.exists())

    def test_volunteer_sees_open_help_requests_read_only(self):
        user = User.objects.create_user(username="requester", password="SafePass123!")
        HelpRequest.objects.create(
            requester=user, category=HelpCategory.FOOD, description="Open one",
            location="Patiala", district="patiala", severity=Severity.HIGH,
            status=HelpRequestStatus.PENDING,
        )
        HelpRequest.objects.create(
            requester=user, category=HelpCategory.WATER, description="Closed one",
            location="Moga", district="moga", severity=Severity.LOW,
            status=HelpRequestStatus.FULFILLED,
        )
        self.client.force_login(self.volunteer)
        page = self.client.get(reverse("resources:volunteer_task_list"))
        self.assertContains(page, "Food")
        self.assertContains(page, "Patiala")
        self.assertNotContains(page, "Closed one")
        self.assertNotContains(page, "Assign")

        self.client.force_login(self.citizen)
        refused = self.client.get(reverse("resources:volunteer_task_list"), follow=True)
        self.assertRedirects(refused, reverse("core:dashboard"))
        self.assertContains(refused, "Only volunteers")

    def test_volunteer_page_hides_private_request_details(self):
        requester = User.objects.create_user(username="secretrequester", password="SafePass123!")
        HelpRequest.objects.create(
            requester=requester,
            category=HelpCategory.MEDICAL,
            description="CONFIDENTIAL_SECRET_NOTE",
            location="123 Secret Lane",
            district="patiala",
            people_affected=3,
            contact_phone="+919876543210",
            severity=Severity.CRITICAL,
            status=HelpRequestStatus.PENDING,
        )
        self.client.force_login(self.volunteer)
        page = self.client.get(reverse("resources:volunteer_task_list"))
        self.assertEqual(page.status_code, 200)
        for hidden in (
            "secretrequester",
            "123 Secret Lane",
            "+919876543210",
            "CONFIDENTIAL_SECRET_NOTE",
        ):
            self.assertNotContains(page, hidden)
        # Only the permitted fields are shown.
        self.assertContains(page, "Medical")
        self.assertContains(page, "Patiala")
        self.assertContains(page, "3 people")


class Phase8TaskBase(TestCase):
    def setUp(self):
        self.client.raise_request_exception = False
        self.citizen = User.objects.create_user(username="requester", password="SafePass123!")
        self.admin = User.objects.create_user(
            username="staffadmin", password="SafePass123!", is_staff=True
        )
        self.volunteer1 = User.objects.create_user(username="helper1", password="SafePass123!")
        self.volunteer2 = User.objects.create_user(username="helper2", password="SafePass123!")
        call_command("setup_groups", verbosity=0)
        self.admin.groups.add(Group.objects.get(name="Admin"))
        for user in (self.volunteer1, self.volunteer2):
            user.groups.add(Group.objects.get(name="Volunteer"))
        self.profile1 = VolunteerProfile.objects.create(user=self.volunteer1, skills="First aid")
        self.profile2 = VolunteerProfile.objects.create(user=self.volunteer2, skills="Rescue")

    def make_help(self, description="Need food", **overrides):
        data = {
            "requester": self.citizen,
            "category": HelpCategory.FOOD,
            "description": description,
            "location": "Secret Lane 42",
            "district": "patiala",
            "people_affected": 3,
            "severity": Severity.HIGH,
            "contact_phone": "+919876543210",
            "status": HelpRequestStatus.PENDING,
        }
        data.update(overrides)
        return HelpRequest.objects.create(**data)

    def assign_payload(self, help_request, profiles):
        return {
            "help_request": help_request.pk,
            "volunteers": [profile.pk for profile in profiles],
        }


class Phase8AssignmentTests(Phase8TaskBase):
    def test_admin_only_assignment_duplicate_and_multiple_volunteers(self):
        help_request = self.make_help()
        url = reverse("resources:task_assign")
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(
            url, self.assign_payload(help_request, [self.profile1, self.profile2]), follow=True
        )
        self.assertContains(response, "Assigned 2")
        self.assertEqual(VolunteerTask.objects.filter(help_request=help_request).count(), 2)

        duplicate = self.client.post(
            url, self.assign_payload(help_request, [self.profile1]), follow=True
        )
        self.assertContains(duplicate, "already assigned")
        self.assertEqual(VolunteerTask.objects.filter(help_request=help_request).count(), 2)
        task = VolunteerTask.objects.get(volunteer=self.profile1, help_request=help_request)
        self.assertEqual(task.assigned_by, self.admin)
        self.assertEqual(task.status, VolunteerTaskStatus.ASSIGNED)

    def test_duplicate_constraint_enforced_by_database(self):
        help_request = self.make_help()
        VolunteerTask.objects.create(
            volunteer=self.profile1, help_request=help_request, assigned_by=self.admin
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                VolunteerTask.objects.create(
                    volunteer=self.profile1, help_request=help_request, assigned_by=self.admin
                )

    def test_assigned_volunteers_shown_on_help_request_detail(self):
        help_request = self.make_help()
        VolunteerTask.objects.create(volunteer=self.profile1, help_request=help_request)
        VolunteerTask.objects.create(volunteer=self.profile2, help_request=help_request)
        self.client.force_login(self.citizen)
        page = self.client.get(reverse("reports:help_detail", args=[help_request.pk]))
        self.assertContains(page, "helper1")
        self.assertContains(page, "helper2")


class Phase8TaskWorkflowTests(Phase8TaskBase):
    def setUp(self):
        super().setUp()
        self.help_request = self.make_help()
        self.task = VolunteerTask.objects.create(
            volunteer=self.profile1, help_request=self.help_request, assigned_by=self.admin
        )

    def test_my_tasks_visibility_and_open_list_hides_private_fields(self):
        self.client.force_login(self.volunteer1)
        mine = self.client.get(reverse("resources:task_list_my"))
        self.assertContains(mine, "Secret Lane 42")
        self.assertContains(mine, "+919876543210")

        open_list = self.client.get(reverse("resources:volunteer_task_list"))
        self.assertNotContains(open_list, "Secret Lane 42")
        self.assertNotContains(open_list, "+919876543210")

        self.client.force_login(self.volunteer2)
        other = self.client.get(reverse("resources:task_list_my"))
        self.assertNotContains(other, "Secret Lane 42")
        self.assertNotContains(other, "+919876543210")

    def test_other_volunteer_and_citizen_cannot_update_task(self):
        accept_url = reverse("resources:task_accept", args=[self.task.pk])
        complete_url = reverse("resources:task_complete", args=[self.task.pk])
        for user in (self.volunteer2, self.citizen):
            self.client.force_login(user)
            self.assertEqual(self.client.post(accept_url).status_code, 404)
            self.assertEqual(self.client.post(complete_url).status_code, 404)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, VolunteerTaskStatus.ASSIGNED)

        self.client.force_login(self.volunteer1)
        self.assertEqual(self.client.get(accept_url).status_code, 405)

    def test_forward_only_accept_and_complete_do_not_change_help_status(self):
        accept_url = reverse("resources:task_accept", args=[self.task.pk])
        complete_url = reverse("resources:task_complete", args=[self.task.pk])
        self.client.force_login(self.volunteer1)

        self.client.post(complete_url)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, VolunteerTaskStatus.ASSIGNED)

        self.client.post(accept_url)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, VolunteerTaskStatus.ACCEPTED)
        self.client.post(accept_url)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, VolunteerTaskStatus.ACCEPTED)

        self.client.post(complete_url)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, VolunteerTaskStatus.COMPLETED)

        self.help_request.refresh_from_db()
        self.assertEqual(self.help_request.status, HelpRequestStatus.PENDING)

    def test_volunteer_task_admin_registration(self):
        self.assertTrue(admin.site.is_registered(VolunteerTask))
        model_admin = admin.site._registry[VolunteerTask]
        self.assertTrue(model_admin.list_display)
        self.assertTrue(model_admin.list_filter)
        self.assertTrue(model_admin.search_fields)


class Phase8Stage4PermissionTests(Phase8TaskBase):
    def test_volunteer_group_permissions_are_exact_and_exclude_add_volunteertask(self):
        volunteer_group = Group.objects.get(name="Volunteer")
        actual = set(
            volunteer_group.permissions.values_list("content_type__app_label", "codename")
        )
        expected = {
            ("accounts", "change_profile"),
            ("reports", "add_emergencyreport"),
            ("reports", "add_helprequest"),
            ("reports", "add_hazardreport"),
            ("reports", "add_damagereport"),
            ("disasters", "add_safetycheckin"),
            ("disasters", "add_userchecklistprogress"),
            ("resources", "add_volunteerprofile"),
            ("resources", "change_volunteerprofile"),
        }
        self.assertEqual(actual, expected)
        self.assertNotIn("add_volunteertask", {codename for _app, codename in actual})
        self.assertNotIn("change_volunteertask", {codename for _app, codename in actual})
        self.assertFalse(self.volunteer1.has_perm("resources.add_volunteertask"))

    def test_citizen_opening_my_tasks_is_redirected_with_a_message(self):
        self.client.force_login(self.citizen)
        response = self.client.get(reverse("resources:task_list_my"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("resources:volunteer_register"))
        followed = self.client.get(response.url, follow=True)
        self.assertContains(followed, "Register a volunteer profile first.")


class VolunteerNavTests(Phase7Base):
    def test_volunteer_with_profile_sees_my_tasks_everywhere(self):
        VolunteerProfile.objects.create(user=self.volunteer, skills="First aid")
        self.client.force_login(self.volunteer)

        dashboard = self.client.get(reverse("core:dashboard"))
        self.assertContains(dashboard, 'href="/volunteers/my-tasks/"')
        self.assertContains(dashboard, "My tasks")
        self.assertNotContains(dashboard, "Become a volunteer")

        home = self.client.get(reverse("core:home"))
        self.assertContains(home, 'href="/volunteers/my-tasks/"')

    def test_volunteer_without_profile_sees_become_a_volunteer(self):
        self.client.force_login(self.volunteer)
        dashboard = self.client.get(reverse("core:dashboard"))
        self.assertContains(dashboard, 'href="/volunteers/register/"')
        self.assertContains(dashboard, "Become a volunteer")
        self.assertNotContains(dashboard, 'href="/volunteers/my-tasks/"')

    def test_citizen_and_admin_without_volunteer_membership_see_no_links(self):
        for user in (self.citizen, self.admin):
            self.client.force_login(user)
            page = self.client.get(reverse("core:dashboard"))
            self.assertNotContains(page, 'href="/volunteers/my-tasks/"')
            self.assertNotContains(page, 'href="/volunteers/register/"')
