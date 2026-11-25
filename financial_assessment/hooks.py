after_migrate = "financial_assessment.install.configure_financial_assessment_desktop_icon"

app_name = "financial_assessment"
app_title = "Financial Assessment"
app_publisher = "DigiOpen Services Pvt Ltd"
app_description = "Financial Assessment Application"
app_email = "akash@digiopenservices.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page

add_to_apps_screen = [
    {
        "name": "financial_assessment",
        "title": "Financial Assessment",
        "route": "/desk/financial-assessment",
        "logo": "",
    }
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/financial_assessment/css/financial_assessment.css"

# app_include_css = [
#     "/assets/financial_assessment/css/custom_theme.css"
# ]

# app_include_js = "/assets/financial_assessment/js/financial_assessment.js"

# include js, css files in header of web template
# web_include_css = "/assets/financial_assessment/css/financial_assessment.css"
# web_include_js = "/assets/financial_assessment/js/financial_assessment.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "financial_assessment/public/scss/website"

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
# app_include_icons = "financial_assessment/public/icons.svg"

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
# jinja = {
# 	"methods": "financial_assessment.utils.jinja_methods",
# 	"filters": "financial_assessment.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "financial_assessment.install.before_install"
# after_install = "financial_assessment.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "financial_assessment.uninstall.before_uninstall"
# after_uninstall = "financial_assessment.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "financial_assessment.utils.before_app_install"
# after_app_install = "financial_assessment.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "financial_assessment.utils.before_app_uninstall"
# after_app_uninstall = "financial_assessment.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "financial_assessment.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "financial_assessment.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["financial_assessment.search.awesomebar_results"]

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

permission_query_conditions = {
    "Income And Expenses": "financial_assessment.permissions.get_permission_query_conditions",
    "Assets And Investments": "financial_assessment.permissions.get_permission_query_conditions",
    "Loans And Liabilities": "financial_assessment.permissions.get_permission_query_conditions",
    "Insurance Coverage": "financial_assessment.permissions.get_permission_query_conditions",
    "Future Goals": "financial_assessment.permissions.get_permission_query_conditions",
    "Financial Summary": "financial_assessment.permissions.get_permission_query_conditions",
    "Advisory And Recommendations": "financial_assessment.permissions.get_permission_query_conditions",
}

has_permission = {
    "Income And Expenses": "financial_assessment.permissions.has_permission",
    "Assets And Investments": "financial_assessment.permissions.has_permission",
    "Loans And Liabilities": "financial_assessment.permissions.has_permission",
    "Insurance Coverage": "financial_assessment.permissions.has_permission",
    "Future Goals": "financial_assessment.permissions.has_permission",
    "Financial Summary": "financial_assessment.permissions.has_permission",
    "Advisory And Recommendations": "financial_assessment.permissions.has_permission",
}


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

doc_events = {
    "Income And Expenses": {
        "before_insert": "financial_assessment.permissions.set_assessment_owner_from_client",
    },
    "Assets And Investments": {
        "before_insert": "financial_assessment.permissions.set_assessment_owner_from_client",
    },
    "Loans And Liabilities": {
        "before_insert": "financial_assessment.permissions.set_assessment_owner_from_client",
    },
    "Insurance Coverage": {
        "before_insert": "financial_assessment.permissions.set_assessment_owner_from_client",
    },
    "Future Goals": {
        "before_insert": "financial_assessment.permissions.set_assessment_owner_from_client",
    },
    "Financial Summary": {
        "before_insert": "financial_assessment.permissions.set_assessment_owner_from_client",
    },
    "Advisory And Recommendations": {
        "before_insert": "financial_assessment.permissions.set_assessment_owner_from_client",
    },
}

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"financial_assessment.tasks.all"
# 	],
# 	"daily": [
# 		"financial_assessment.tasks.daily"
# 	],
# 	"hourly": [
# 		"financial_assessment.tasks.hourly"
# 	],
# 	"weekly": [
# 		"financial_assessment.tasks.weekly"
# 	],
# 	"monthly": [
# 		"financial_assessment.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "financial_assessment.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "financial_assessment.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "financial_assessment.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "financial_assessment.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["financial_assessment.utils.before_request"]
# after_request = ["financial_assessment.utils.after_request"]

# Job Events
# ----------
# before_job = ["financial_assessment.utils.before_job"]
# after_job = ["financial_assessment.utils.after_job"]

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
# 	"financial_assessment.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

fixtures = [
    {
        "dt": "Client Script",
        "filters": [
            ["name", "=", "Financial Assessment Report"]
        ]
    },
    {
        "dt": "Print Format",
        "filters": [
            ["name", "=", "Financial Assessment Report"]
        ]
    },
    {
        "dt": "Role",
        "filters": [
            ["name", "in", [
                "Financial Assessment",
                "Financial Assessment Users",
                "Testing"
            ]]
        ]
    },
    {
        "dt": "Custom DocPerm",
        "filters": [
            ["role", "in", [
                "Financial Assessment",
                "Financial Assessment Users",
                "Testing"
            ]]
        ]
    },
    {
        "dt": "Web Page",
        "filters": [
            ["name", "=", "Financial Assessment"]
        ]
    }
]
