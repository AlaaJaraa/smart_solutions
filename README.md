# Smart Solutions — ERPNext Late Attendance Notifier

A custom ERPNext/Frappe app built as a technical assessment for **Smart Solutions**.

## Overview

This app automates employee late-arrival notifications in ERPNext. Every working day at **10:00 AM**, the system:

1. Scans all `Employee Checkin` records for the current day where `log_type = IN` and check-in time is **after 9:00 AM**
2. Fetches the employee's **city** from their Employee record
3. Calls the **OpenWeatherMap API** to retrieve the current temperature for that city
4. Sends a **late-arrival notification email** to the employee containing the check-in time and the current temperature

---

## Features

- **Automated daily scheduler** — runs at 10:00 AM via cron, covering all late employees without manual intervention
- **Weather integration** — pulls real-time temperature using OpenWeatherMap's current weather API
- **Smart deduplication** — if an employee has multiple IN records, only the earliest is processed (one email per employee per day)
- **Graceful degradation** — missing city or API key does not crash the task; the email is still sent without the weather data
- **Manual trigger button** — a "Check Late Attendance" button on the Employee Checkin list page allows testing without waiting for the scheduler
- **Clean install/uninstall** — custom fields are created on install and removed automatically on uninstall

---

## Custom Field Added

| DocType | Field Name | Type | Purpose |
|---------|------------|------|---------|
| Employee | `city` | Data | Stores the employee's city for weather API lookup |

---

## File Structure

```
smart_solutions/
├── hooks.py              # Registers scheduler (cron 10 AM), list JS, install/uninstall hooks
├── install.py            # after_install: creates custom fields via create_custom_fields()
├── uninstall.py          # before_uninstall: removes all custom fields cleanly
├── custom_fields.py      # Single source of truth for all custom field definitions
├── tasks.py              # Core logic: late check detection, weather fetch, email sending
└── public/js/
    └── employee_checkin.js  # Adds "Check Late Attendance" button to the list view
```

---

## Configuration

### OpenWeatherMap API Key

The app reads the API key from a Single doctype:

| Setting | Value |
|---------|-------|
| DocType name | `Smart Solutions Settings` |
| Field name | `openweathermap_api_key` |

If the Settings doctype does not exist or the field is empty, a hardcoded fallback key is used automatically.

### Employee Email

The app resolves the recipient email in this priority order:

1. `company_email`
2. `personal_email`

Configure at least one of these in the Employee record under the **Contact Details** tab.

---

## Installation

```bash
cd /path/to/your/bench
bench get-app smart_solutions
bench --site your.site.name install-app smart_solutions
bench --site your.site.name migrate
bench build --app smart_solutions
```

Installing the app automatically creates the `city` custom field on the Employee doctype.

## Uninstallation

```bash
bench --site your.site.name uninstall-app smart_solutions
```

Uninstalling removes all custom fields added by this app.

---

## Manual Testing

To trigger the function without waiting for the daily scheduler:

**Via UI:** Open `HR > Employee Checkin` list → click **"Check Late Attendance"** button in the page toolbar

**Via CLI:**
```bash
bench --site your.site.name execute smart_solutions.tasks.check_late_attendance
```

Queued emails are visible at **Settings → Email Queue**.

---

## Tech Stack

- **Framework:** Frappe v15 / ERPNext
- **Language:** Python 3.10
- **External API:** [OpenWeatherMap Current Weather API](https://openweathermap.org/current)
- **Email:** Frappe built-in `frappe.sendmail()` with queue support

---

## License

MIT
