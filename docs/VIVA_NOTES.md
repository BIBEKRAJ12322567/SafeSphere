# VIVA_NOTES.md

Plain-language notes for the viva. Each member should be able to explain their own app and answer the common questions at the end.

## core — integration and dashboard

**Models:** none. Shared code lives in `config/choices.py` (all status/type values), `core/validators.py` (phone and image checks), `core/templatetags/status_badges.py` (badge colours) and `core/dashboard.py`.

**Views:** `home` shows public site-wide counts and the last-visit cookie message; `dashboard` is login-required and role-aware; `error_404`, `error_403`, `error_500` render custom error pages. The 500 page is standalone and runs no DB query.

**Permissions:** `dashboard` only requires login; what it *shows* depends on Django group permissions — Admin gets all pending items and SOS first, Volunteers get the open-requests link, Citizens get their own reports and requests.

## accounts — users and roles

**Models:** `Profile` is one-to-one with Django's built-in `User`. It stores display role, phone, address and district.

**Views:** `signup` offers only Citizen or Volunteer; `login`/`logout` use Django's built-in views; `profile` lets a user edit only their own details.

**Permissions:** the `setup_groups` management command creates Citizen, Volunteer and Admin groups. A `post_save` signal puts a user in the matching group and moves them when the role changes; it never overwrites a superuser. Views check `has_perm` / `permission_required`, never `Profile.role`.

## disasters — content, preparedness, recovery

**Models:** `Disaster`, `Alert`, `SafetyGuide` (Must); `ChecklistItem`, `UserChecklistProgress`, `EmergencyContact`, `SafetyCheckIn`, `RecoveryUpdate` (Should).

**Views:** public disaster/alert/guide lists and details; Admin CRUD for disasters, alerts, contacts and recovery updates; login-required checklist (tick/untick POST), check-in (`update_or_create` per user per disaster) and contact directory.

**Permissions:** only Admin can create/edit/delete disasters, alerts, contacts and recovery updates. Citizens tick their own checklist items, save their own check-in and read the directory. A critical active alert appears in a session-dismissible banner.

## reports — emergencies and damage

**Models:** `EmergencyReport` (with `is_sos`), `HelpRequest` (Must); `HazardReport`, `DamageReport` (Should).

**Views:** `report_list`, `report_detail`, `report_create`, `sos_create`, status POST views; equivalent help, hazard and damage views. Reports have `title`, `description`, `location`, district, severity, an optional validated photo and a contact phone. SOS forces `is_sos=True` and Critical severity.

**Permissions:** Citizens/Volunteers see only their own reports; Admin sees all with SOS first and can move statuses forward only. Other users' detail pages return 404. Photo validation opens the bytes with Pillow, so renaming a text file to `.jpg` does not work.

## resources — directory and volunteers

**Models:** `Resource` (with nullable coordinates and capacity), `VolunteerProfile` (one-to-one), `VolunteerTask` (unique volunteer + help request).

**Views:** public resource directory with GET search/type/district filters; Admin resource CRUD; volunteer registration; read-only open-request list; "My tasks" with private location/phone for assigned requests; Admin assignment and volunteer accept/complete POST views.

**Permissions:** Admin assigns tasks (`add_volunteertask`); Citizens and Volunteers do **not** hold contact, disaster, guide, resource, recovery or task-assignment permissions. Volunteers update only their own tasks through ownership checks, not model permissions.

## Common viva questions

**Why Groups instead of checking `Profile.role`?**
Groups are Django's built-in, auditable permission system: views use `permission_required`/`has_perm`, templates use `{% if perms.app.codename %}`. `Profile.role` is display-only, so a user cannot gain access by editing their profile.

**Session vs cookie?**
A session stores server-side data keyed by a cookie — used for the dismissed-alert ids and preferred district. A cookie stores a small value in the browser — used for `last_visit` (30 days, HttpOnly). If cookies are disabled, neither breaks the page.

**What is CSRF and where is it used?**
Cross-Site Request Forgery protection. Every state-changing form includes `{% csrf_token %}` and Django rejects POSTs without a valid token.

**What is PRG and why use it?**
Post–Redirect–Get: after a successful POST the view redirects, so refreshing the page cannot resubmit the form. Flash messages carry the confirmation to the redirected page.

**Why SQLite?**
It is the course-specified default, needs no server setup, and is fine for a single-machine demonstration. Changing `DATABASES` is enough to move to PostgreSQL; the ORM code does not change.

**Why TextChoices?**
Status/type values are defined once in `config/choices.py`, so views, forms, admin filters and badge colours all use the same constants. This prevents typos like `"inprogress"` and makes migrations stable.

**Why is the 500 page special?**
`DEBUG=False` is required to see it. It is rendered without request context processors so it cannot query the database; a test asserts zero queries.

**How is the dashboard kept honest?**
Every figure comes from `.count()` or `Count(...)` aggregation in `core/dashboard.py`; nothing is hard-coded. The test suite checks the numbers against created data and the zero state.

**What does `seed_demo_data` do?**
It calls `setup_groups`, creates the Admin from `.env`, creates demo Citizen/Volunteer users with one-time random passwords, and marks all sample records `[SAMPLE]`. It refuses to run when `DEBUG=False` and is safe to run twice.
