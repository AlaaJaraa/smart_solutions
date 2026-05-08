frappe.listview_settings["Employee Checkin"] = {
	onload: function (listview) {
		listview.page.add_inner_button(__("Check Late Attendance"), function () {
			frappe.confirm(
				__("This will send late-arrival notification emails to all employees who checked in after 9:00 AM today. Continue?"),
				function () {
					frappe.call({
						method: "smart_solutions.tasks.check_late_attendance",
						freeze: true,
						freeze_message: __("Checking attendance and sending notifications..."),
						callback: function (r) {
							frappe.show_alert({
								message: __("Late attendance check completed. Check the Error Log for any issues."),
								indicator: "green",
							});
						},
					});
				}
			);
		});
	},
};
