from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from config.choices import Availability, ResourceAvailability, ResourceType

from .models import Resource, VolunteerProfile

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
