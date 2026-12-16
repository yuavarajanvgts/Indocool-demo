app_name = "indocool_demo"
app_title = "Indocool Demo"
app_publisher = "Yuvarajan S"
app_description = "Manufacturing Company"
app_email = "yuvarajan.s@vishgyana.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
	{
		"name": "indocool_demo",
		"logo": "/assets/indocool_demo/logo.png",
		"title": "Indocool Demo",
		"route": "/desk/indocool-demo"
	}
]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `indocool_demo/dock/indocool_demo/indocool_demo.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/indocool_demo/css/indocool_demo.css"
# app_include_js = "/assets/indocool_demo/js/indocool_demo.js"
app_include_js = [
	"/assets/indocool_demo/js/job_picker.js",
	"/assets/indocool_demo/js/chart_drilldown.js",
]

# include js, css files in header of web template
# web_include_css = "/assets/indocool_demo/css/indocool_demo.css"
# web_include_js = "/assets/indocool_demo/js/indocool_demo.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "indocool_demo/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "indocool_demo/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
jinja = {
	"methods": [
		"indocool_demo.api.office_wo_qr",
		"indocool_demo.isc_barcode.upca_barcode",
		"indocool_demo.isc_barcode.code128_barcode",
	],
}

# Installation
# ------------

# before_install = "indocool_demo.install.before_install"
# after_install = "indocool_demo.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "indocool_demo.uninstall.before_uninstall"
# after_uninstall = "indocool_demo.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "indocool_demo.utils.before_app_install"
# after_app_install = "indocool_demo.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "indocool_demo.utils.before_app_uninstall"
# after_app_uninstall = "indocool_demo.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "indocool_demo.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "indocool_demo.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "indocool_demo.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["indocool_demo.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	# When manufacturing finishes (Work Order Completed), mark the linked Logbook job as Finished
	"Stock Entry": {
		"on_submit": "indocool_demo.events.stock_entry_on_submit",
		"on_cancel": "indocool_demo.events.stock_entry_on_cancel",
	},
	"Work Order": {
		"on_update": "indocool_demo.events.work_order_on_update",
	},
	# Carry the Job # from the Material Request onto its Purchase Order
	"Purchase Order": {"validate": "indocool_demo.events.set_job_number_from_material_request"},
}

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"indocool_demo.tasks.all"
# 	],
# 	"daily": [
# 		"indocool_demo.tasks.daily"
# 	],
# 	"hourly": [
# 		"indocool_demo.tasks.hourly"
# 	],
# 	"weekly": [
# 		"indocool_demo.tasks.weekly"
# 	],
# 	"monthly": [
# 		"indocool_demo.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "indocool_demo.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "indocool_demo.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "indocool_demo.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "indocool_demo.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["indocool_demo.utils.before_request"]
# after_request = ["indocool_demo.utils.after_request"]

# Job Events
# ----------
# before_job = ["indocool_demo.utils.before_job"]
# after_job = ["indocool_demo.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"indocool_demo.auth.validate"
# ]

# on_social_login = "indocool_demo.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []


# --- Indocool SOP 1 prototype ---
override_whitelisted_methods = {
	"erpnext.stock.doctype.material_request.material_request.make_purchase_order": "indocool_demo.events.make_purchase_order",
}

# The Job Card is a status + quantity acknowledgement here; it never creates its own
# time logs (those are mirrored in, clean, from the Daily Time Sheet). See the override.
override_doctype_class = {
	"Job Card": ["indocool_demo.overrides.job_card.ISCJobCard"],
}

after_install = "indocool_demo.setup.after_install"
after_migrate = "indocool_demo.setup.after_migrate"

# ISC fields on the standard Work Order
doctype_js = {"Work Order": "public/js/work_order.js", "Material Request": "public/js/material_request.js", "Job Card": "public/js/job_card.js"}


# Customizations that live in the database, exported with `bench export-fixtures` (Logbook is intentionally excluded)
fixtures = [
	{"dt": "Letter Head", "filters": [["name", "=", "Indocool"]]},
	{"dt": "Custom Field", "filters": [["dt", "in", ["Work Order", "Material Request", "Material Request Item", "Purchase Order", "Job Card", "Job Card Time Log"]]]},
	{"dt": "Property Setter", "filters": [["doc_type", "in", ["Work Order", "Material Request", "Material Request Item"]]]},
	{"dt": "Print Format", "filters": [["name", "in", [
		"ISC Production Work Order", "ISC Office Work Order", "ISC Raw Material List", "ISC Material Request Sheet", "ISC Pick List", "ISC Job Summary", "ISC Blue Sheet"]]]},
	{"dt": "Workflow", "filters": [["name", "=", "Indocool MR Approval"]]},
	{"dt": "Workflow State", "filters": [["name", "in", ["Pending Approval", "Draft", "Rejected", "Approved", "Pending"]]]},
	{"dt": "Workflow Action Master", "filters": [["name", "in", ["Request Approval", "Review", "Reject", "Approve"]]]},
	{"dt": "Notification", "filters": [["name", "=", "Material Request Receipt Notification"]]},
]
