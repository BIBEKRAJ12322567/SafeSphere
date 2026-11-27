# URL_MAP.md

Frozen URL patterns. Names (`app:name`) and paths must not be renamed (NFR-M2). Access codes: **P** public, **L** logged in, **V** volunteer permission, **A** admin/staff. All pages extend `templates/base.html`.

## Core / accounts

| Path | Name | View | Access | Method / notes |
| --- | --- | --- | --- | --- |
| `/` | `core:home` | home | P | GET; public landing page |
| `/dashboard/` | `core:dashboard` | dashboard | L | GET; four ORM counts, SOS count |
| `/accounts/signup/` | `accounts:signup` | signup | P | GET/POST; role Citizen or Volunteer only |
| `/accounts/login/` | `accounts:login` | login | P | GET/POST; Django `LoginView` |
| `/accounts/logout/` | `accounts:logout` | logout | L | POST preferred; Django `LogoutView` |
| `/accounts/profile/` | `accounts:profile` | profile | L | GET/POST; own profile only |
| `/admin/` | — | Django admin | A | Staff only |

## Disasters, alerts, guides

| Path | Name | View | Access | Method / notes |
| --- | --- | --- | --- | --- |
| `/alerts/` | `disasters:alert_list` | alert list | P | GET `?q=` keyword, `?district=` preferred filter, paginated 20 |
| `/alerts/<int:pk>/` | `disasters:alert_detail` | alert detail | P | GET; 404 handler for unknown id |
| `/alerts/dismiss/` | `disasters:alert_dismiss` | dismiss banner | P | POST; stores alert id in session |
| `/alerts/preferred-location/` | `disasters:preferred_location` | save district | P | POST; stores district in session |
| `/guides/` | `disasters:guide_list` | guide list | P | GET `?type=` filter |
| `/guides/<int:pk>/` | `disasters:guide_detail` | guide detail | P | GET |
| `/check-in/` | `disasters:check_in` | check-in | L | GET/POST; only when an active disaster exists |
| `/contacts/` | `disasters:contact_list` | contacts | L | GET/POST; own emergency services entries |
| `/checklist/` | `disasters:checklist` | checklist | L | GET/POST; progress percentage |
| `/recovery/` | `disasters:recovery_list` | recovery updates | P | GET; newest first |

## Reports

| Path | Name | View | Access | Method / notes |
| --- | --- | --- | --- | --- |
| `/reports/new/` | `reports:report_create` | create report | L | GET/POST; optional photo |
| `/reports/sos/` | `reports:sos_create` | one-click SOS | L | POST; `is_sos=True`, critical |
| `/reports/mine/` | `reports:report_mine` | my reports | L | GET; own reports only |
| `/reports/all/` | `reports:report_list` | all reports | A | GET; SOS first |
| `/reports/<int:pk>/` | `reports:report_detail` | report detail | L/A | GET; owner or admin |
| `/reports/<int:pk>/status/` | `reports:report_status` | change status | A | POST; forward transitions only |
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
| `/resources/` | `resources:resource_list` | directory | P | GET `?type=` and `?q=`; paginated 20 |
| `/resources/<int:pk>/` | `resources:resource_detail` | resource detail | P | GET; contact details only to logged-in users |
| `/volunteers/register/` | `resources:volunteer_register` | become a volunteer | V | GET/POST; creates `VolunteerProfile` |
| `/volunteers/tasks/` | `resources:task_list` | my tasks | V/A | GET |
| `/volunteers/tasks/<int:pk>/accept/` | `resources:task_accept` | accept task | V | POST; assigned → accepted |
| `/volunteers/tasks/<int:pk>/complete/` | `resources:task_complete` | complete task | V | POST; accepted → completed |
| `/volunteers/tasks/assign/` | `resources:task_assign` | assign volunteer | A | GET/POST; creates `VolunteerTask` |

## Error handlers

| Condition | Handler | Template |
| --- | --- | --- |
| 404 | `core.views.error_404` (`handler404` in root URLconf) | `templates/404.html` |
| 403 | `core.views.error_403` | `templates/403.html` |
| 500 | `core.views.error_500` (`handler500` in root URLconf) | `templates/500.html` |

To see the custom 500 page locally: set `DEBUG=False`, `ALLOWED_HOSTS=127.0.0.1,localhost` in `.env`, run `python manage.py runserver --insecure`, and temporarily visit a test view that raises an exception. Remove the test view afterwards.
