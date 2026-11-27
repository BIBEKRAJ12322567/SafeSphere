# SYLLABUS_CHECKLIST.md

Each unit has a concrete demo. Prepare the listed command/file/screen and be ready to explain the code in the viva.

## Unit I — Django basics and project structure

| Demo | How to show it |
| --- | --- |
| `startproject` / `startapp` | Show `manage.py` and `config/` at repo root; list the five app directories |
| Folder structure | `tree` / Explorer view; point out `config/choices.py` and `core/templatetags/status_badges.py` |
| Commands | `python manage.py check`, `makemigrations`, `migrate`, `runserver` |
| Settings | Show env loading in `config/settings.py`, `INSTALLED_APPS`, SQLite, timezone |

## Unit II — URLs, views and error handling

| Demo | How to show it |
| --- | --- |
| URL parameter page | `/alerts/<int:pk>/` — open an existing alert, then a nonexistent id |
| Custom 404 | Nonexistent alert id renders `templates/404.html` with a link home |
| Custom 500 | `DEBUG=False`, `ALLOWED_HOSTS=127.0.0.1,localhost`, `runserver --insecure`, temporarily raise in a test view, then remove it |
| GET search | `/alerts/?q=flood` and `/resources/?type=hospital` |

## Unit III — Templates and the ORM

| Demo | How to show it |
| --- | --- |
| Inheritance | `templates/base.html` + `{% extends "base.html" %}` in one app template |
| `{% for %}` / `{% if %}` | Alert list template; permission-based buttons via `{% if perms.app.permission %}` |
| Badge filter | `{{ object.status|status_badge }}` from `core/templatetags/status_badges.py` |
| Debug Toolbar | Development-only `debug_toolbar` panel showing queries/templates |
| Tests | `python manage.py test` — green output |

## Unit IV — Forms and CSRF

| Demo | How to show it |
| --- | --- |
| Validation error | Submit an empty/invalid report form; show field-level errors |
| Valid submit + redirect | Submit a valid report; show success message and PRG redirect |
| `{% csrf_token %}` | Show the token in a form and the CSRF check on POST |
| Image validation | Try a `.gif` or a > 5 MB file; show the server-side error |

## Unit V — ORM shell, migrations, admin, groups

| Demo | How to show it |
| --- | --- |
| Shell CRUD | `python manage.py shell`: create, filter/update, delete an object; one FK query |
| Migrations | Show `makemigrations` output and committed migration files; no `db.sqlite3` in git |
| Admin | `/admin/` with all 16 models registered (`list_display`, `list_filter`, `search_fields`) |
| Groups | `python manage.py setup_groups` twice (idempotent); show three groups and their permissions |

## Unit VI — Sessions, cookies and permissions

| Demo | How to show it |
| --- | --- |
| Protected page redirect | Anonymous `/dashboard/` → `/accounts/login/?next=/dashboard/` |
| Dismissible banner | Dismiss latest active alert; refresh in same session — hidden; new session — visible |
| Preferred location | Save a Punjab district in session; alert list filters by it |
| Last-visit cookie | First visit stores time; next visit shows "Last visited …" |
| Permissions | Citizen cannot see admin buttons; only Admin can change a report status; Volunteer accepts own task |

## Cross-cutting evidence

- Dashboard numbers change live after adding records via shell/admin — nothing hard-coded.
- SOS report appears first and in red on the admin list and in the dashboard SOS count.
- `seed_demo_data` run twice creates no duplicates; generated demo passwords are printed once.
- `git log --oneline --graph` shows foundation on `main` plus the four app branches; no secrets in any commit.
- Safety notice "SafeSphere does not replace official emergency services — call 112" visible on pages.
