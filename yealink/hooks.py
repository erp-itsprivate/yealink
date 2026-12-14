app_name = "yealink"
app_title = "Yealink"
app_publisher = "ItsPrivate"
app_description = "Yeastar PBX Integration"
app_email = "developer@itsprivate.net"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "yealink",
# 		"logo": "/assets/yealink/logo.png",
# 		"title": "Yealink",
# 		"route": "/yealink",
# 		"has_permission": "yealink.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/yealink/css/yealink.css"
app_include_js = "/assets/yealink/js/pbx_integration.js?v=2026121401"

extend_bootinfo = "yealink.boot.extend_bootinfo"

# include js, css files in header of web template
# web_include_css = "/assets/yealink/css/yealink.css"
# web_include_js = "/assets/yealink/js/yealink.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "yealink/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "yealink/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }
permission_query_conditions = {
    "To Do": "yealink.utils.get_todo_query_conditions"
}
# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "yealink.utils.jinja_methods",
# 	"filters": "yealink.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "yealink.install.before_install"
# after_install = "yealink.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "yealink.uninstall.before_uninstall"
# after_uninstall = "yealink.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "yealink.utils.before_app_install"
# after_app_install = "yealink.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "yealink.utils.before_app_uninstall"
# after_app_uninstall = "yealink.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "yealink.notifications.get_notification_config"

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

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"yealink.tasks.all"
# 	],
# 	"daily": [
# 		"yealink.tasks.daily"
# 	],
# 	"hourly": [
# 		"yealink.tasks.hourly"
# 	],
# 	"weekly": [
# 		"yealink.tasks.weekly"
# 	],
# 	"monthly": [
# 		"yealink.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "yealink.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "yealink.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "yealink.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["yealink.utils.before_request"]
# after_request = ["yealink.utils.after_request"]

# Job Events
# ----------
# before_job = ["yealink.utils.before_job"]
# after_job = ["yealink.utils.after_job"]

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
# 	"yealink.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

