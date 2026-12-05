# SafeSphere — Instructor Presentation & Viva Guide

**Tagline:** *Prepare. Respond. Recover.*  
**Stack:** Python 3.15+, Django 5.2, SQLite, Bootstrap 5, Leaflet + OpenStreetMap, Open-Meteo Live Weather API, Vanilla JavaScript.

---

## 1. Project Overview (30-Second Pitch)
SafeSphere is a **community disaster preparedness, real-time emergency response, and recovery platform** built with Django 5.2 for Punjab, India. Unlike a static CRUD app, it connects **Citizens**, **Volunteers**, and **Control-Room Admins** with live geospatial mapping, browser GPS capture, real-time weather risk advisories, shelter capacity tracking, in-app notifications, CSV exports, and a Safe-Person / Missing Person finder.

---

## 2. User Roles & Access Control (Django Groups & Permissions)
Permissions are enforced server-side using Django's built-in `Group` and `permission_required` system (no fragile hardcoded role checks):
1. **Citizen**:
   - Raise one-click **SOS** or detailed **Emergency Reports** (with GPS coordinates & photo upload).
   - Submit **Help Requests** (food, water, medical, rescue).
   - Report **Hazards** and **Damage**.
   - Mark **"I'm Safe"** check-ins, track personal **Preparedness Checklists**, and print a **Family Emergency Card**.
   - Search **Safe-Person / Missing Person** notices.
2. **Volunteer**:
   - Register skills and preferred district (`VolunteerProfile`).
   - View and accept/complete assigned **Volunteer Tasks**.
   - Update live **Shelter Occupancy** (`+1 / -1` check-in/check-out).
3. **Admin (Control Room)**:
   - Publish **Disasters**, **Critical Alerts** (triggers automatic notifications), and **Recovery Updates**.
   - Triage **SOS-first** Emergency Reports, verify Hazards/Damage, and assign Volunteers to Help Requests.
   - Export filtered **CSV reports** for offline control-room coordination.

---

## 3. Real-Life Features Added (How to Demo & Explain Each)

### Feature 1: Interactive Live Incident & Shelter Map (`/map/`)
- **What it does:** Plots active shelters/resources, unresolved SOS/emergency reports, and hazards on an interactive **Leaflet + OpenStreetMap** map with layer toggles and a **"Find Nearest Available Shelter (GPS)"** button using the Haversine distance formula.
- **Privacy & Reliability:** The JSON feed (`/map/data/`) intentionally omits reporter phone numbers and usernames. Records without exact coordinates fall back to Punjab district centroids (`core/districts.py`).
- **Key files:** `core/views.py` (`live_map`, `live_map_data`), `core/districts.py`, `templates/core/live_map.html`.

### Feature 2: Browser GPS Geolocation on Emergency & SOS Forms
- **What it does:** A **"Use My Current Location (GPS)"** button on Emergency Report, SOS, and Hazard forms uses `navigator.geolocation.getCurrentPosition()` to auto-fill `latitude` and `longitude`.
- **Key files:** `static/js/gps.js`, `reports/models.py`, `reports/forms.py`.

### Feature 3: Live Weather & Disaster Risk Advisory Widget
- **What it does:** Queries **Open-Meteo** (no API key required) for the user's preferred district on the Homepage and Dashboard, caches results for 15 minutes via Django's cache framework, and computes risk advisories (*High Flood Risk*, *Severe Heatwave Risk*, *High Wind Advisory*, or *Normal Conditions*) with graceful offline fallback.
- **Key files:** `core/weather.py`, `templates/includes/weather_widget.html`.

### Feature 4: In-App Notification Center (`/notifications/`)
- **What it does:** Automatically creates notifications (`core.models.Notification`) when:
  - A Critical/High Alert is issued (`disasters/views.py`).
  - An Emergency Report or Help Request status changes (`reports/views.py`).
  - A Volunteer is assigned a new task (`resources/views.py`).
- Includes a navbar unread badge with lightweight 30-second background polling (`/notifications/unread-count/`).
- **Key files:** `core/models.py`, `core/context_processors.py`, `templates/core/notifications.html`.

### Feature 5: Live Shelter Occupancy Tracking (`/resources/`)
- **What it does:** Tracks `occupied_capacity` vs. `capacity` with Bootstrap progress bars (*Available / Filling Fast / Full*) and `+1 / -1` quick buttons for Admins and Volunteers. Automatically syncs `availability_status` (`available` → `limited` at 75% → `full` at 100%).
- **Key files:** `resources/models.py` (`sync_availability_from_capacity`), `resources/views.py` (`resource_adjust_occupancy`).

### Feature 6: Control-Room CSV Exports & Printable Family Emergency Card
- **CSV Exports** (`/reports/export/csv/`, `/help/export/csv/`): Admin-only endpoints using Python's `csv.writer` to download SOS-prioritized incident logs for offline coordination.
- **Printable Emergency Card** (`/accounts/emergency-card/`): Uses CSS `@media print` to hide navigation/chrome and produce a pocket-ready card with citizen info, nearest open shelters, and official helplines (`112`).

### Feature 7: Safe-Person & Missing Person Finder (`/person-finder/`)
- **What it does:** Allows families to search privacy-safe **"I'm Safe" check-ins** by name/district and post or resolve **Missing Person** notices (`disasters.models.MissingPerson`).
- **Key files:** `disasters/models.py`, `disasters/views.py`, `templates/disasters/person_finder.html`.

---

## 4. Quick Demo Walkthrough (5 Minutes for Your Instructor)
1. **Homepage (`/`)**: Show live ORM counts, last-visit cookie, and the **Live Weather & Risk Advisory** widget.
2. **Live Map (`/map/`)**: Toggle Shelters / SOS / Hazards layers and click **Find Nearest Available Shelter (GPS)**.
3. **Send SOS (`/reports/sos/`)**: Click **Use My Current Location (GPS)**, submit an SOS, and show it appearing at the top of `/reports/` (SOS-first ordering).
4. **Admin Triage & Notifications**: Log in as `safesphere_admin`, advance the report status, export **CSV**, and show the **Alerts & Updates** notification badge on the citizen account.
5. **Shelter Occupancy (`/resources/`)**: Click `+1` on a shelter and watch the progress bar and status badge update automatically.
6. **Person Finder (`/person-finder/`) & Emergency Card (`/accounts/emergency-card/`)**: Search a safe check-in, post/resolve a missing person notice, and show the print-ready Emergency Card.

---

## 5. Verification Commands
```sh
source .venv/bin/activate
python manage.py check
python manage.py test
python manage.py runserver
```
