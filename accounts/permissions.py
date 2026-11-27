"""Permission matrix used by setup_groups and its tests.

Codenames listed here are created by migrations. Missing permissions are
skipped (with a warning) so setup_groups can run between phases; re-run the
command after each new app's migrations are applied.
"""

CITIZEN_PERMISSIONS = (
    ("accounts", "change_profile"),
    ("reports", "add_emergencyreport"),
    ("reports", "add_helprequest"),
    ("reports", "add_hazardreport"),
    ("reports", "add_damagereport"),
    ("disasters", "add_safetycheckin"),
    ("disasters", "add_emergencycontact"),
    ("disasters", "add_userchecklistprogress"),
)

VOLUNTEER_PERMISSIONS = CITIZEN_PERMISSIONS + (
    ("resources", "add_volunteerprofile"),
    ("resources", "change_volunteerprofile"),
    ("resources", "change_volunteertask"),
)

ADMIN_APPS = ("accounts", "disasters", "reports", "resources", "auth")

GROUP_PERMISSIONS = {
    "Citizen": CITIZEN_PERMISSIONS,
    "Volunteer": VOLUNTEER_PERMISSIONS,
}
