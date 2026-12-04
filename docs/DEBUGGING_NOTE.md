# Debugging note

This note records bugs that **actually occurred** in this project and how they were found and fixed. Django's full test tracebacks and `assertNumQueries` were the main diagnostic tools. Django Debug Toolbar is installed and available at `/__debug__/` when `DEBUG=True` for manually inspecting queries and templates; no logging configuration changes were needed for these fixes.

## 1. Photo validator crashed on `ImageFieldFile`

**Symptom:** submitting a valid PNG on an emergency report form raised `AttributeError: 'ImageFieldFile' object has no attribute 'content_type'` during `ModelForm._post_clean()`.

**Cause:** `validate_report_image` assumed it always received a raw `UploadedFile`. Django's model `full_clean()` passes an `ImageFieldFile`, which exposes `.file` containing the real upload.

**Fix:** `core.validators.validate_report_image` now reads `content_type` and `size` from the object or, failing that, from its `.file` attribute. It then opens the bytes with Pillow and calls `verify()`, so a text file renamed `.jpg` is rejected by content, not extension.

**Verification:** tests post a valid PNG, a GIF, a fake `.png` containing text, and a text file renamed `.jpg` on both hazard and damage forms.

## 2. Over-broad Citizen/Volunteer permissions

**Symptom:** the initial permission matrix gave Citizens `disasters.add_emergencycontact` and Volunteers `resources.change_volunteertask`, although contacts and task assignment are Admin operations.

**Cause:** the matrix was written before the contact and task features existed and was never re-audited.

**Fix:** removed both permissions from `accounts/permissions.py`. `setup_groups` uses `permissions.set(...)`, so running it again removes stale permissions from existing groups. Volunteer task accept/complete still works because those views check task ownership, not a model permission.

**Verification:** an exact-permission test for the Volunteer group, a group audit forbidding add/change/delete on contacts, disasters, alerts, guides, resources, recovery updates and volunteer tasks, and 403 tests for Citizens and Volunteers on contact CRUD.

## 3. Timezone mismatch in the help-request date filter

**Symptom:** Admin `?date=` filtering missed a request created "yesterday" in local time.

**Cause:** `created_at__date=...` compared against the UTC date, while the project displays `Asia/Kolkata` time. A record at 23:55 UTC is already the next local day.

**Fix:** `reports.views.help_list` now builds a timezone-aware half-open interval with `timezone.make_aware(datetime.combine(chosen, time.min))` and filters `created_at__gte=start`, `created_at__lt=start + 1 day`.

**Verification:** the filter test sets `created_at` to a known old timestamp using `timezone.now() - timedelta(days=2)` and checks the local date.

## 4. The 500 page was verified, not re-fixed here

A query-free 500 page was already achieved in Phase 8 stage 1: `core.views.error_500` uses `render_to_string("500.html")` with no request context, and `templates/500.html` is standalone (inline CSS, link to `/`) instead of extending `base.html`. No new bug was found or fixed in Phase 9.

**Verification in Phase 9:** `assertNumQueries(0)` around the handler under `@override_settings(DEBUG=False)`, plus a test that both the 404 and 500 pages render with no traceback.

## 5. Manual walkthrough: custom 404 and 500 with `DEBUG=False`
1. Edit `.env`: set `DEBUG=False` and `ALLOWED_HOSTS=127.0.0.1,localhost`.
2. Start the server with static files still served: `python manage.py runserver --insecure`.
3. Visit `http://127.0.0.1:8000/definitely-not-a-page/` — the custom `404.html` should appear with a link home.
4. To see the 500 page, temporarily add a URL to a view that raises an exception, visit it, then **remove the temporary view and URL**.
5. Restore `DEBUG=True` in `.env` for normal development.

The automated equivalent uses `@override_settings(DEBUG=False, ALLOWED_HOSTS=[...])` and the test client, so the walkthrough is not required to verify the handlers.

## 6. Dashboard panel visibility (hardening change)

This is a hardening change, not a bug fix. The "Five most recent emergency reports" panel on the dashboard is now shown only to Admin users. Other users still see "Your reports". Covered by tests in `core/tests.py`.
