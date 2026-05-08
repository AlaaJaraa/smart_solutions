import frappe
from frappe import _

def get_custom_fields():
    return {
        "Employee": [
            {
                "fieldname": "city",
                "fieldtype": "Data",
                "label": _("City"),
                "insert_after": "salutation",
                "in_list_view": 1,
                "module": "Smart Solutions"
            },
        ]
    }