"""Idempotent demo seed for the viva.

Refuses to run with DEBUG=False so production data can never be seeded by
accident. All created records carry the visible ``[SAMPLE]`` marker. Random
passwords for demo users are printed once and are never written to disk.
"""

import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from accounts.models import Profile
from config.choices import (
    Availability,
    ContactCategory,
    DamageCategory,
    DisasterStatus,
    DisasterType,
    EmergencyReportStatus,
    HazardCategory,
    HazardReportStatus,
    HelpCategory,
    HelpRequestStatus,
    ResourceAvailability,
    ResourceType,
    Severity,
    VolunteerTaskStatus,
)
from disasters.models import (
    Alert,
    ChecklistItem,
    Disaster,
    EmergencyContact,
    RecoveryUpdate,
    SafetyGuide,
)
from reports.models import (
    DamageReport,
    EmergencyReport,
    HazardReport,
    HelpRequest,
)
from resources.models import Resource, VolunteerProfile, VolunteerTask

User = get_user_model()
SAMPLE = "[SAMPLE]"


class Command(BaseCommand):
    help = "Load idempotent sample data for the demonstration (DEBUG=True only)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset-admin-password",
            action="store_true",
            default=False,
            help="Reset the admin password from SEED_ADMIN_PASSWORD even if the admin already exists.",
        )

    def handle(self, *args, **options):
        reset_admin_password = options.get("reset_admin_password", False)

        if not settings.DEBUG:
            raise CommandError(
                "seed_demo_data is disabled when DEBUG=False. "
                "Set DEBUG=True in .env before seeding a demonstration database."
            )
        if not settings.SEED_ADMIN_PASSWORD:
            raise CommandError(
                "SEED_ADMIN_PASSWORD is empty. Set SEED_ADMIN_* values in .env first."
            )

        call_command("setup_groups", verbosity=options.get("verbosity", 1))
        self.stdout.write("Seeding sample data (all records marked [SAMPLE])...")

        admin, citizen, volunteer, volunteer_profile = self._seed_users(
            reset_admin_password=reset_admin_password
        )
        d_flood, d_fire = self._seed_disasters()
        self._seed_alerts(d_flood, d_fire)
        self._seed_guides_and_checklists()
        self._seed_contacts(admin)
        self._seed_resources()
        report, sos = self._seed_reports(citizen, d_flood)
        help_open, help_assigned = self._seed_help_requests(citizen)
        self._seed_hazards_and_damage(citizen, d_flood)
        self._seed_volunteer_task(volunteer_profile, help_assigned, admin)
        self._seed_recovery_updates(d_flood)

        self.stdout.write(
            self.style.SUCCESS(
                "Demo data ready: admin, citizen, volunteer, disasters, alerts, "
                "guides, checklist items, contacts, resources, reports (including "
                "SOS), help requests, hazard/damage reports, a volunteer task and "
                "recovery updates."
            )
        )
        self.stdout.write(
            f"Sample report references: #{report.pk} (report), #{sos.pk} (SOS), "
            f"#{help_open.pk} / #{help_assigned.pk} (help requests)."
        )

    def _random_password(self):
        return secrets.token_urlsafe(12)

    def _seed_users(self, reset_admin_password=False):
        if reset_admin_password and not settings.SEED_ADMIN_PASSWORD:
            raise CommandError("SEED_ADMIN_PASSWORD is not set.")
        admin, created = User.objects.get_or_create(
            username=settings.SEED_ADMIN_USERNAME,
            defaults={
                "email": settings.SEED_ADMIN_EMAIL,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin.set_password(settings.SEED_ADMIN_PASSWORD)
            admin.save()
            self.stdout.write(
                f"Admin account created from SEED_ADMIN_* in .env: {admin.username}"
            )
        else:
            if reset_admin_password:
                admin.set_password(settings.SEED_ADMIN_PASSWORD)
                admin.save()
                self.stdout.write(
                    f"Admin password reset from SEED_ADMIN_* in .env: {admin.username}"
                )
        admin.groups.add(Group.objects.get(name="Admin"))

        citizen, created = User.objects.get_or_create(
            username="demo_citizen", defaults={"email": "demo_citizen@example.com"}
        )
        if created:
            password = self._random_password()
            citizen.set_password(password)
            citizen.save()
            self.stdout.write(f"Password for demo_citizen: {password}")
        citizen.groups.add(Group.objects.get(name="Citizen"))

        volunteer, created = User.objects.get_or_create(
            username="demo_volunteer", defaults={"email": "demo_volunteer@example.com"}
        )
        if created:
            password = self._random_password()
            volunteer.set_password(password)
            volunteer.save()
            self.stdout.write(f"Password for demo_volunteer: {password}")
        volunteer.groups.add(Group.objects.get(name="Volunteer"))

        profile, _ = VolunteerProfile.objects.get_or_create(
            user=volunteer,
            defaults={
                "skills": f"{SAMPLE} First aid and rescue",
                "availability": Availability.ANY,
                "preferred_district": "ludhiana",
                "phone": "9876543210",
                "bio": f"{SAMPLE} Volunteer for the SafeSphere demonstration.",
            },
        )
        return admin, citizen, volunteer, profile

    def _seed_disasters(self):
        flood, _ = Disaster.objects.get_or_create(
            name=f"{SAMPLE} Flood in Ludhiana",
            defaults={
                "disaster_type": DisasterType.FLOOD,
                "district": "ludhiana",
                "location": "Low-lying wards",
                "description": f"{SAMPLE} Monsoon flooding used for the demo.",
                "severity": Severity.HIGH,
                "status": DisasterStatus.ACTIVE,
            },
        )
        fire, _ = Disaster.objects.get_or_create(
            name=f"{SAMPLE} Fire in Patiala",
            defaults={
                "disaster_type": DisasterType.FIRE,
                "district": "patiala",
                "location": "Market area",
                "description": f"{SAMPLE} Resolved fire incident used for history.",
                "severity": Severity.MEDIUM,
                "status": DisasterStatus.RESOLVED,
            },
        )
        return flood, fire

    def _seed_alerts(self, flood, fire):
        Alert.objects.get_or_create(
            title=f"{SAMPLE} Critical flood warning",
            defaults={
                "disaster": flood,
                "message": f"{SAMPLE} Move to higher ground immediately.",
                "affected_location": "Wards 5 and 6",
                "instructions": f"{SAMPLE} Follow the evacuation route to the school shelter.",
                "severity": Severity.CRITICAL,
                "status": DisasterStatus.ACTIVE,
            },
        )
        Alert.objects.get_or_create(
            title=f"{SAMPLE} Fire contained",
            defaults={
                "disaster": fire,
                "message": f"{SAMPLE} The market fire is now contained.",
                "affected_location": "Main bazaar",
                "instructions": f"{SAMPLE} Avoid the area while cleanup continues.",
                "severity": Severity.LOW,
                "status": DisasterStatus.RESOLVED,
            },
        )

    def _seed_guides_and_checklists(self):
        guides = (
            ("Before a flood", DisasterType.FLOOD, "Keep documents in a waterproof bag."),
            ("During an earthquake", DisasterType.EARTHQUAKE, "Drop, cover and hold on."),
            ("Fire safety", DisasterType.FIRE, "Use the stairs, never the lift."),
            ("Cyclone preparation", DisasterType.CYCLONE, "Secure loose objects outdoors."),
            ("Landslide warning signs", DisasterType.LANDSLIDE, "Watch for cracked ground."),
            ("Emergency kit", DisasterType.OTHER, "Water, torch, first aid and copies of IDs."),
            ("First aid basics", DisasterType.OTHER, "Stop bleeding and call for help."),
        )
        for title, disaster_type, content in guides:
            guide, _ = SafetyGuide.objects.get_or_create(
                title=f"{SAMPLE} {title}",
                defaults={
                    "disaster_type": disaster_type,
                    "content": f"{SAMPLE} {content}",
                },
            )
            ChecklistItem.objects.get_or_create(
                guide=guide,
                title=f"{SAMPLE} Prepare your family plan",
                defaults={
                    "description": f"{SAMPLE} Agree on a meeting point.",
                    "sort_order": 1,
                },
            )
            ChecklistItem.objects.get_or_create(
                guide=guide,
                title=f"{SAMPLE} Store drinking water",
                defaults={
                    "description": f"{SAMPLE} Keep three litres per person for a day.",
                    "sort_order": 2,
                },
            )

    def _seed_contacts(self, admin):
        contacts = (
            ("Police control room", "112", ContactCategory.POLICE),
            ("Fire service", "101", ContactCategory.FIRE),
            ("Ambulance", "108", ContactCategory.AMBULANCE),
            ("Civil hospital", "9876543211", ContactCategory.HOSPITAL),
            ("District disaster control", "9876543212", ContactCategory.DISASTER_CONTROL),
        )
        for name, phone, category in contacts:
            EmergencyContact.objects.get_or_create(
                name=f"{SAMPLE} {name}",
                category=category,
                defaults={
                    "phone": phone,
                    "description": f"{SAMPLE} Emergency services directory entry.",
                    "user": admin,
                },
            )

    def _seed_resources(self):
        resources = (
            ("School shelter", ResourceType.SHELTER, "ludhiana", "School Road", "9876543220", 250),
            ("Civil hospital", ResourceType.HOSPITAL, "ludhiana", "Hospital Road", "9876543221", 120),
            ("Food distribution point", ResourceType.FOOD, "patiala", "Market Road", "9876543222", 500),
            ("Water tanker point", ResourceType.WATER, "moga", "Bus Stand", "9876543223", 1000),
        )
        for name, resource_type, district, address, phone, capacity in resources:
            Resource.objects.get_or_create(
                name=f"{SAMPLE} {name}",
                defaults={
                    "resource_type": resource_type,
                    "district": district,
                    "address": f"{SAMPLE} {address}",
                    "contact_number": phone,
                    "availability_status": ResourceAvailability.AVAILABLE,
                    "availability_notes": f"{SAMPLE} Available during the demonstration.",
                    "capacity": capacity,
                    "latitude": "30.901000",
                    "longitude": "75.857300",
                },
            )

    def _seed_reports(self, citizen, flood):
        report, _ = EmergencyReport.objects.get_or_create(
            reporter=citizen,
            title=f"{SAMPLE} Water entering homes",
            defaults={
                "description": f"{SAMPLE} Water is entering homes in Ward 5.",
                "location": "Ward 5",
                "district": "ludhiana",
                "severity": Severity.HIGH,
                "disaster_type": DisasterType.FLOOD,
                "contact_phone": "9876543210",
                "disaster": flood,
                "status": EmergencyReportStatus.PENDING,
            },
        )
        sos, _ = EmergencyReport.objects.get_or_create(
            reporter=citizen,
            title=f"{SAMPLE} SOS - Gas leak",
            defaults={
                "description": f"{SAMPLE} Strong gas smell near the market.",
                "location": "Main bazaar",
                "district": "ludhiana",
                "severity": Severity.CRITICAL,
                "disaster_type": DisasterType.FIRE,
                "contact_phone": "9876543210",
                "is_sos": True,
                "status": EmergencyReportStatus.PENDING,
            },
        )
        return report, sos

    def _seed_help_requests(self, citizen):
        open_request, _ = HelpRequest.objects.get_or_create(
            requester=citizen,
            description=f"{SAMPLE} Need food for four people",
            defaults={
                "category": HelpCategory.FOOD,
                "location": "Patiala",
                "district": "patiala",
                "people_affected": 4,
                "severity": Severity.MEDIUM,
                "contact_phone": "9876543210",
                "status": HelpRequestStatus.PENDING,
            },
        )
        assigned_request, _ = HelpRequest.objects.get_or_create(
            requester=citizen,
            description=f"{SAMPLE} Need transport to shelter",
            defaults={
                "category": HelpCategory.SHELTER,
                "location": "Ludhiana",
                "district": "ludhiana",
                "people_affected": 2,
                "severity": Severity.HIGH,
                "contact_phone": "9876543210",
                "status": HelpRequestStatus.ASSIGNED,
            },
        )
        return open_request, assigned_request

    def _seed_hazards_and_damage(self, citizen, flood):
        HazardReport.objects.get_or_create(
            reporter=citizen,
            title=f"{SAMPLE} Fallen power line",
            defaults={
                "category": HazardCategory.POWER_LINE,
                "description": f"{SAMPLE} Sparks on the road near the bridge.",
                "severity": Severity.HIGH,
                "district": "ludhiana",
                "location": "Bridge road",
                "status": HazardReportStatus.REPORTED,
            },
        )
        DamageReport.objects.get_or_create(
            reporter=citizen,
            description=f"{SAMPLE} Roof damaged by flood",
            defaults={
                "category": DamageCategory.BUILDING,
                "severity": Severity.HIGH,
                "district": "ludhiana",
                "location": "Ward 5",
                "disaster": flood,
                "status": "submitted",
            },
        )

    def _seed_volunteer_task(self, profile, help_request, admin):
        VolunteerTask.objects.get_or_create(
            volunteer=profile,
            help_request=help_request,
            defaults={"assigned_by": admin, "status": VolunteerTaskStatus.ASSIGNED},
        )

    def _seed_recovery_updates(self, flood):
        RecoveryUpdate.objects.get_or_create(
            disaster=flood,
            title=f"{SAMPLE} Relief camp opened",
            defaults={"message": f"{SAMPLE} Relief camp is open at the community hall."},
        )
