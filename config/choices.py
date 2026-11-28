"""Frozen TextChoices and location constants shared by all apps.

Status/severity values come from SRS Appendix A.2 and Plan.txt section 4.
Do not rename values: migration state, tests and templates depend on them.
"""

from django.db.models import TextChoices


class Severity(TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    CRITICAL = "critical", "Critical"


class Role(TextChoices):
    """Display-only role on accounts.Profile; permissions come from Groups."""

    CITIZEN = "citizen", "Citizen"
    VOLUNTEER = "volunteer", "Volunteer"
    ADMIN = "admin", "Admin"


class DisasterStatus(TextChoices):
    ACTIVE = "active", "Active"
    RESOLVED = "resolved", "Resolved"


class AlertStatus(TextChoices):
    ACTIVE = "active", "Active"
    RESOLVED = "resolved", "Resolved"


class EmergencyReportStatus(TextChoices):
    PENDING = "pending", "Pending"
    UNDER_REVIEW = "under_review", "Under review"
    RESPONDING = "responding", "Responding"
    RESOLVED = "resolved", "Resolved"


class HelpRequestStatus(TextChoices):
    PENDING = "pending", "Pending"
    ASSIGNED = "assigned", "Assigned"
    IN_PROGRESS = "in_progress", "In progress"
    FULFILLED = "fulfilled", "Fulfilled"


class VolunteerTaskStatus(TextChoices):
    ASSIGNED = "assigned", "Assigned"
    ACCEPTED = "accepted", "Accepted"
    COMPLETED = "completed", "Completed"


class HazardReportStatus(TextChoices):
    REPORTED = "reported", "Reported"
    VERIFIED = "verified", "Verified"
    FIXED = "fixed", "Fixed"
    REJECTED = "rejected", "Rejected"


class DamageReportStatus(TextChoices):
    SUBMITTED = "submitted", "Submitted"
    VERIFIED = "verified", "Verified"
    ASSESSED = "assessed", "Assessed"
    CLOSED = "closed", "Closed"


class DisasterType(TextChoices):
    FLOOD = "flood", "Flood"
    EARTHQUAKE = "earthquake", "Earthquake"
    CYCLONE = "cyclone", "Cyclone"
    LANDSLIDE = "landslide", "Landslide"
    FIRE = "fire", "Fire"
    HEATWAVE = "heatwave", "Heatwave"
    PANDEMIC = "pandemic", "Pandemic"
    OTHER = "other", "Other"


class ResourceType(TextChoices):
    SHELTER = "shelter", "Shelter"
    HOSPITAL = "hospital", "Hospital"
    FOOD = "food", "Food point"
    WATER = "water", "Water point"
    MEDICAL = "medical", "Medical help"
    RESCUE = "rescue", "Rescue team"
    OTHER = "other", "Other"


class HelpCategory(TextChoices):
    FOOD = "food", "Food"
    WATER = "water", "Water"
    SHELTER = "shelter", "Shelter"
    MEDICAL = "medical", "Medical"
    RESCUE = "rescue", "Rescue"
    OTHER = "other", "Other"


class ContactCategory(TextChoices):
    POLICE = "police", "Police"
    FIRE = "fire", "Fire"
    AMBULANCE = "ambulance", "Ambulance"
    HOSPITAL = "hospital", "Hospital"
    DISASTER_CONTROL = "disaster_control", "Disaster control room"
    OTHER = "other", "Other"


class Availability(TextChoices):
    """Volunteer availability (not the Resource availability status)."""

    ANY = "any", "Any time"
    WEEKDAYS = "weekdays", "Weekdays"
    WEEKENDS = "weekends", "Weekends"
    EVENINGS = "evenings", "Evenings"


class ResourceAvailability(TextChoices):
    """Resource directory availability status (team addition to the SRS)."""

    AVAILABLE = "available", "Available"
    LIMITED = "limited", "Limited"
    FULL = "full", "Full"
    CLOSED = "closed", "Closed"


class CheckInStatus(TextChoices):
    """'I'm Safe' check-in state (SRS FR-10.3)."""

    SAFE = "safe", "Safe"
    NEED_HELP = "need_help", "Need Help"


class HazardCategory(TextChoices):
    """Kinds of dangerous condition reported by citizens (team addition)."""

    POWER_LINE = "power_line", "Fallen power line"
    BLOCKED_ROAD = "blocked_road", "Blocked road"
    GAS_LEAK = "gas_leak", "Gas leak"
    WATER_LEAK = "water_leak", "Water leak"
    STRUCTURE = "structure", "Unsafe structure"
    OTHER = "other", "Other"


class DamageCategory(TextChoices):
    """Kinds of disaster damage reported by citizens (team addition)."""

    BUILDING = "building", "Building"
    ROAD = "road", "Road"
    CROPS = "crops", "Crops"
    LIVESTOCK = "livestock", "Livestock"
    WATER_SUPPLY = "water_supply", "Water supply"
    OTHER = "other", "Other"


# Punjab districts (India). Used by location dropdowns and the session filter.
PUNJAB_DISTRICTS = (
    ("amritsar", "Amritsar"),
    ("barnala", "Barnala"),
    ("bathinda", "Bathinda"),
    ("faridkot", "Faridkot"),
    ("fatehgarh_sahib", "Fatehgarh Sahib"),
    ("fazilka", "Fazilka"),
    ("ferozepur", "Ferozepur"),
    ("gurdaspur", "Gurdaspur"),
    ("hoshiarpur", "Hoshiarpur"),
    ("jalandhar", "Jalandhar"),
    ("kapurthala", "Kapurthala"),
    ("ludhiana", "Ludhiana"),
    ("malerkotla", "Malerkotla"),
    ("mansa", "Mansa"),
    ("moga", "Moga"),
    ("mohali", "Mohali"),
    ("pathankot", "Pathankot"),
    ("patiala", "Patiala"),
    ("rupnagar", "Rupnagar"),
    ("sangrur", "Sangrur"),
    ("shahid_bhagat_singh_nagar", "Shahid Bhagat Singh Nagar"),
    ("sri_muktsar_sahib", "Sri Muktsar Sahib"),
    ("tarn_taran", "Tarn Taran"),
)


# Bootstrap 5 badge colours for every status/severity value.
STATUS_BADGE_CLASSES = {
    # green / healthy
    "active": "success",
    "resolved": "success",
    "verified": "success",
    "fixed": "success",
    "fulfilled": "success",
    "completed": "success",
    "accepted": "success",
    # blue / in progress
    "responding": "info",
    "under_review": "info",
    "in_progress": "info",
    "assigned": "primary",
    "assessed": "primary",
    # amber / waiting
    "pending": "warning",
    "submitted": "warning",
    "reported": "warning",
    "low": "secondary",
    "medium": "warning",
    # red / urgent
    "high": "danger",
    "critical": "danger",
    "rejected": "danger",
    "closed": "secondary",
    # Resource availability status (team addition).
    "available": "success",
    "limited": "warning",
    "full": "danger",
    # Check-in status.
    "safe": "success",
    "need_help": "danger",
}
