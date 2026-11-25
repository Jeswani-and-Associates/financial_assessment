import frappe


ASSESSMENT_WINDOWS = [
    ("Income And Expenses", "income_and_expenses"),
    ("Assets And Investments", "assets_and_investments"),
    ("Loans And Liabilities", "loans_and_liabilities"),
    ("Insurance Coverage", "insurance_coverage"),
    ("Future Goals", "future_goals"),
    ("Financial Summary", "financial_summary"),
    ("Advisory And Recommendations", "advisory_and_recommendations"),
]



@frappe.whitelist()
def get_client_assessment_status(
    client=None,
    assign_from_date=None,
    assign_to_date=None
):
    client = client or None
    assign_from_date = assign_from_date or None
    assign_to_date = assign_to_date or None

    filters = {}

    # Restrict Financial Assessment Users to clients they created.
    user = frappe.session.user
    roles = frappe.get_roles(user)

    if (
        "Financial Assessment Users" in roles
        and user != "Administrator"
    ):
        filters["owner"] = user

    # Preserve the existing client filter.
    if client:
        filters["name"] = client

    # Preserve the existing date filters.
    if assign_from_date and assign_to_date:
        filters["date_of_assessment"] = [
            "between",
            [assign_from_date, assign_to_date]
        ]
    elif assign_from_date:
        filters["date_of_assessment"] = [
            ">=",
            assign_from_date
        ]
    elif assign_to_date:
        filters["date_of_assessment"] = [
            "<=",
            assign_to_date
        ]

    # Fetch records using Frappe's permission-aware API.
    clients = frappe.get_list(
        "Client Information",
        filters=filters,
        fields=[
            "name",
            "client_full_name_entity_name",
            "assigned_advisor",
            "date_of_assessment"
        ],
        order_by="creation asc"
    )

    dashboard_data = []

    for client_record in clients:

        # Fetch the actual advisor name dynamically.
        advisor_name = None

        if client_record.assigned_advisor:
            advisor_name = frappe.db.get_value(
                "Advisor Master",
                client_record.assigned_advisor,
                "advisor_name"
            )

        # Check permission using the same backend function as the
        # Advisory And Recommendations print button.
        can_print_report = frappe.get_attr(
            "financial_assessment.utils.role_management.can_print_assessment_report"
        )(
            client_name=client_record.name
        )

        row = {
            "name": client_record.name,
            "client": (
                client_record.client_full_name_entity_name or "-"
            ),
            "assigned_advisor": (
                advisor_name
                or client_record.assigned_advisor
                or "-"
            ),
            "date_of_assessment": (
                client_record.date_of_assessment
            ),
            "can_print_report": can_print_report is True,
        }

        # Preserve the existing assessment-status logic.
        for doctype, fieldname in ASSESSMENT_WINDOWS:

            record = frappe.db.get_value(
                doctype,
                {"identifier": client_record.name},
                ["name", "status"],
                as_dict=True
            )

            if not record:
                row[fieldname] = {
                    "status": "-",
                    "docname": None,
                    "doctype": doctype,
                }
            elif record.status == "Draft":
                row[fieldname] = {
                    "status": "Draft",
                    "docname": record.name,
                    "doctype": doctype,
                }
            else:
                row[fieldname] = {
                    "status": "Completed",
                    "docname": record.name,
                    "doctype": doctype,
                }

        dashboard_data.append(row)

    return {
        "rows": dashboard_data,
        "window_order": [
            fieldname
            for _, fieldname in ASSESSMENT_WINDOWS
        ],
    }


@frappe.whitelist()
def send_client_assessment_report_email(client_name):

    if not client_name:
        frappe.throw("Client Information is required.")

    # -----------------------------------------------------
    # 1. Check report permission
    # -----------------------------------------------------

    can_send_report = frappe.get_attr(
        "financial_assessment.utils.role_management.can_print_assessment_report"
    )(
        client_name=client_name
    )

    if can_send_report is not True:
        frappe.throw(
            "You do not have permission to send this assessment report."
        )

    # -----------------------------------------------------
    # 2. Fetch Client Information
    # -----------------------------------------------------

    if not frappe.db.exists("Client Information", client_name):
        frappe.throw("Client Information record does not exist.")

    client = frappe.get_doc(
        "Client Information",
        client_name
    )

    # -----------------------------------------------------
    # 3. Get Client Email Address
    # -----------------------------------------------------

    email_address = client.get("email_address")

    if not email_address:
        frappe.throw(
            "Email address is not available for this client."
        )

    email_address = frappe.utils.validate_email_address(
        email_address
    )

    if not email_address:
        frappe.throw(
            "Please provide a valid email address for this client."
        )

    # -----------------------------------------------------
    # 4. Generate Financial Assessment PDF
    # -----------------------------------------------------

    print_format = "Financial Assessment Report"

    pdf_content = frappe.get_print(
        doctype="Client Information",
        name=client_name,
        print_format=print_format,
        as_pdf=True,
        no_letterhead=0
    )

    if not pdf_content:
        frappe.throw(
            "Unable to generate the Financial Assessment Report PDF."
        )

    # -----------------------------------------------------
    # 5. Prepare Email
    # -----------------------------------------------------

    client_name_display = (
        client.get("client_full_name_entity_name")
        or client_name
    )

    subject = "Financial Assessment Report"

    message = f"""
        <p>Dear {frappe.utils.escape_html(client_name_display)},</p>

        <p>
            Please find attached your Financial Assessment Report
            for your reference.
        </p>

        <p>
            If you have any questions or require further clarification,
            please feel free to contact us.
        </p>

        <p>Regards,<br>
        Financial Assessment Team</p>
    """

    # -----------------------------------------------------
    # 6. Send Email With PDF Attachment
    # -----------------------------------------------------

    frappe.sendmail(
        recipients=[email_address],
        subject=subject,
        message=message,
        attachments=[
            {
                "fname": f"{client_name}_Financial_Assessment_Report.pdf",
                "fcontent": pdf_content
            }
        ],
        reference_doctype="Client Information",
        reference_name=client_name,
        delayed=False
    )

    return {
        "success": True,
        "message": (
            f"Financial Assessment Report has been sent to "
            f"{email_address}."
        )
    }

