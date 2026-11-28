# FEATURES.md

Requirement IDs match the current `docs/SafeSphere_SRS.docx` (the older PDF is superseded and its numbering is different). Priority: **M** = Must, **S** = Should, **C** = Could. Access: **P** = public, **L** = logged in, **V** = volunteer, **A** = admin/staff.

## Must features

| ID | Feature | App | Access | Phase | SRS ID |
| --- | --- | --- | --- | --- | --- |
| F01 | Registration as Citizen or Volunteer (no Admin option); User + Profile created atomically; signal assigns Group | accounts | P | 3 | FR-1.1, FR-1.2, FR-1.3, NFR-R2 |
| F02 | Login / logout with Django `LoginView`/`LogoutView` and `next` redirect | accounts | P/L | 3 | FR-1.4, FR-1.6, NFR-S2 |
| F03 | View and edit own profile (role display only) | accounts | L | 3 | §3.2.1.2 Inputs, §3.2.1.4 Outputs |
| F04 | Groups (Citizen / Volunteer / Admin) with permissions; `setup_groups`, permission-based views | accounts | A | 3 | FR-1.5, FR-1.7, NFR-S3 |
| F05 | Disaster + Alert CRUD (Admin only) with confirmation POST delete | disasters | A | 4–5 | FR-3.1, FR-3.2 |
| F06 | Alert list (newest first, `?status=`, `?disaster_type=`, 10/page) and detail at `/alerts/<int:pk>/`, custom 404 | disasters | P | 5 | FR-3.2, FR-3.3, FR-3.4 |
| F07 | Critical active-alert banner, dismissible for the session; resolved alerts leave banner/active list | disasters/core | P | 5 | FR-3.5, FR-3.6, FR-13.1 |
| F08 | Last-visit cookie message | core | P | 9 | FR-13.3 |
| F09 | Safety guide list (`?q=`, `?type=`, 10/page), detail at `/guides/<slug:slug>/` | disasters | P | 5 | FR-4.1, FR-4.2, FR-4.3 |
| F10 | Emergency report form (title, disaster type, district, location, description, severity, phone, optional photo) | reports | L | 6 | FR-5.1, FR-5.3, FR-5.4, FR-5.8 |
| F11 | One-click SOS: `is_sos=True`, severity critical, SOS-first ordering | reports | L | 6 | FR-5.2, FR-5.7 |
| F12 | My reports / admin list with workflow `pending → under_review → responding → resolved` | reports | L/A | 6 | FR-5.3, FR-5.5, FR-5.6 |
| F13 | Help request create, own list, admin filtered/sorted list | reports | L/A | 6 | FR-6.1, FR-6.2, FR-6.5 |
| F14 | Resource directory: cards with text/type/district GET filters, session preferred district, 10/page; Admin CRUD with confirmation delete | resources | P/A | 7 | FR-7.1, FR-7.2, FR-7.4, FR-7.5, FR-7.3 |
| F15 | Volunteer registration form creating or updating the user's single `VolunteerProfile`; read-only open-request page | resources | V | 7 | FR-8.1, FR-8.2 |
| F16 | Dashboard: active alerts, all reports, volunteers, open help requests — ORM only | core | L | 8 | FR-2.1, FR-2.5 |
| F17 | Customised admin: all models registered with `list_display`, `list_filter`, `search_fields` | all | A | 4–8 | FR-15.1, FR-15.2 |
| F18 | `base.html`, permission-aware navbar, homepage, 404 and 500 pages | core | P | 2 | §3.1.1 UI, FR-14.1, FR-14.2 |

## Should features

| ID | Feature | App | Access | Phase | SRS ID |
| --- | --- | --- | --- | --- | --- |
| S01 | Help request transitions `pending → assigned → in_progress → fulfilled`; admin assignment | reports | V/A | 8 | FR-6.2, FR-6.4 |
| S02 | Many `VolunteerTask` rows per help request; unique `(volunteer, help_request)` | resources | A/V | 8 | FR-8.3, NFR-R3 |
| S03 | Volunteer task list and accept/complete flow (assigned volunteer only) | resources | V | 8 | FR-8.2, FR-8.4 |
| S04 | Admin changes to report, request, task and alert statuses | all | A | 8 | FR-15.3 |
| S05 | Hazard + damage reports; Admin verifies/fixes/rejects and assesses/closes | reports | L/A | 8 | FR-11.1–FR-11.4 |
| S06 | "I'm Safe" check-in, only with an active disaster; `update_or_create(user, disaster)` | disasters | L | 8 | FR-10.1–FR-10.4 |
| S07 | Emergency services directory (Police, Fire, Ambulance, …), Admin-only edits | disasters | L/A | 8 | FR-9.4 (approved change) |
| S08 | Admin-defined checklist items tied to guides; unique `(user, item)` progress and % complete | disasters | L/A | 8 | FR-9.1, FR-9.2, FR-9.3 |
| S09 | Damage reports with `submitted → verified → assessed → closed` | reports | L/A | 8 | FR-11.1, FR-11.2, FR-11.4 |
| S10 | Recovery updates linked to disasters, newest first | disasters | P | 8 | FR-12.1, FR-12.2 |

## Could features

| ID | Feature | Decision | Condition |
| --- | --- | --- | --- |
| C01 | Leaflet + OpenStreetMap on the resource directory, with offline placeholder | Approved | Only if all Must and Should work is complete by Phase 9; nullable coordinates already in `Resource` |
| C02 | Email notifications | Out of scope | — |
| C03 | Weather API | Out of scope | — |
| C04 | Emergency drills | Out of scope | — |
| C05 | Chat / real-time tracking | Out of scope | — |

## Requirements newly added or renumbered in the current SRS

These are recorded here so nothing is silently lost. They are scheduled for Phases 8–10 unless already covered:

- `FR-1.8` PRG + flash message after every successful form — implemented from Phase 3 onward.
- `FR-2.2`–`FR-2.4` recent lists, role-dependent dashboard content, quick-access buttons — Phase 8.
- `FR-4.4` seed guides for flood, earthquake, fire, cyclone, landslide, emergency kit and first aid — Phase 10.
- `FR-7.3` preferred location filter and `FR-13.2` session preferred location — Phase 8/9.
- `FR-7.5` capacity must be non-negative — enforced by `PositiveIntegerField`.
- `FR-14.3` 500 page must not query the database — Phase 9 check.
- `FR-15.4` Admin recovery publishing — Phase 8.

## Non-functional targets

- NFR-P1: 95% of requests under 2 s with up to 20 concurrent users. NFR-P2: lists with more than 10 records paginated at **10 per page**. NFR-P3: uploaded images ≤ 5 MB.
- NFR-R1: server-side validation of all input. NFR-R2: related writes atomic. NFR-R3: DB constraints prevent duplicates. NFR-R4: all tests pass before any merge.
- NFR-S1–S7: CSRF on POST, hashed passwords, server-side permission checks, owner/Admin-only data visibility, ORM-only queries + autoescaping, env-based secrets with `DEBUG=False` outside development, file type/size checks.
- NFR-M1–M4: five apps each with `tests.py`, PEP 8 + frozen names, TextChoices for all status/type values, tests written in the same phase as the feature.
- NFR-T1–T3: cross-platform via `requirements.txt`, swappable DB via `DATABASES`, modern desktop/mobile browsers.
