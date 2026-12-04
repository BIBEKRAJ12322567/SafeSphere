# SafeSphere

**Prepare. Respond. Recover.**

SafeSphere is a Django 5 web application for community disaster preparedness, response and recovery in Punjab, India. It is the CA3 project for INT253 (Web Development in Python Using Django).

- **Requirements source:** [`docs/SafeSphere_SRS.docx`](docs/SafeSphere_SRS.docx) (current SRS) and the team's Final Master Plan v-final (local `Plan.txt`, not committed)
- **Stack:** Python 3.11+, Django 5.2, SQLite, Bootstrap 5 (vendored), vanilla JavaScript
- **Repository:** <https://github.com/BIBEKRAJ12322567/SafeSphere>

## Setup — Windows (PowerShell)

```powershell
git clone https://github.com/BIBEKRAJ12322567/SafeSphere.git
cd SafeSphere
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# edit .env: SECRET_KEY, DEBUG=True, ALLOWED_HOSTS, SEED_ADMIN_EMAIL, SEED_ADMIN_PASSWORD
python manage.py check
python manage.py migrate
python manage.py setup_groups
python manage.py seed_demo_data
python manage.py test
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

## Setup — Linux / macOS

```sh
git clone https://github.com/BIBEKRAJ12322567/SafeSphere.git
cd SafeSphere
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env with your own SECRET_KEY and SEED_ADMIN_* values
python manage.py check
python manage.py migrate
python manage.py setup_groups
python manage.py seed_demo_data
python manage.py test
python manage.py runserver
```

`db.sqlite3`, `.env`, `media/` and generated credentials are **never committed**. Each teammate seeds a local database.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Django signing key — generate a new one locally |
| `DEBUG` | `True` for development; `seed_demo_data` refuses to run when `False` |
| `ALLOWED_HOSTS` | e.g. `127.0.0.1,localhost` |
| `TIME_ZONE` | `Asia/Kolkata` |
| `SEED_ADMIN_USERNAME` / `SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD` | Admin account created by the seed command (`.env` only). Run `seed_demo_data --reset-admin-password` to reset an existing admin's password from `SEED_ADMIN_PASSWORD`. |

Demo Citizen and Volunteer passwords are **random, printed once** by `seed_demo_data`, and never stored in plain text. All seeded records are marked `[SAMPLE]`.

## Everyday commands

```sh
python manage.py check
python manage.py makemigrations          # then migrate
python manage.py migrate
python manage.py setup_groups           # safe to re-run; removes stale permissions
python manage.py seed_demo_data         # DEBUG=True only; idempotent
python manage.py seed_demo_data --reset-admin-password  # reset admin password from .env even if admin already exists
python manage.py test
python manage.py runserver
python manage.py runserver --insecure   # with DEBUG=False to test the 500 page
```

## Git and branch workflow

`main` holds integrated work. Feature branches are created from `main`, committed per phase, then merged back in the order **accounts → dashboards/reports → disasters → resources → polish → final**:

- `feature/accounts` — Profile, Groups, auth
- `feature/dashboard` — ORM dashboard and query-free 500 page
- `feature/disasters` — Must/Should-tier disasters, alerts, guides, check-in, contacts, checklist, recovery
- `feature/reports` — reports, SOS, help requests, hazard and damage reports
- `feature/resources` — resource directory, volunteer registration, tasks
- `feature/polish` — cookie, 360 px UI, debugging note
- `fix/contact-permissions` — Admin-only contact/content permissions
- `feature/final` — seed command, README, viva notes

```sh
git checkout -b feature/<name> main
# work, check, test, commit
git checkout main
git merge --no-ff feature/<name>
git push origin --all
```

Connect a fresh remote with:

```sh
git remote add origin https://github.com/BIBEKRAJ12322567/SafeSphere.git
git push -u origin main
```

## Ten-minute demo script (all six INT253 units)

| Time | What to show | Unit |
| --- | --- | --- |
| 0:00–1:00 | `manage.py`, `config/`, five apps; run `check` and `test` | I — structure and commands |
| 1:00–2:00 | `/alerts/1/`, `/alerts/99999/` (custom 404), `/alerts/?status=resolved&disaster_type=flood` | II — URL params, GET, 404 |
| 2:00–3:00 | `base.html` inheritance, badge filter, Debug Toolbar, green tests | III — templates, DTL, ORM, debugging |
| 3:00–4:00 | Submit an invalid then valid report; show CSRF token, field errors, PRG message | IV — forms and CSRF |
| 4:00–5:00 | `manage.py shell` FK query, migrations, `/admin/`, `setup_groups` twice | V — ORM, migrations, admin, groups |
| 5:00–6:00 | Anonymous `/dashboard/` redirect, alert banner dismiss, preferred district, last-visit cookie, permissions | VI — sessions, cookies, access control |
| 6:00–7:00 | Dashboard counts, SOS first and red; recent alerts/reports | Integration |
| 7:00–8:00 | Submit help request; as Admin assign a volunteer; as Volunteer accept and complete | Integration |
| 8:00–9:00 | Checklist ticks, "I'm Safe" check-in, contacts, recovery updates | Integration |
| 9:00–10:00 | Admin changes statuses; show `git log --oneline --graph` and the safety notice | Wrap-up |

## Documentation

| Document | Contents |
| --- | --- |
| `docs/SafeSphere_SRS.docx` | Source requirements |
| `docs/PROJECT_CONTEXT.md` | Product context and frozen decisions |
| `docs/FEATURES.md` | Must/Should/Could features with SRS IDs |
| `docs/DATABASE_SCHEMA.md` | Models, fields, constraints |
| `docs/URL_MAP.md` | Frozen URLs and access rules |
| `docs/TEAM_TASKS.md` | Team split and merge order |
| `docs/SYLLABUS_CHECKLIST.md` | Unit-by-unit demo steps |
| `docs/DEBUGGING_NOTE.md` | Real bugs found and DEBUG=False walkthrough |
| `docs/VIVA_NOTES.md` | Plain-language app notes and viva answers |

## Safety notice

SafeSphere is a demonstration application. It does **not** replace official emergency services. In India, call **112** for immediate help. Phone numbers and locations are visible only to their owner, assigned volunteers and admins.
