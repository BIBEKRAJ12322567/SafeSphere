# TEAM_TASKS.md

## Team (3 members)

| Member | Name | Apps owned | Branch | Main responsibilities |
| --- | --- | --- | --- | --- |
| Member 1 | ____________________ | `accounts`, `core` | `feature/accounts` | Auth, Profile, signal, Groups, `setup_groups`; `base.html`, homepage, dashboard, error pages, `config/choices.py`, badge filter, settings/integration. **Only Member 1 edits `base.html`.** |
| Member 2 | ____________________ | `disasters`, `resources` | `feature/disasters`, `feature/resources` | Disasters, alerts, guides, banner/session, check-in, contacts, checklist, recovery; resource directory, volunteer profile and tasks. |
| Member 3 | ____________________ | `reports` | `feature/reports` | Emergency reports, SOS, help requests, hazard and damage reports, status workflows. |

Fill in the names before the first merge. NFR-M4 requires tests in the same phase as each feature; every member must also be able to explain their own app in the viva (team rule).

## Foundation (on `main`)

A single **foundation commit** by the core owner (Member 1) is pushed directly to `main` before feature branches diverge. It contains:

- `git init`, `.gitignore`, `.env.example`, `requirements.txt`, `manage.py`, `config/` package
- Five apps: `core`, `accounts`, `disasters`, `reports`, `resources`
- Settings: env loading, SQLite, templates, static/media, `Asia/Kolkata`, `USE_TZ`, debug toolbar (development only)
- `config/choices.py` — all frozen TextChoices and the Punjab district list
- `core/templatetags/status_badges.py` — the badge filter (`status_badge`, `badge_class`)
- Vendored Bootstrap 5 under `static/vendor/bootstrap/`
- The seven Phase 1 documents and the SRS copy in `docs/`

## Branches and merge order

```
main (foundation)
 ├── feature/accounts     → Member 1
 ├── feature/disasters    → Member 2
 ├── feature/reports      → Member 3
 └── feature/resources    → Member 2

Merge order: accounts → disasters → reports → resources → core/main integration
```

Why four branches for three members: the frozen merge order places `disasters` and `resources` at different points, so Member 2 keeps them on separate branches.

## Working rules

1. Pull from `main` before `makemigrations` and before each merge (avoids migration conflicts).
2. Never commit `db.sqlite3`, `.env`, `media/`, passwords, secret keys or generated credentials. Each member runs `migrate`, `setup_groups` and `seed_demo_data` locally.
3. Use `python manage.py check`, `makemigrations`, `migrate`, `test` and a `runserver` smoke test before every commit.
4. One feature per prompt / one feature per commit; write `tests.py` in the same phase as the feature.
5. Do not rename models, fields or URLs from `DATABASE_SCHEMA.md` / `URL_MAP.md`. Raise a disagreement in the team first.
6. Merge with a PR (or reviewed merge) in the order above; resolve conflicts with the owner of the affected app.
7. Status badge display uses the shared badge filter — no per-app badge colour code.

## Phase ownership

| Phase | Owner | Output |
| --- | --- | --- |
| 1 Docs + foundation | Member 1 (core) | Docs, settings, choices, badge filter, skeleton |
| 2 UI shell | Member 1 (core) | `base.html`, navbar, home, 404/500, static CSS |
| 3 Auth | Member 1 (accounts) | Signup/login/profile, signal, groups |
| 4 Must models | All | Migrations and admin registration per app |
| 5 Disasters | Member 2 | Alerts, guides, banner, session filter |
| 6 Reports | Member 3 | Reports, SOS, help requests |
| 7 Resources | Member 2 | Directory, volunteer registration |
| 8 Should features | Owners | Dashboard counts, should-tier models, permissions |
| 9 Polish | Member 1 | Cookie, debug note, tests, UI polish, conditional map |
| 10 Integration | All | README, seed data, demo and viva practice |

## Viva prompts per member

- **Member 1:** Why Groups instead of `Profile.role`? How does the signal keep groups in sync? How is the dashboard computed (show the ORM queries)? How do custom 404/500 pages work?
- **Member 2:** How does the session banner dismissal work? Why is `SafetyCheckIn.disaster` required? How does the resource filter work and where are the map coordinates stored?
- **Member 3:** How does one-click SOS work? What is the report status workflow? How can several volunteers serve one help request and why is the unique constraint needed?
