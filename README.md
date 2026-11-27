# SafeSphere

**Prepare. Respond. Recover.**

SafeSphere is a Django web application for community disaster preparedness, emergency response and recovery. It is built for the Indian state of Punjab (district-based location data, `Asia/Kolkata` timezone).

- **Course:** INT253 – Web Development in Python Using Django
- **Stack:** Python 3.11+, Django 5.x, SQLite, HTML/CSS/Bootstrap 5 (vendored locally), vanilla JavaScript
- **Requirements source:** [`docs/SafeSphere_SRS.docx`](docs/SafeSphere_SRS.docx) (current SRS) and the team's Final Master Plan v-final (local `Plan.txt`, not committed)
- **Repository:** <https://github.com/BIBEKRAJ12322567/SafeSphere>

## Quick start (Windows / PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # then fill in SECRET_KEY and credentials
python manage.py check
python manage.py migrate
python manage.py setup_groups
python manage.py seed_demo_data
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

> `db.sqlite3`, `.env`, `media/` and generated credentials are **never committed**. Each teammate seeds their own local database.

## Environment variables (`.env`)

| Variable | Purpose | Notes |
| --- | --- | --- |
| `SECRET_KEY` | Django signing key | Generate a new random value; never commit |
| `DEBUG` | `True` for development, `False` for the 500-page test / production | Seed admin is **disabled** when `DEBUG=False` |
| `ALLOWED_HOSTS` | Comma-separated hosts | e.g. `127.0.0.1,localhost` |
| `TIME_ZONE` | Fixed timezone | `Asia/Kolkata` |
| `SEED_ADMIN_USERNAME` | Seed admin username | default `safesphere_admin` |
| `SEED_ADMIN_EMAIL` | Seed admin email | supplied via `.env` only |
| `SEED_ADMIN_PASSWORD` | Seed admin password | supplied via `.env` only; never in code or git |

Demo Citizen and Volunteer passwords are generated randomly by `seed_demo_data` and printed **once** when the command runs.

## Commands used in the demo

```powershell
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py setup_groups
python manage.py seed_demo_data
python manage.py test
python manage.py runserver
python manage.py runserver --insecure   # with DEBUG=False, to test the custom 500 page
```

## Documentation

| Document | Contents |
| --- | --- |
| `docs/PROJECT_CONTEXT.md` | Product context, frozen decisions, SRS deviations |
| `docs/FEATURES.md` | Must / Should / Could features and requirement IDs |
| `docs/DATABASE_SCHEMA.md` | All 16 models, fields, constraints and choices |
| `docs/URL_MAP.md` | Frozen URL patterns, names and access rules |
| `docs/TEAM_TASKS.md` | 3-member split, branches and merge order |
| `docs/SYLLABUS_CHECKLIST.md` | Unit I–VI demos mapped to code |
| `docs/SafeSphere_SRS.docx` | Current source SRS |

## Git and branches

Foundation lives on `main`. Feature work uses four app branches:

```
feature/accounts     (Member 1)
feature/disasters    (Member 2)
feature/resources    (Member 2)
feature/reports      (Member 3)
```

Merge order: `accounts` → `disasters` → `reports` → `resources` → `core`/main integration.

To connect a GitHub remote (created by the `core` owner):

```powershell
git remote add origin https://github.com/BIBEKRAJ12322567/SafeSphere.git
git push -u origin main
```

## Dates, times and formatting

Use **explicit template filters** for display: `{{ value|date:"d-m-Y" }}` and `{{ value|time:"h:i A" }}`. Do not add currency or Indian-digit-grouping filters. `USE_TZ=True` with `TIME_ZONE="Asia/Kolkata"`.

## Safety notice

SafeSphere is a demonstration application. It does **not** replace official emergency services. In India, call **112** for immediate help. Phone numbers and locations are visible only to their owner, assigned volunteers and admins.
