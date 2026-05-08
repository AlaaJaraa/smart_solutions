import frappe
import requests
from frappe import _
from frappe.utils import nowdate, get_datetime, format_datetime



SETTINGS_DOCTYPE = "Smart Solutions Settings"
SETTINGS_FIELD   = "openweathermap_api_key"


def get_weather_api_key():
    """Fetch the OpenWeatherMap API key from the configured Settings doctype."""
    if not frappe.db.exists("DocType", SETTINGS_DOCTYPE):
        frappe.log_error(
            title="[smart_solutions] Missing Settings DocType",
            message=(
                f"DocType '{SETTINGS_DOCTYPE}' does not exist. "
                "Please create it as a Single doctype and add your API key."
            ),
        )
        return None

    api_key = frappe.db.get_single_value(SETTINGS_DOCTYPE, SETTINGS_FIELD)

    if not api_key:
        frappe.log_error(
            title="[smart_solutions] Missing API Key",
            message=(
                f"Field '{SETTINGS_FIELD}' in '{SETTINGS_DOCTYPE}' is empty. "
                "Please add your OpenWeatherMap API key."
            ),
        )
        return None

    return api_key


def get_temperature(city, api_key):
    """
    Fetch current temperature (°C) for a city via OpenWeatherMap.
    Returns a float on success, or None on failure.
    """
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "q":     city,
        "appid": api_key,
        "units": "metric",   # Celsius
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        return data["main"]["temp"]

    except requests.exceptions.HTTPError as e:
        frappe.log_error(
            title=f"[smart_solutions] Weather API HTTP Error for '{city}'",
            message=str(e),
        )
    except requests.exceptions.RequestException as e:
        frappe.log_error(
            title=f"[smart_solutions] Weather API Connection Error for '{city}'",
            message=str(e),
        )
    except (KeyError, ValueError) as e:
        frappe.log_error(
            title=f"[smart_solutions] Weather API Unexpected Response for '{city}'",
            message=str(e),
        )

    return None


def send_late_notification(employee_doc, checkin_time, temperature, city):
    """Send a late-arrival notification email to the employee."""

    recipient = (
        employee_doc.get("company_email")
        or employee_doc.get("personal_email")
    )

    if not recipient:
        frappe.log_error(
            title="[smart_solutions] No Email for Employee",
            message=(
                f"Employee {employee_doc.name} ({employee_doc.employee_name}) "
                "has no email address configured. Skipping notification."
            ),
        )
        return

    formatted_time = format_datetime(checkin_time, "hh:mm a")

    if temperature is not None:
        weather_line = (
            f"<p>Current temperature in <strong>{city}</strong>: "
            f"<strong>{temperature:.1f} C</strong></p>"
        )
    else:
        weather_line = (
            f"<p>Weather data for <strong>{city}</strong> is currently unavailable.</p>"
        )

    subject = _("Late Arrival Notification — {0}").format(nowdate())

    message = f"""
    <p>Dear <strong>{employee_doc.employee_name}</strong>,</p>

    <p>
        This is an automated notification to inform you that your attendance
        was recorded at <strong>{formatted_time}</strong> today ({nowdate()}),
        which is after the expected check-in time of <strong>9:00 AM</strong>.
    </p>

    {weather_line}

    <p>
        If you believe this was recorded in error, or if you had prior
        approval for a late start, please inform your manager.
    </p>

    <p>Best regards,<br>HR Department</p>
    """

    frappe.sendmail(
        recipients=[recipient],
        subject=subject,
        message=message,
    )

    frappe.logger().info(
        f"[smart_solutions] Late notification queued for {employee_doc.employee_name} "
        f"({recipient}) — check-in at {formatted_time}"
    )


@frappe.whitelist()
def check_late_attendance():
    """
    Main scheduled task.

    Finds all Employee Check-in records for today where:
      - log_type = 'IN'
      - time is after 09:00 AM

    For each late employee it:
      1. Fetches the employee's city from the Employee record.
      2. Calls OpenWeatherMap to get the current temperature.
      3. Sends a late-arrival email to the employee.
    """

    FALLBACK_API_KEY = "efcd5e3deff920cf463bae4a69352747"
    api_key = get_weather_api_key() or FALLBACK_API_KEY

    today = nowdate()
    cutoff_time = get_datetime(f"{today} 09:00:00")

    # Fetch all IN check-ins today that are strictly after 09:00
    late_checkins = frappe.db.get_all(
        "Employee Checkin",
        filters=[
            ["time", ">=", f"{today} 00:00:00"],
            ["time", "<=", f"{today} 23:59:59"],
            ["log_type", "=", "IN"],
            ["time", ">", str(cutoff_time)],
        ],
        fields=["employee", "employee_name", "time"],
        order_by="time asc",
    )

    if not late_checkins:
        frappe.logger().info(
            f"[smart_solutions] check_late_attendance: No late check-ins found for {today}."
        )
        return

    frappe.logger().info(
        f"[smart_solutions] check_late_attendance: Found {len(late_checkins)} late check-in(s) for {today}."
    )

    # Deduplicate check — keep only the earliest check-in per employee
    seen = {}
    for checkin in late_checkins:
        emp = checkin["employee"]
        if emp not in seen:
            seen[emp] = checkin

    for employee_id, checkin in seen.items():
        try:
            employee_doc = frappe.get_doc("Employee", employee_id)

            city = employee_doc.get("city")
            temperature = None

            if city and api_key:
                temperature = get_temperature(city, api_key)
            elif not city:
                frappe.log_error(
                    title="[smart_solutions] Employee Missing City",
                    message=(
                        f"Employee {employee_id} ({employee_doc.employee_name}) "
                        "has no city configured. Weather data will be skipped."
                    ),
                )

            send_late_notification(
                employee_doc=employee_doc,
                checkin_time=checkin["time"],
                temperature=temperature,
                city=city or "Unknown",
            )

        except Exception as e:
            # Log and continue — don't let one failure block others
            frappe.log_error(
                title=f"[smart_solutions] Error processing employee {employee_id}",
                message=frappe.get_traceback(),
            )
