# FEATURES.md

Requirement IDs match `docs/SafeSphereSRS.pdf`. Priority: **M** = Must, **S** = Should, **C** = Could. Access: **P** = public, **L** = logged in, **V** = volunteer, **A** = admin/staff.

## Must features

| ID | Feature | App | Access | Phase | SRS ID |
| --- | --- | --- | --- | --- | --- |
| F01 | Registration as Citizen or Volunteer (no Admin option); User + Profile created atomically | accounts | P | 3 | FR-1.1–1.3, FR-1.6 |
| F02 | Login / logout with Django auth and `next` redirect | accounts | P/L | 3 | FR-1.4, FR-1.7 |
| F03 | View and edit own profile (role display only) | accounts | L | 3 | FR-1.5 |
| F04 | Groups (Citizen / Volunteer / Admin) with permissions; `setup_groups`, signal, permission-based views | accounts | A | 3 | FR-2.1–2.5 |
| F05 | Disaster + Alert CRUD with Severity/Status choices | disasters | A | 4–5 | FR-3.1 |
| F06 | Alert list, newest first, GET keyword search, detail at `/alerts/<int:pk>/`, custom 404 | disasters | P | 5 | FR-3.2, FR-3.3 |
| F07 | Latest active-alert banner, dismissible for the session; preferred district in session | disasters/core | P | 5 | FR-3.4, FR-3.5 |
| F08 | Last-visit cookie message | core | P | 9 | FR-3.6 |
| F09 | Safety guide list, type filter, detail | disasters | P | 5 | FR-4.1–4.3 |
| F10 | Emergency report form (description, location, severity, optional disaster, optional photo) | reports | L | 6 | FR-5.1, FR-5.3, FR-5.6 |
| F11 | One-click SOS: `is_sos=True`, severity critical, red highlight, SOS-first ordering | reports | L | 6 | FR-5.2, FR-5.4 |
| F12 | My reports / admin report list with status workflow `pending → under_review → responding → resolved` | reports | L/A | 6 | FR-5.4, FR-5.5 |
| F13 | Help request create, own list, admin/volunteer open list | reports | L/V/A | 6 | FR-6.1–6.3 |
| F14 | Resource directory with type filter and keyword search; contact details to logged-in users | resources | P/L | 7 | FR-7.1–7.3 |
| F15 | Volunteer registration form creating `VolunteerProfile` (separate from signup) | resources | V | 7 | FR-8.1 |
| F16 | Dashboard: active alerts, all reports, volunteers, open help requests — ORM only | core | L | 8 | FR-9.1–9.5 |
| F17 | Customised admin: all 16 models registered with `list_display`, `list_filter`, `search_fields` | all | A | 4–8 | FR-10.1, FR-10.2, FR-10.4 |
| F18 | `base.html`, navbar with SOS button, homepage, 404 and 500 pages | core | P | 2 | UI-1, UI-5, UI-7 |

## Should features

| ID | Feature | App | Access | Phase | SRS ID |
| --- | --- | --- | --- | --- | --- |
| S01 | Help request status transitions `pending → assigned → in_progress → fulfilled` | reports | V/A | 8 | FR-6.4 |
| S02 | Many `VolunteerTask` rows per help request; unique `(volunteer, help_request)` | resources | A/V | 8 | FR-6.5, FR-8.2, FR-8.3 |
| S03 | Volunteer task list and accept/complete flow | resources | V | 8 | FR-8.4 |
| S04 | Admin status changes from admin list view | all | A | 8 | FR-10.3 |
| S05 | Hazard report create/list/detail; admin verify/fix/reject | reports | L/A | 8 | FR-11.1–11.4 |
| S06 | "I'm Safe" check-in, only with an active disaster; `update_or_create(user, disaster)` | disasters | L | 8 | FR-12.1–12.3 |
| S07 | Emergency services directory (Police, Fire, Ambulance, …) | disasters | L | 8 | FR-13.1 (approved change) |
| S08 | Admin-defined checklist items; per-user progress with unique `(user, item)` and % complete | disasters | L/A | 8 | FR-13.2–13.4 |
| S09 | Damage reports with `submitted → verified → assessed → closed` | reports | L/A | 8 | FR-14.1, FR-14.2 |
| S10 | Recovery updates linked to disasters, newest first, public | disasters | P | 8 | FR-14.3, FR-14.4 |

## Could features

| ID | Feature | Decision | Condition |
| --- | --- | --- | --- |
| C01 | Leaflet + OpenStreetMap on the resource directory, with offline placeholder | Approved | Only if all Must and Should work is complete by Phase 9; nullable coordinates already in `Resource` |
| C02 | Email notifications | Out of scope | — |
| C03 | Weather API | Out of scope | — |
| C04 | Emergency drills | Out of scope | — |
| C05 | Chat / real-time tracking | Out of scope | — |

## Non-functional targets

- NFR-P1: 95% of requests under 3 s. NFR-P2: dashboard ≤ 10 queries. NFR-P3: lists paginated at 20.
- NFR-R1: DB constraints prevent duplicates. NFR-R2: registration is atomic. NFR-R3: ≥ 80% view/model test coverage; all tests green before merge.
- NFR-S1–S6: CSRF on all writes, hashed passwords, protected views, ORM-only queries, secrets outside repo, admin only via Admin/`createsuperuser`/guarded seed.
- NFR-M1–M4: five apps, frozen names, tests per phase, every member able to explain their app.
- NFR-T1–T3: cross-platform, swappable DB via `DATABASES`, modern browsers.
