import frappe
from smart_solutions.custom_fields import get_custom_fields


def before_uninstall():
    custom_fields = get_custom_fields()

    for doctype, fields in custom_fields.items():
        for field in fields:
            fieldname = field.get("fieldname")
            if not fieldname:
                continue
            cf_name = f"{doctype}-{fieldname}"

            if frappe.db.exists("Custom Field", cf_name):
                frappe.delete_doc("Custom Field", cf_name, ignore_permissions=True)
                frappe.logger().info(
                    f"[smart_solutions] Removed Custom Field: {cf_name}"
                )

    frappe.db.commit()
    frappe.logger().info("[smart_solutions] All custom fields removed successfully.")
