"""Permission matrix used by setup_groups and its tests.

Codenames listed here are created by migrations. Missing permissions are
skipped (with a warning) so setup_groups can run between phases; re-run the
command after each new app's migrations are applied.
"""

# Security audit (SRS 3.2.15 / NFR-S3): Citizens and Volunteers must not hold
# permissions that can create/change/delete contacts, disasters, alerts, guides,
# resources, recovery updates or volunteer tasks. Those are Admin-only.
# They still submit their own data through views that enforce ownership.
CITIZEN_PERMISSIONS = (
    ("accounts", "change_profile"),
    ("reports", "add_emergencyreport"),
    ("reports", "add_helprequest"),
    ("reports", "add_hazardreport"),
    ("reports", "add_damagereport"),
    ("disasters", "add_safetycheckin"),
    ("disasters", "add_userchecklistprogress"),
)

VOLUNTEER_PERMISSIONS = CITIZEN_PERMISSIONS + (
    ("resources", "add_volunteerprofile"),
    ("resources", "change_volunteerprofile"),
)

ADMIN_APPS = ("accounts", "disasters", "reports", "resources", "auth")

GROUP_PERMISSIONS = {
    "Citizen": CITIZEN_PERMISSIONS,
    "Volunteer": VOLUNTEER_PERMISSIONS,
}
