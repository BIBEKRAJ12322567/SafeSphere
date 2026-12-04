# URL_MAP.md

Frozen URL patterns. Names (`app:name`) and paths must not be renamed (NFR-M2). Access codes: **P** public, **L** logged in, **V** volunteer permission, **A** admin/staff. All pages extend `templates/base.html`. List pages are paginated at 10 items (NFR-P2).

## Core / accounts

| Path | Name | View | Access | Method / notes |
| --- | --- | --- | --- | --- |
| `/` | `core:home` | home | P | GET; public landing page |
| `/dashboard/` | `core:dashboard` | dashboard | L | GET; four ORM counts, SOS count; recent-reports panel shown to Admin only |
| `/accounts/signup/` | `accounts:signup` | signup | P | GET/POST; role Citizen or Volunteer only |
| `/accounts/login/` | `accounts:login` | login | P | GET/POST; Django `LoginView` |
| `/accounts/logout/` | `accounts:logout` | logout | L | POST preferred; Django `LogoutView` |
| `/accounts/profile/` | `accounts:profile` | profile | L | GET/POST; own profile only |
| `/admin/` | — | Django admin | A | Staff only |

## Disasters, alerts, guides

Admin-only views below are protected with `@login_required` plus `@permission_required("disasters.<action>_<model>")` (Django Groups), never `Profile.role`.

| Path | Name | View | Access | Method / notes |
| --- | --- | --- | --- | --- |
| `/disasters/` | `disasters:disaster_list` | disaster list | P | GET; paginated 10 |
| `/disasters/<int:pk>/` | `disasters:disaster_detail` | disaster detail | P | GET; 404 for unknown id |
| `/disasters/new/` | `disasters:disaster_create` | create disaster | A | GET form / POST save, PRG + message |
| `/disasters/<int:pk>/edit/` | `disasters:disaster_update` | edit disaster | A | GET form / POST save, PRG + message |
| `/disasters/<int:pk>/delete/` | `disasters:disaster_delete` | delete disaster | A | GET confirmation / POST delete, PRG + message |
| `/alerts/` | `disasters:alert_list` | alert list | P | GET `?status=active\|resolved\|all`, `?disaster_type=`; paginated 10; history via status filter |
| `/alerts/<int:pk>/` | `disasters:alert_detail` | alert detail | P | GET; 404 for unknown id |
| `/alerts/new/` | `disasters:alert_create` | create alert | A | GET form / POST save, PRG + message |
| `/alerts/<int:pk>/edit/` | `disasters:alert_update` | edit alert | A | GET form / POST save, PRG + message |
| `/alerts/<int:pk>/delete/` | `disasters:alert_delete` | delete alert | A | GET confirmation / POST delete, PRG + message |
| `/alerts/dismiss/` | `disasters:alert_dismiss` | dismiss banner | P | POST `alert_id` (repeatable) + safe `next`; stores ids in session |
| `/alerts/preferred-location/` | `disasters:preferred_location` | save/clear district | P | POST `district` or `clear=1`; session default filter for alert **and** resource lists |
| `/guides/` | `disasters:guide_list` | guide list | P | GET `?q=` search, `?type=` filter; paginated 10 |
| `/guides/<slug:slug>/` | `disasters:guide_detail` | guide detail | P | GET by unique slug; 404 for unknown slug (replaces earlier `<int:pk>` draft) |
| `/check-in/` | `disasters:check_in` | check-in | L | GET form / POST `update_or_create`; only while a disaster is active; Admin counts table |
| `/contacts/` | `disasters:contact_list` | contacts | L | GET; grouped by category; Admin buttons via permissions |
| `/contacts/new/` | `disasters:contact_create` | create contact | A | GET form / POST save, PRG + message |
| `/contacts/<int:pk>/edit/` | `disasters:contact_update` | edit contact | A | GET form / POST save, PRG + message |
| `/contacts/<int:pk>/delete/` | `disasters:contact_delete` | delete contact | A | GET confirmation / POST delete |
| `/checklist/` | `disasters:checklist` | checklist | L | GET list + POST tick/untick (`item_id`); done/total and percentage |
| `/recovery/` | `disasters:recovery_list` | recovery updates | P | GET; newest first, paginated 10 |
| `/recovery/new/` | `disasters:recovery_create` | create update | A | GET form / POST save, PRG + message |
| `/recovery/<int:pk>/edit/` | `disasters:recovery_update` | edit update | A | GET form / POST save, PRG + message |
| `/recovery/<int:pk>/delete/` | `disasters:recovery_delete` | delete update | A | GET confirmation / POST delete |

## Reports

| Path | Name | View | Access | Method / notes |
| --- | --- | --- | --- | --- |
| `/reports/` | `reports:report_list` | my reports / all reports | L/A | GET `?status=`; own only for citizens, all SOS-first for Admin; paginated 10 |
| `/reports/mine/` | `reports:report_mine` | alias of report list | L | kept from earlier map |
| `/reports/all/` | `reports:report_list_all` | alias of report list | A | kept from earlier map |
| `/reports/new/` | `reports:report_create` | create report | L | GET/POST; optional photo |
| `/reports/sos/` | `reports:sos_create` | short SOS form | L | GET form + POST save; `is_sos=True`, critical |
| `/reports/<int:pk>/` | `reports:report_detail` | report detail | L/A | GET; owner or admin, others 404 |
| `/reports/<int:pk>/status/` | `reports:report_status` | change status | A | POST; forward transitions only |
| `/photo/<str:kind>/<int:pk>/` | `reports:report_photo` | protected report photo | L | GET; `kind` is `emergency`, `hazard` or `damage`; owner or matching `view_` permission, others 404; replaces direct `/media/` serving (hardening change) |
| `/help/` | `reports:help_list` | help list | L/V/A | GET; own for citizens, open for volunteers/admins |
| `/help/new/` | `reports:help_create` | create help request | L | GET/POST |
| `/help/<int:pk>/` | `reports:help_detail` | help detail | L/A | GET |
| `/help/<int:pk>/status/` | `reports:help_status` | change status | A | POST |
| `/hazards/` | `reports:hazard_list` | hazard list | L/A | GET; verified hazards visible to users |
| `/hazards/new/` | `reports:hazard_create` | create hazard | L | GET/POST |
| `/hazards/<int:pk>/` | `reports:hazard_detail` | hazard detail | L/A | GET |
| `/hazards/<int:pk>/status/` | `reports:hazard_status` | verify/fix/reject | A | POST |
| `/damage/` | `reports:damage_list` | damage list | L/A | GET |
| `/damage/new/` | `reports:damage_create` | create damage report | L | GET/POST |
| `/damage/<int:pk>/status/` | `reports:damage_status` | change status | A | POST |

## Resources and volunteers

| Path | Name | View | Access | Method / notes |
| --- | --- | --- | --- | --- |
| `/resources/` | `resources:resource_list` | directory | P | GET `?q=`, `?type=`, `?district=`; session preferred district is the default; paginated 10 |
| `/resources/<int:pk>/` | `resources:resource_detail` | resource detail | P | GET |
| `/resources/new/` | `resources:resource_create` | create resource | A | GET form / POST save, PRG + message |
| `/resources/<int:pk>/edit/` | `resources:resource_update` | edit resource | A | GET form / POST save, PRG + message |
| `/resources/<int:pk>/delete/` | `resources:resource_delete` | delete resource | A | GET confirmation / POST delete |
| `/volunteers/register/` | `resources:volunteer_register` | volunteer profile | V | GET/POST; creates or updates one `VolunteerProfile`; citizens refused |
| `/volunteers/tasks/` | `resources:volunteer_task_list` | open help requests | V/A | GET; read-only, hides location/contact/requester |
| `/volunteers/my-tasks/` | `resources:task_list_my` | my assigned tasks | V | GET; own tasks only, shows request location and contact phone |
| `/volunteers/tasks/<int:pk>/accept/` | `resources:task_accept` | accept task | V | POST; assigned → accepted, own task only |
| `/volunteers/tasks/<int:pk>/complete/` | `resources:task_complete` | complete task | V | POST; accepted → completed, own task only |
| `/volunteers/tasks/assign/` | `resources:task_assign` | assign volunteers | A | GET form / POST creates one or more `VolunteerTask` rows; duplicates reported, not raised |

## Error handlers

| Condition | Handler | Template |
| --- | --- | --- |
| 404 | `core.views.error_404` (`handler404` in root URLconf) | `templates/404.html` |
| 403 | `core.views.error_403` | `templates/403.html` |
| 500 | `core.views.error_500` (`handler500` in root URLconf) | `templates/500.html` |

To see the custom 500 page locally: set `DEBUG=False`, `ALLOWED_HOSTS=127.0.0.1,localhost` in `.env`, run `python manage.py runserver --insecure`, and temporarily visit a test view that raises an exception. Remove the test view afterwards.
