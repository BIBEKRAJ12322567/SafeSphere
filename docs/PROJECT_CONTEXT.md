# PROJECT_CONTEXT.md

## 1. Product

**SafeSphere – Prepare. Respond. Recover.** is a web-based disaster management and community safety platform. It helps a community prepare for, respond to and recover from disasters by publishing alerts and guides, collecting emergency reports and help requests, maintaining a resource directory and registering volunteers, with a dashboard whose numbers are always calculated live from the database.

The authoritative requirements document is `docs/SafeSphere_SRS.docx` (current SRS, Session 2026-27). The team's Final Master Plan v-final (local `Plan.txt`, not committed) is the frozen implementation plan. When the two differ, the team decisions recorded in section 5 of this document apply and are treated as approved changes to the SRS. Requirement IDs in all project docs follow the numbering in the current `.docx` — the earlier PDF is superseded.

## 2. Users

| Role | How created | Main permissions |
| --- | --- | --- |
| Citizen | Self-registration | View public content, submit reports / SOS / help requests, check in, manage own contacts and checklist |
| Volunteer | Self-registration, then volunteer form | Citizen rights plus `VolunteerProfile`, accept and complete assigned tasks |
| Admin | Django Admin or `seed_demo_data` only (never self-selectable) | Manage disasters, alerts, guides, resources; verify reports; change statuses; assign tasks |

Anonymous visitors may read the homepage, disaster alerts, safety guides and the resource directory. Everything else requires login.

## 3. Applications

| App | Responsibility | Owner |
| --- | --- | --- |
| `accounts` | Registration, login/logout, `Profile`, role→Group signal, `setup_groups` | Member 1 |
| `disasters` | Disaster, Alert, SafetyGuide, Check-in, EmergencyContact, Checklist, RecoveryUpdate | Member 2 |
| `reports` | EmergencyReport + SOS, HelpRequest, HazardReport, DamageReport | Member 3 |
| `resources` | Resource directory, VolunteerProfile, VolunteerTask | Member 2 |
| `core` | `base.html`, homepage, dashboard, error pages, shared choices, badge filter, integration | Member 1 |

Only the `core` owner edits `templates/base.html`.

## 4. Technical constraints

- Python 3.11+, Django 5.x, SQLite, Django templates + Bootstrap 5 **vendored** under `static/vendor/bootstrap/`, small vanilla JS.
- Standard `django.contrib.auth.User` plus a one-to-one `accounts.Profile`. No custom `AbstractUser`.
- Django Groups are the authority for permissions; `Profile.role` is display-only. Views never check `Profile.role`.
- Statuses and severities are `TextChoices` with the exact values in `docs/DATABASE_SCHEMA.md` and SRS Appendix A.2, centralised in `config/choices.py`.
- Database constraints: one-to-one on `Profile` and `VolunteerProfile`; unique `(user, item)` on `UserChecklistProgress`; unique `(user, disaster)` on `SafetyCheckIn` with required disaster; unique `(volunteer, help_request)` on `VolunteerTask`.
- 16 models total. Must-tier models are created in Phase 4; each Should-tier model is added with the phase of its own feature.
- `db.sqlite3`, `.env`, `media/` and credentials are never committed. Sample data comes from `seed_demo_data`.
- All list pages are paginated at 20 records; dashboard uses at most 10 ORM queries.
- UI is English; region is India / Punjab districts; timezone `Asia/Kolkata`; 12-hour times. Dates and times use explicit template filters (`|date:"d-m-Y"`, `|time:"h:i A"`). No currency or Indian-digit-grouping filters.

## 5. Approved decisions / deviations from the SRS

| Topic | Decision |
| --- | --- |
| Map | Leaflet + OpenStreetMap is a **conditional** extra: only after all Must and Should features are complete by Phase 9. Offline fallback placeholder is shown when tiles cannot load. |
| `Resource` coordinates | Nullable `latitude` / `longitude` added at model creation in Phase 4 so no later migration is needed. |
| Seed command | Named `seed_demo_data` (SRS calls it `seed_data`); idempotent; admin seeding only when `DEBUG=True`; credentials read from `.env` only. |
| Emergency contacts | Modelled as an **emergency services directory** (Police, Fire, Ambulance, etc.) with name, phone, category and description — not personal relationships. |
| SOS | High-priority flag: red highlight, separate dashboard count, SOS-first ordering. No SMS or email. |
| Locations | No `Location` model. Fixed Punjab district dropdown from `config/choices.py` plus free-text address; preferred district kept in the session. |
| Photo uploads | One optional JPG/PNG ≤ 5 MB per Emergency/Hazard/Damage report, validated server-side, stored in `media/`. |
| Team / branches | 3 members; four app branches plus a foundation commit on `main` containing `config/choices.py` and the badge filter. |

## 6. Legal, privacy and accessibility

- Every page states that SafeSphere does not replace official emergency services (call **112** in India).
- Phone numbers and locations are visible only to their owner, volunteers assigned to the related request, and admins.
- Semantic HTML, alt text on images, high-contrast SOS controls and Bootstrap responsive grid (360–1920 px).
- All data-changing forms use POST with `{% csrf_token %}`; all database access uses the ORM; autoescaping stays on.

## 7. Assumptions

- An admin maintains disaster, alert, guide and resource data manually.
- Reports are only as accurate as their submitters.
- Bootstrap and Leaflet assets are local; OSM map tiles need internet, so the map degrades gracefully offline.
- Demonstration machines have Python 3.11+ and the packages in `requirements.txt`.
