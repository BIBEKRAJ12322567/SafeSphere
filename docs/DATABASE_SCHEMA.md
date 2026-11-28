# DATABASE_SCHEMA.md

Frozen schema for SafeSphere. Model, field and URL names here are **not** to be renamed (NFR-M2). All classes below use Django 5 conventions; `TextChoices` values live in `config/choices.py`. Field names and constraints are the implementation contract for all apps.

## Shared choices (`config/choices.py`)

| Class | Values (label) |
| --- | --- |
| `Severity` | `low`, `medium`, `high`, `critical` |
| `Role` | `citizen`, `volunteer`, `admin` (display only; never self-selectable) |
| `DisasterStatus`, `AlertStatus` | `active`, `resolved` |
| `EmergencyReportStatus` | `pending`, `under_review`, `responding`, `resolved` |
| `HelpRequestStatus` | `pending`, `assigned`, `in_progress`, `fulfilled` |
| `VolunteerTaskStatus` | `assigned`, `accepted`, `completed` |
| `HazardReportStatus` | `reported`, `verified`, `fixed`, `rejected` |
| `DamageReportStatus` | `submitted`, `verified`, `assessed`, `closed` |
| `DisasterType` | `flood`, `earthquake`, `cyclone`, `landslide`, `fire`, `heatwave`, `pandemic`, `other` |
| `ResourceType` | `shelter`, `hospital`, `food`, `water`, `medical`, `rescue`, `other` |
| `HelpCategory` | `food`, `water`, `shelter`, `medical`, `rescue`, `other` |
| `ContactCategory` | `police`, `fire`, `ambulance`, `hospital`, `disaster_control`, `other` |
| `Availability` | `any`, `weekdays`, `weekends`, `evenings` — volunteer availability, **not** the Resource status |
| `ResourceAvailability` | `available`, `limited`, `full`, `closed` — Resource status (team addition) |
| `CheckInStatus` | `safe`, `need_help` — check-in status (team addition for FR-10.3) |
| `HazardCategory` | `power_line`, `blocked_road`, `gas_leak`, `water_leak`, `structure`, `other` — hazard kind (team addition) |
| `DamageCategory` | `building`, `road`, `crops`, `livestock`, `water_supply`, `other` — damage kind (team addition) |
| `PUNJAB_DISTRICTS` | Amritsar, Barnala, Bathinda, Faridkot, Fatehgarh Sahib, Fazilka, Ferozepur, Gurdaspur, Hoshiarpur, Jalandhar, Kapurthala, Ludhiana, Malerkotla, Mansa, Moga, Mohali, Pathankot, Patiala, Rupnagar, Sangrur, Shahid Bhagat Singh Nagar, Sri Muktsar Sahib, Tarn Taran |

All models include `created_at = DateTimeField(auto_now_add=True)` and `updated_at = DateTimeField(auto_now=True)` unless stated otherwise.

## SRS naming differences and team additions

The frozen field names below are kept; where the SRS uses different wording, **both names are recorded here instead of silently renaming anything**:

| SRS wording | Frozen field name(s) | Note |
| --- | --- | --- |
| Resource "type" | `Resource.resource_type` | SRS says "type"; docs/code use `resource_type` |
| Resource "address or area" | `Resource.address` + `Resource.district` | Split into street address and Punjab district |
| Resource "availability notes" | `Resource.availability_notes` | Free text, kept separate from the new `availability_status` |
| Help request "number of people affected" | `HelpRequest.people_affected` | Same concept, shorter name |
| Alert "title, message, severity, status" | `Alert.title`, `Alert.message`, ... | Unchanged; `affected_location` and `instructions` are new team additions |
| Safety guide "guide title, related disaster type, content" | `SafetyGuide.title`, `SafetyGuide.disaster_type`, `SafetyGuide.content` | Unchanged; `slug` is a new team addition |
| Emergency report "description, location, severity, optional related disaster" | `EmergencyReport.description`, `location`, `severity`, `disaster` | Unchanged; `title` and `contact_phone` are new team additions |
| Help request "category, description, location, number of people affected, severity" | `HelpRequest.category`, ... | `contact_phone` is a new team addition |

New fields added during Phase 4 alignment are marked **(team addition)** below. They extend the SRS; they do not replace any SRS-derived field.

## Image uploads

`EmergencyReport.photo`, `HazardReport.photo` and `DamageReport.photo` are `ImageField(upload_to=..., blank=True)` using the shared validator in `core/validators.py`:

- Content type must be `image/jpeg` or `image/png`
- Maximum size 5 MB (5 × 1024 × 1024 bytes)
- Stored under `media/` with `MEDIA_URL="/media/"`; `media/` is gitignored

## Phone numbers (team addition)

`EmergencyReport.contact_phone` and `HelpRequest.contact_phone` are optional `CharField(max_length=15, blank=True)` using `core.validators.validate_phone_number`: 10–13 digits with an optional leading `+`. Blank values are allowed. `Profile.phone`, `VolunteerProfile.phone` and `Resource.contact_number` keep their existing plain `CharField`s.

## accounts (Must)

### Profile
| Field | Type / options |
| --- | --- |
| `user` | `OneToOneField(User, on_delete=CASCADE, related_name="profile")` |
| `role` | `CharField(Role.choices, default=Role.CITIZEN)` — display only |
| `phone` | `CharField(max_length=15, blank=True)` |
| `address` | `CharField(max_length=255, blank=True)` |
| `district` | `CharField(max_length=60, choices=PUNJAB_DISTRICTS, blank=True)` |

Constraint: one-to-one with `User` implies unique. A `post_save` signal on `User` creates the `Profile`; a `post_save` signal on `Profile` syncs Groups without touching superusers/Admin.

## disasters (Must: 3, Should: 5)

### Disaster (Must)
`name` CharField(150) · `disaster_type` DisasterType · `district` PUNJAB_DISTRICTS · `location` CharField(255, blank=True) · `description` TextField(blank=True) · `severity` Severity(default=medium) · `status` DisasterStatus(default=active) · `start_date` DateField(null=True, blank=True) · `end_date` DateField(null=True, blank=True)

### Alert (Must)
`disaster` FK(Disaster, on_delete=CASCADE, related_name="alerts") · `title` CharField(150) · `message` TextField · `affected_location` CharField(255, blank=True) **(team addition)** · `instructions` TextField **(team addition, required)** · `severity` Severity · `status` AlertStatus(default=active) · index on (`status`, `-created_at`)

### SafetyGuide (Must)
`title` CharField(150) · `slug` SlugField(160, unique=True, blank=True, auto-filled from title) **(team addition)** · `disaster_type` DisasterType · `content` TextField

### ChecklistItem (Should)
`guide` FK(SafetyGuide, CASCADE, related_name="checklist_items") **(required — SRS FR-9.1)** · `title` CharField(150) · `description` TextField(blank=True) · `sort_order` PositiveSmallIntegerField(default=0) · `is_active` BooleanField(default=True)

### UserChecklistProgress (Should)
`user` FK(User, CASCADE) · `item` FK(ChecklistItem, CASCADE) · `completed_at` DateTimeField(auto_now_add=True)
**Constraint:** `UniqueConstraint(fields=["user", "item"], name="unique_user_checklist_item")`
**Storage rule:** ticking an item **creates** one `UserChecklistProgress` row for `(user, item)`; unticking **deletes** that row. The checklist page never stores a separate "not done" flag — absence of a row means not done.

### EmergencyContact (Should)
`user` FK(User, CASCADE, related_name="emergency_contacts") · `name` CharField(100) · `phone` CharField(15, validate_phone_number) · `category` ContactCategory · `description` TextField(blank=True)
*An emergency services directory entry, not a personal relationship.*

### SafetyCheckIn (Should)
`user` FK(User, CASCADE) · `disaster` FK(Disaster, CASCADE) — **required** · `status` CheckInStatus(`safe`, `need_help`, default=`safe`) **— team addition for SRS FR-10.3 counts** · `note` TextField(blank=True) · `checked_in_at` DateTimeField(auto_now=True)
**Constraint:** `UniqueConstraint(fields=["user", "disaster"], name="unique_user_disaster_checkin")`. Use `update_or_create(user=..., disaster=...)`; SQLite treats NULLs as distinct, so the FK is never nullable.

### RecoveryUpdate (Should)
`disaster` FK(Disaster, CASCADE, related_name="recovery_updates") · `title` CharField(150) · `message` TextField · index on `-created_at`

## reports (Must: 2, Should: 2)

### EmergencyReport (Must)
`reporter` FK(User, CASCADE, related_name="emergency_reports") · `title` CharField(150) **(team addition, required)** · `disaster_type` DisasterType(required) **(team addition; existing rows backfilled with `other` in migration `reports.0003`)** · `description` TextField · `location` CharField(255) · `district` PUNJAB_DISTRICTS(blank=True) · `severity` Severity · `contact_phone` CharField(15, blank=True, validate_phone_number) **(team addition)** · `disaster` FK(Disaster, SET_NULL, null=True, blank=True) · `is_sos` BooleanField(default=False) · `status` EmergencyReportStatus(default=pending) · `photo` ImageField(upload_to="reports/emergency/", validators=[validate_report_image], blank=True)
**Indexes:** (`is_sos`, `-created_at`), (`status`, `-created_at`). Admin ordering puts `is_sos` first.

### HelpRequest (Must)
`requester` FK(User, CASCADE, related_name="help_requests") · `category` HelpCategory · `description` TextField · `location` CharField(255) · `district` PUNJAB_DISTRICTS(blank=True) · `people_affected` PositiveIntegerField(default=1) · `severity` Severity · `contact_phone` CharField(15, blank=True, validate_phone_number) **(team addition)** · `status` HelpRequestStatus(default=pending)

### HazardReport (Should)
`reporter` FK(User, CASCADE, related_name="hazard_reports") · `title` CharField(150) · `category` HazardCategory **(team addition)** · `description` TextField · `severity` Severity · `district` PUNJAB_DISTRICTS · `location` CharField(255) · `status` HazardReportStatus(default=reported) · `photo` ImageField(upload_to="reports/hazard/", validators=[validate_report_image], blank=True)

### DamageReport (Should)
`reporter` FK(User, CASCADE, related_name="damage_reports") · `category` DamageCategory **(team addition)** · `description` TextField · `severity` Severity · `district` PUNJAB_DISTRICTS · `location` CharField(255) · `disaster` FK(Disaster, SET_NULL, null=True, blank=True) · `status` DamageReportStatus(default=submitted) · `photo` ImageField(upload_to="reports/damage/", validators=[validate_report_image], blank=True)

## resources (Must: 2, Should: 1)

### Resource (Must)
`name` CharField(150) · `resource_type` ResourceType · `district` PUNJAB_DISTRICTS · `address` CharField(255) · `contact_number` CharField(15, validate_phone_number) **(validator added in `resources.0003`)** · `availability_notes` TextField(blank=True) · `availability_status` ResourceAvailability(default=available) **(team addition; separate from `availability_notes`)** · `capacity` PositiveIntegerField(null=True, blank=True) **(team addition)** · `latitude` DecimalField(max_digits=9, decimal_places=6, null=True, blank=True) · `longitude` DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
*Coordinates are nullable from the first migration so the conditional map needs no new migration.*

### VolunteerProfile (Must)
`user` OneToOneField(User, CASCADE, related_name="volunteer_profile") · `skills` TextField · `availability` Availability(default=any) · `preferred_district` PUNJAB_DISTRICTS(blank=True) · `phone` CharField(15, blank=True, validate_phone_number) **(validator added in `resources.0003`)** · `bio` TextField(blank=True)
**Constraint:** one-to-one with `User`.

### VolunteerTask (Should)
`volunteer` FK(VolunteerProfile, CASCADE, related_name="tasks") · `help_request` FK(HelpRequest, CASCADE, related_name="volunteer_tasks") · `status` VolunteerTaskStatus(default=assigned) · `assigned_by` FK(User, SET_NULL, null=True, blank=True, related_name="assigned_tasks") **(who assigned it; team addition)** · `assigned_at` DateTimeField(auto_now_add=True) · `updated_at` DateTimeField(auto_now=True)
**Constraint:** `UniqueConstraint(fields=["volunteer", "help_request"], name="unique_volunteer_help_request")`

## core

No models. Shared code: `config/choices.py`, `core/validators.py`, `core/templatetags/status_badges.py` (`status_badge` and `badge_class` filters), templates and static assets.

## Model count

`accounts` 1 + `disasters` 8 + `reports` 4 + `resources` 3 + `core` 0 = **16 models**.

## Database rules

- SQLite in development (`db.sqlite3`, never committed); swap only `DATABASES` to change engine (NFR-T2).
- `makemigrations` is run per app after each model change; migrations are committed, the database file is not.
- Merge order `accounts` → `disasters` → `reports` → `resources` → `core`; pull before running `makemigrations`.
- All seeded data is created with `get_or_create` / `update_or_create` so `seed_demo_data` is idempotent.
