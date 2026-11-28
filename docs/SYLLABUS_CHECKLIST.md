# SYLLABUS_CHECKLIST.md

Each unit has a concrete demo and a short step to perform. Be ready to explain the code in the viva.

## Unit I — Django basics and project structure

**Demo step:** open a terminal in the repo root and run `python manage.py check`, then show the folder tree.

| Demo | How to show it |
| --- | --- |
| `startproject` / `startapp` | `manage.py` and `config/` at repo root; five app directories |
| Folder structure | Point out `config/choices.py`, `core/templatetags/status_badges.py`, `docs/` |
| Commands | `python manage.py check`, `makemigrations`, `migrate`, `test`, `runserver` |
| Settings | Env loading in `config/settings.py`, `INSTALLED_APPS`, SQLite, `Asia/Kolkata` |

## Unit II — URLs, views and error handling

**Demo step:** open `/alerts/1/`, then `/alerts/99999/`, then follow the walkthrough in `DEBUGGING_NOTE.md` for the 500 page.

| Demo | How to show it |
| --- | --- |
| URL parameter page | `/alerts/<int:pk>/` — existing alert, then a nonexistent id |
| Custom 404 | Nonexistent id renders `templates/404.html` with a link home |
| Custom 500 | `DEBUG=False`, `ALLOWED_HOSTS=127.0.0.1,localhost`, `runserver --insecure`, temporary raising view, then removed |
| GET filters | `/alerts/?status=resolved&disaster_type=flood`, `/guides/?q=flood`, `/resources/?type=hospital` |

## Unit III — Templates and the ORM

**Demo step:** open any list page, then the Debug Toolbar panel (`DEBUG=True`) to inspect queries.

| Demo | How to show it |
| --- | --- |
| Inheritance | `templates/base.html` + `{% extends "base.html" %}` in an app template |
| `{% for %}` / `{% if %}` | Alert list; permission-gated buttons via `{% if perms.app.permission %}` |
| Badge filter | `{{ object.status|status_badge }}` from `core/templatetags/status_badges.py` |
| Debug Toolbar | Development-only panel showing queries and templates |
| Tests | `python manage.py test` — green output |

## Unit IV — Forms and CSRF

**Demo step:** submit an invalid report form, then a valid one, and show the redirect and flash message.

| Demo | How to show it |
| --- | --- |
| Validation error | Submit an empty/invalid form; field-level errors appear next to fields |
| Valid submit + redirect | Submit a valid report; success message and PRG redirect |
| `{% csrf_token %}` | Show the token in a form and the POST check |
| Image validation | Try a `.gif`, a text file renamed `.jpg`, or a > 5 MB upload |

## Unit V — ORM shell, migrations, admin, groups

**Demo step:** run the shell snippet, then `/admin/` and `setup_groups` twice.

| Demo | How to show it |
| --- | --- |
| Shell CRUD | `python manage.py shell`: create, filter/update, delete; one FK query |
| Migrations | Committed migration files; `db.sqlite3` is not in git |
| Admin | `/admin/` with all 16 app models registered (`list_display`, `list_filter`, `search_fields`) |
| Groups | `python manage.py setup_groups` twice; show the exact per-group permissions |

## Unit VI — Sessions, cookies and permissions

**Demo step:** visit `/` twice, dismiss an alert, save a district, then try a protected page as a Citizen.

| Demo | How to show it |
| --- | --- |
| Protected page redirect | Anonymous `/dashboard/` → `/accounts/login/?next=/dashboard/` |
| Dismissible banner | Dismiss a critical active alert; refresh in the session — hidden; fresh session — visible |
| Preferred location | Save a Punjab district; alert and resource lists filter by it; Clear removes it |
| Last-visit cookie | First visit sets a 30-day cookie; next visit shows "Welcome back, last visit: DD-MM-YYYY hh:mm AM/PM" |
| Permissions | Citizen cannot edit contacts; only Admin changes statuses; Volunteer accepts/completes own tasks |

## Cross-cutting evidence

- Dashboard numbers change live after adding records via shell/admin — nothing hard-coded.
- SOS appears first and in red on the admin list and in the dashboard SOS count.
- `python manage.py seed_demo_data` (Phase 10) will be idempotent; until then create demo data via shell/admin.
- `git log --oneline --graph` shows foundation, app branches and the security fix; no secrets in any commit.
- Safety notice "SafeSphere does not replace official emergency services — call 112" is visible in the footer.
- At 360 px, tables scroll horizontally and buttons/badges remain readable.
