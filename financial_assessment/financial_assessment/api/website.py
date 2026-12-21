import frappe
from frappe.core.doctype.navbar_settings.navbar_settings import get_app_logo

def get_context(context):
    # Keep your existing context logic here

    context["logo"] = get_app_logo()

    return context

@frappe.whitelist(allow_guest=True)
def get_client_information_fields():
    """
    Return the permitted field definitions for the public
    Client Information webpage.
    """

    meta = frappe.get_meta("Client Information")

    excluded_fieldtypes = {
        "Section Break",
        "Column Break",
        "Tab Break",
        "HTML",
        "Button",
        "Fold",
        "Heading",
    }

    fields = []

    for df in meta.fields:

        if not df.fieldname:
            continue

        if df.fieldtype in excluded_fieldtypes:
            continue

        if df.hidden:
            continue

        fields.append({
            "fieldname": df.fieldname,
            "label": df.label,
            "fieldtype": df.fieldtype,
            "options": df.options,
            "reqd": df.reqd,
            "read_only": df.read_only,
            "default": df.default,
            "in_list_view": df.in_list_view,
        })

    return fields


def get_doctype_fields(doctype, include_read_only=True):
    """Return displayable fields from a DocType."""

    meta = frappe.get_meta(doctype)

    excluded_fieldtypes = {
        "Section Break",
        "Column Break",
        "Tab Break",
        "HTML",
        "Button",
        "Fold",
        "Heading",
    }

    fields = []

    for df in meta.fields:

        if not df.fieldname:
            continue

        if df.fieldtype in excluded_fieldtypes:
            continue

        if df.hidden:
            continue

        if not include_read_only and df.read_only:
            continue

        # Exclude server-controlled field from public form
        if doctype == "Client Information" and df.fieldname == "current_status":
            continue

        fields.append({
            "fieldname": df.fieldname,
            "label": df.label,
            "fieldtype": df.fieldtype,
            "options": df.options,
            "reqd": df.reqd,
            "read_only": df.read_only,
            "default": df.default,
        })

    return fields


@frappe.whitelist(allow_guest=True)
def get_client_information_form_schema():
    """Return Client Information fields and child table metadata."""

    parent_doctype = "Client Information"

    parent_fields = get_doctype_fields(parent_doctype)

    child_tables = {}

    allowed_child_doctypes = {
        "Family And Dependent Details",
        "Risk Profile and Financial Behaviour",
    }

    for df in frappe.get_meta(parent_doctype).fields:

        if df.fieldtype != "Table":
            continue

        if df.options not in allowed_child_doctypes:
            continue

        child_tables[df.fieldname] = {
            "label": df.label,
            "options": df.options,
            "fields": get_doctype_fields(df.options),
        }

    return {
        "doctype": parent_doctype,
        "fields": parent_fields,
        "child_tables": child_tables,
    }

# ---------------------------------------------------------
# PUBLIC CLIENT INFORMATION SAVE API
# ---------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def save_client_information(data=None):

    import json

    if not data:
        frappe.throw("No form data received.")

    try:
        payload = json.loads(data) if isinstance(data, str) else data
    except (ValueError, TypeError):
        frappe.throw("Invalid form data.")

    if not isinstance(payload, dict):
        frappe.throw("Invalid form data format.")

    # -----------------------------------------
    # Allowed Payload Keys
    # -----------------------------------------

    allowed_payload_keys = {
        "name",
        "parent",
        "family_and_dependent_details",
        "risk_profile_and_financial_behaviour",
    }

    invalid_keys = set(payload.keys()) - allowed_payload_keys

    if invalid_keys:
        frappe.throw(
            "Unexpected data received: "
            + ", ".join(sorted(invalid_keys))
        )

    document_name = payload.get("name")

    # -----------------------------------------
    # Allowed Parent Fields
    # -----------------------------------------

    parent_fields = {
        "client_full_name_entity_name",
        "pan_tan_no",
        "date_of_birth_incorporation",
        "financial_year_of_assessment",
        "assigned_advisor",
        "mobile_number",
        "date_of_assessment",
        "referral_source_channel",
        "client_category",
        "email_address",
        "next_review_date",
        "address",
        "country",
        "city",
        "state",
        "pincode",
    }

    child_fields = {
        "family_and_dependent_details": {
            "member",
            "full_name",
            "relation",
            "age",
            "occupation",
            "annual_income",
            "dependent",
            "health_conditions",
            "remarks",
        },
        "risk_profile_and_financial_behaviour": {
            "question",
            "client_response_answer",
            "advisor_notes",
        },
    }

    link_fields = {
        "financial_year_of_assessment": "Financial Year Master",
        "assigned_advisor": "Advisor Master",
        "country": "Country",
        "state": "Region",
    }

    child_link_fields = {
        "family_and_dependent_details": {
            "member": "Family And Dependent Master",
        },
        "risk_profile_and_financial_behaviour": {
            "question": "Financial Beheviour Question Master",
        },
    }

    parent_data = payload.get("parent", {})

    if not isinstance(parent_data, dict):
        frappe.throw("Invalid Client Information data.")

    unknown_parent_fields = set(parent_data.keys()) - parent_fields

    if unknown_parent_fields:
        frappe.throw(
            "Unexpected Client Information fields received: "
            + ", ".join(sorted(unknown_parent_fields))
        )

    # -----------------------------------------
    # Validate Parent Link Fields
    # -----------------------------------------

    for fieldname, doctype in link_fields.items():

        value = parent_data.get(fieldname)

        if value and not frappe.db.exists(doctype, value):
            frappe.throw(
                f"Invalid {fieldname.replace('_', ' ').title()}: {value}"
            )

    # -----------------------------------------
    # Validate Child Tables
    # -----------------------------------------

    child_data = {}

    for table_field, allowed_fields in child_fields.items():

        rows = payload.get(table_field, [])

        if not isinstance(rows, list):
            frappe.throw(f"Invalid data for {table_field}.")

        if len(rows) > 50:
            frappe.throw("Too many rows submitted.")

        child_data[table_field] = []

        for index, row in enumerate(rows, start=1):

            if not isinstance(row, dict):
                frappe.throw(
                    f"Invalid row {index} in {table_field}."
                )

            invalid_fields = set(row.keys()) - allowed_fields

            if invalid_fields:
                frappe.throw(
                    f"Unexpected fields received in {table_field}: "
                    + ", ".join(sorted(invalid_fields))
                )

            # Skip completely empty rows
            if not any(
                value not in (None, "")
                for value in row.values()
            ):
                continue

            # Validate child Link Fields
            for fieldname, doctype in child_link_fields.get(
                table_field, {}
            ).items():

                value = row.get(fieldname)

                if value and not frappe.db.exists(doctype, value):
                    frappe.throw(
                        f"Invalid {fieldname.replace('_', ' ').title()}: "
                        f"{value}"
                    )

            child_data[table_field].append(row)

    # -----------------------------------------
    # Load Existing Document or Create New
    # -----------------------------------------

    is_new_document = not document_name

    if is_new_document:

        doc = frappe.new_doc("Client Information")

        # Server-controlled initial status
        doc.status = "Draft"

    else:

        if not frappe.db.exists(
            "Client Information",
            document_name
        ):
            frappe.throw(
                "Selected Client Information record does not exist."
            )

        doc = frappe.get_doc(
            "Client Information",
            document_name
        )

    # -----------------------------------------
    # Update Parent Fields
    # -----------------------------------------

    doc.update(parent_data)

    # -----------------------------------------
    # Replace Child Table Rows
    # -----------------------------------------

    for table_field in child_fields:

        doc.set(table_field, [])

        for row in child_data[table_field]:
            doc.append(table_field, row)

    # -----------------------------------------
    # Save Document
    # -----------------------------------------

    if is_new_document:

        doc.insert(ignore_permissions=True)

        message = "Client Information saved successfully."

    else:

        doc.save(ignore_permissions=True)

        message = "Client Information updated successfully."

    # -----------------------------------------
    # Response
    # -----------------------------------------

    return {
        "success": True,
        "name": doc.name,
        "message": message,
    }


@frappe.whitelist(allow_guest=True)
def get_public_master_options():

    master_config = {
        # Client Information
        "Financial Year Master": "financial_year_name",
        "Advisor Master": "advisor_name",
        "Country": "country_name",
        "Region": "state",
        "Family And Dependent Master": "members",
        "Financial Beheviour Question Master": "question",

        # Income & Expenses
        "Annual Income Source Master": "income_source",
        "Annual Expense And Outflow Master": "expense_category",

        # Assets & Investments
        "Assets And Investments Financial Assets Master": "asset_category",
        "Assets And Investments Real Estate Assets Master": "property_type",
        "Assets And Investments Other Assets Master": "other_asset",

        # Loans & Liabilities
        "Loans And Liabilities Loan Type Master": "loan_type",

        # Insurance Coverage
        "Insurance Coverage Insurance Company Master": "insurance_company",
        "Insurance Coverage Insurer Master": "insurer",
        "Insurance Coverage Type of Insurance": "type_of_insurance",

        # Future Goals
        "Future Goals Financial Goal Master": "financial_goal",
        "Future Goals Plan Or Topic": "plan_topic",
    }

    result = {}

    for doctype, display_field in master_config.items():

        records = frappe.get_all(
            doctype,
            fields=["name", display_field],
            order_by=f"{display_field} asc",
            limit_page_length=500,
        )

        result[doctype] = [
            {
                "value": record.name,
                "label": record.get(display_field) or record.name,
            }
            for record in records
        ]

    return result



@frappe.whitelist(allow_guest=True)
def get_income_and_expenses_form_schema():

    parent_doctype = "Income And Expenses"

    # Only show the Client Information field in the parent section.
    parent_fields = []

    identifier_field = frappe.get_meta(parent_doctype).get_field("identifier")

    if identifier_field:
        parent_fields.append({
            "fieldname": identifier_field.fieldname,
            "label": identifier_field.label,
            "fieldtype": identifier_field.fieldtype,
            "options": identifier_field.options,
            "reqd": 1,
            "read_only": identifier_field.read_only,
            "default": identifier_field.default,
        })

    # Only these two child tables should appear.
    allowed_child_tables = {
        "annual_income_source_child": "Annual Income Source",
        "annual_expense_and_outflow": "Annual Expense And Outflow",
    }

    child_tables = {}

    for table_fieldname, child_doctype in allowed_child_tables.items():

        table_df = frappe.get_meta(parent_doctype).get_field(
            table_fieldname
        )

        if not table_df or table_df.fieldtype != "Table":
            continue

        if table_df.options != child_doctype:
            continue

        child_tables[table_fieldname] = {
            "label": table_df.label,
            "options": child_doctype,
            "fields": get_doctype_fields(child_doctype),
        }

    return {
        "doctype": parent_doctype,
        "fields": parent_fields,
        "child_tables": child_tables,
    }


# ============================================================
# COMMON CREATE / UPDATE HELPERS
# ============================================================

def _get_or_create_public_assessment_doc(doctype, identifier):
    """
    Fetch the existing assessment document using Client Information
    identifier. Create a new document if no record exists.
    """

    existing_records = frappe.get_all(
        doctype,
        filters={
            "identifier": identifier
        },
        pluck="name",
        limit_page_length=2,
    )

    # Avoid accidentally updating an arbitrary record if duplicate
    # assessment documents already exist for the same identifier.
    if len(existing_records) > 1:
        frappe.throw(
            f"Multiple {doctype} records already exist for this "
            "Client Information. Please resolve the duplicate records first."
        )

    if existing_records:
        doc = frappe.get_doc(
            doctype,
            existing_records[0]
        )

        return doc, False

    doc = frappe.new_doc(doctype)
    doc.identifier = identifier

    return doc, True


def _save_public_assessment_doc(
    doc,
    is_new,
    doctype_label
):
    """
    Insert a new assessment document or update an existing one.
    """

    if is_new:
        doc.insert(ignore_permissions=True)

        message = f"{doctype_label} saved successfully."

    else:
        doc.save(ignore_permissions=True)

        message = f"{doctype_label} updated successfully."

    return {
        "success": True,
        "name": doc.name,
        "message": message,
    } 

@frappe.whitelist(allow_guest=True)
def get_saved_income_and_expenses(identifier=None):

    if not identifier:
        frappe.throw("Client Information identifier is required.")

    # Verify Client Information exists.
    if not frappe.db.exists("Client Information", identifier):
        return {
            "exists": False,
            "data": None
        }

    # Find the Income And Expenses document.
    existing_records = frappe.get_all(
        "Income And Expenses",
        filters={
            "identifier": identifier
        },
        pluck="name",
        limit_page_length=2
    )

    # Prevent ambiguous retrieval if duplicates exist.
    if len(existing_records) > 1:
        frappe.throw(
            "Multiple Income And Expenses records exist "
            "for this Client Information."
        )

    if not existing_records:
        return {
            "exists": False,
            "data": None
        }

    doc = frappe.get_doc(
        "Income And Expenses",
        existing_records[0]
    )

    return {
        "exists": True,
        "data": doc.as_dict()
    }       


@frappe.whitelist(allow_guest=True)
def save_income_and_expenses(data=None):

    import json

    if not data:
        frappe.throw("No form data received.")

    try:
        payload = json.loads(data) if isinstance(data, str) else data
    except (ValueError, TypeError):
        frappe.throw("Invalid form data.")

    if not isinstance(payload, dict):
        frappe.throw("Invalid form data format.")

    # -----------------------------------------
    # Allowed payload keys
    # -----------------------------------------

    allowed_payload_keys = {
        "parent",
        "annual_income_source_child",
        "annual_expense_and_outflow",
    }

    invalid_keys = set(payload.keys()) - allowed_payload_keys

    if invalid_keys:
        frappe.throw(
            "Invalid fields received: "
            + ", ".join(sorted(invalid_keys))
        )

    parent_data = payload.get("parent") or {}
    income_rows = payload.get("annual_income_source_child") or []
    expense_rows = payload.get("annual_expense_and_outflow") or []

    if not isinstance(parent_data, dict):
        frappe.throw("Invalid parent data.")

    if not isinstance(income_rows, list):
        frappe.throw("Invalid annual income data.")

    if not isinstance(expense_rows, list):
        frappe.throw("Invalid annual expense data.")

    # -----------------------------------------
    # Validate Parent Fields
    # -----------------------------------------

    allowed_parent_fields = {
        "identifier",
    }

    invalid_parent_fields = (
        set(parent_data.keys()) - allowed_parent_fields
    )

    if invalid_parent_fields:
        frappe.throw(
            "Invalid parent fields: "
            + ", ".join(sorted(invalid_parent_fields))
        )

    identifier = parent_data.get("identifier")

    if not identifier:
        frappe.throw("Please select Client Information.")

    if not frappe.db.exists("Client Information", identifier):
        frappe.throw("Selected Client Information record does not exist.")

    # -----------------------------------------
    # Validate Child Rows
    # -----------------------------------------

    allowed_income_fields = {
        "income_source",
        "monthly_income",
        "income_remark",
    }

    allowed_expense_fields = {
        "expense_category",
        "monthly_expense",
        "expense_remark",
    }

    def validate_monthly_amount(value, field_label):

        if value is None or value == "":
            frappe.throw(f"Please enter {field_label}.")

        if isinstance(value, bool):
            frappe.throw(f"Invalid value for {field_label}.")

        try:
            amount = int(value)
        except (ValueError, TypeError):
            frappe.throw(f"Please enter a valid {field_label}.")

        if amount < 0:
            frappe.throw(f"{field_label} cannot be negative.")

        if str(value).strip() != str(amount):
            frappe.throw(f"Please enter a whole number for {field_label}.")

        return amount

    def validate_rows(rows, allowed_fields, link_field,
                      link_doctype, amount_field, amount_label):

        if len(rows) > 50:
            frappe.throw("Maximum 50 rows are allowed in each table.")

        validated_rows = []

        for index, row in enumerate(rows, start=1):

            if not isinstance(row, dict):
                frappe.throw(f"Invalid data in row {index}.")

            invalid_fields = set(row.keys()) - allowed_fields

            if invalid_fields:
                frappe.throw(
                    f"Invalid fields in row {index}: "
                    + ", ".join(sorted(invalid_fields))
                )

            # Skip completely empty rows.
            if not any(
                value not in (None, "")
                for value in row.values()
            ):
                continue

            link_value = row.get(link_field)

            if not link_value:
                frappe.throw(
                    f"Please select {link_field.replace('_', ' ')} "
                    f"in row {index}."
                )

            if not frappe.db.exists(link_doctype, link_value):
                frappe.throw(
                    f"Invalid {link_field.replace('_', ' ')} "
                    f"in row {index}."
                )

            amount = validate_monthly_amount(
                row.get(amount_field),
                amount_label
            )

            validated_rows.append({
                link_field: link_value,
                amount_field: amount,
                "income_remark" if amount_field == "monthly_income"
                else "expense_remark": (
                    row.get(
                        "income_remark"
                        if amount_field == "monthly_income"
                        else "expense_remark"
                    ) or ""
                ),
            })

        return validated_rows

    # -----------------------------------------
    # Validate Income Table
    # -----------------------------------------

    validated_income_rows = validate_rows(
        income_rows,
        allowed_income_fields,
        "income_source",
        "Annual Income Source Master",
        "monthly_income",
        "Monthly Income"
    )

    # -----------------------------------------
    # Validate Expense Table
    # -----------------------------------------

    validated_expense_rows = validate_rows(
        expense_rows,
        allowed_expense_fields,
        "expense_category",
        "Annual Expense And Outflow Master",
        "monthly_expense",
        "Monthly Expense"
    )

        # -----------------------------------------
    # Create or Update Income And Expenses
    # -----------------------------------------

    doc, is_new = _get_or_create_public_assessment_doc(
        "Income And Expenses",
        identifier
    )

    # Replace existing child table rows.
    doc.set("annual_income_source_child", [])
    doc.set("annual_expense_and_outflow", [])

    # Add validated income rows.
    for row in validated_income_rows:
        doc.append(
            "annual_income_source_child",
            row
        )

    # Add validated expense rows.
    for row in validated_expense_rows:
        doc.append(
            "annual_expense_and_outflow",
            row
        )

    # Existing controller handles calculations and status updates.
    return _save_public_assessment_doc(
        doc,
        is_new,
        "Income & Expenses"
    )

    # # Existing controller calculates all values
    # # and updates the document status during insert.
    # doc.insert(ignore_permissions=True)

    # return {
    #     "success": True,
    #     "name": doc.name,
    #     "message": "Income & Expenses saved successfully."
    # }


@frappe.whitelist(allow_guest=True)
def get_saved_assets_and_investments(identifier=None):

    if not identifier:
        frappe.throw("Client Information identifier is required.")

    # Apply the same public record-access validation
    # used by your existing public assessment APIs.

    if not frappe.db.exists("Client Information", identifier):
        return {
            "exists": False,
            "data": None
        }

    existing_records = frappe.get_all(
        "Assets And Investments",
        filters={"identifier": identifier},
        pluck="name",
        limit_page_length=2
    )

    if len(existing_records) > 1:
        frappe.throw(
            "Multiple Assets & Investments records found."
        )

    if not existing_records:
        return {
            "exists": False,
            "data": None
        }

    doc = frappe.get_doc(
        "Assets And Investments",
        existing_records[0]
    )

    return {
        "exists": True,
        "data": doc.as_dict()
    }


@frappe.whitelist(allow_guest=True)
def get_assets_and_investments_form_schema():

    parent_doctype = "Assets And Investments"

    # Only show Client Information in the parent section.
    parent_fields = []

    identifier_field = frappe.get_meta(
        parent_doctype
    ).get_field("identifier")

    if identifier_field:
        parent_fields.append({
            "fieldname": identifier_field.fieldname,
            "label": identifier_field.label,
            "fieldtype": identifier_field.fieldtype,
            "options": identifier_field.options,
            "reqd": 1,
            "read_only": identifier_field.read_only,
            "default": identifier_field.default,
        })

    # Only these four child tables should appear.
    allowed_child_tables = {
        "assets_and_investments_financial_assets":
            "Assets And Investments Financial Assets",

        "assets_and_investments_real_estate_assets":
            "Assets And Investments Real Estate Assets",

        "assets_and_investments_business_assets":
            "Assets and Investments Business Assets",

        "assets_and_investments_other_assets":
            "Assets And Investments Other Assets",
    }

    child_tables = {}

    for table_fieldname, child_doctype in allowed_child_tables.items():

        table_df = frappe.get_meta(
            parent_doctype
        ).get_field(table_fieldname)

        if not table_df or table_df.fieldtype != "Table":
            continue

        if table_df.options != child_doctype:
            continue

        child_tables[table_fieldname] = {
            "label": table_df.label,
            "options": child_doctype,
            "fields": get_doctype_fields(child_doctype),
        }

    return {
        "doctype": parent_doctype,
        "fields": parent_fields,
        "child_tables": child_tables,
    }


# ============================================================
# LOANS & LIABILITIES FORM SCHEMA
# ============================================================

@frappe.whitelist(allow_guest=True)
def get_loans_and_liabilities_form_schema():

    parent_doctype = "Loans And Liabilities"

    child_tables = {
        "loans_and_liabilities_comprehensive_loan_schedule_child":
            "Loans And Liabilities Comprehensive Loan Schedule Child",
    }

    parent_fields = get_doctype_fields(
        parent_doctype,
        include_read_only=False
    )

    # Only Client Information is displayed in the parent form.
    parent_fields = [
        field for field in parent_fields
        if field["fieldname"] == "identifier"
    ]

    child_fields = {}

    for table_fieldname, child_doctype in child_tables.items():
        child_fields[table_fieldname] = get_doctype_fields(
            child_doctype,
            include_read_only=False
        )

    return {
        "parent_doctype": parent_doctype,
        "fields": parent_fields,
        "child_tables": child_fields,
    }


# ============================================================
# INSURANCE COVERAGE FORM SCHEMA
# ============================================================

@frappe.whitelist(allow_guest=True)
def get_insurance_coverage_form_schema():

    parent_doctype = "Insurance Coverage"

    child_tables = {
        "insurance_coverage_life_insurance_policies":
            "Insurance Coverage Life Insurance Policies",

        "insurance_coverage_health_insurance_policies":
            "Insurance Coverage Health Insurance Policies",

        "insurance_coverage_general_and_other_insurance":
            "Insurance Coverage General And Other Insurance",
    }

    parent_fields = get_doctype_fields(
        parent_doctype,
        include_read_only=False
    )

    # Only Client Information is displayed in the parent form.
    parent_fields = [
        field for field in parent_fields
        if field["fieldname"] == "identifier"
    ]

    child_fields = {}

    for table_fieldname, child_doctype in child_tables.items():
        child_fields[table_fieldname] = get_doctype_fields(
            child_doctype,
            include_read_only=False
        )

    return {
        "parent_doctype": parent_doctype,
        "fields": parent_fields,
        "child_tables": child_fields,
    }


# ============================================================
# FUTURE GOALS FORM SCHEMA
# ============================================================

@frappe.whitelist(allow_guest=True)
def get_future_goals_form_schema():

    parent_doctype = "Future Goals"

    child_tables = {
        "future_goal_based_financial_planning_matrix_child":
            "Future Goal Based Financial Planning Matrix Child",

        "future_goals_additional_plans_and_intentions_child":
            "Future Goals Additional Plans And Intentions Child",
    }

    parent_fields = get_doctype_fields(
        parent_doctype,
        include_read_only=False
    )

    # Only Client Information is displayed in the parent form.
    parent_fields = [
        field for field in parent_fields
        if field["fieldname"] == "identifier"
    ]

    child_fields = {}

    for table_fieldname, child_doctype in child_tables.items():
        child_fields[table_fieldname] = get_doctype_fields(
            child_doctype,
            include_read_only=False
        )

    return {
        "parent_doctype": parent_doctype,
        "fields": parent_fields,
        "child_tables": child_fields,
    }



@frappe.whitelist(allow_guest=True)
def save_assets_and_investments(data=None):

    import json
    from decimal import Decimal, InvalidOperation
    from frappe.utils import getdate

    if not data:
        frappe.throw("No form data received.")

    try:
        payload = json.loads(data) if isinstance(data, str) else data
    except (ValueError, TypeError):
        frappe.throw("Invalid form data.")

    if not isinstance(payload, dict):
        frappe.throw("Invalid form data format.")

    # -----------------------------------------
    # Allowed Payload Keys
    # -----------------------------------------

    allowed_payload_keys = {
        "parent",
        "assets_and_investments_financial_assets",
        "assets_and_investments_real_estate_assets",
        "assets_and_investments_business_assets",
        "assets_and_investments_other_assets",
    }

    invalid_keys = set(payload.keys()) - allowed_payload_keys

    if invalid_keys:
        frappe.throw(
            "Invalid fields received: "
            + ", ".join(sorted(invalid_keys))
        )

    parent_data = payload.get("parent") or {}

    financial_rows = (
        payload.get("assets_and_investments_financial_assets") or []
    )

    real_estate_rows = (
        payload.get("assets_and_investments_real_estate_assets") or []
    )

    business_rows = (
        payload.get("assets_and_investments_business_assets") or []
    )

    other_rows = (
        payload.get("assets_and_investments_other_assets") or []
    )

    if not isinstance(parent_data, dict):
        frappe.throw("Invalid parent data.")

    if not isinstance(financial_rows, list):
        frappe.throw("Invalid financial assets data.")

    if not isinstance(real_estate_rows, list):
        frappe.throw("Invalid real estate assets data.")

    if not isinstance(business_rows, list):
        frappe.throw("Invalid business assets data.")

    if not isinstance(other_rows, list):
        frappe.throw("Invalid other assets data.")

    # -----------------------------------------
    # Validate Parent Fields
    # -----------------------------------------

    allowed_parent_fields = {
        "identifier",
    }

    invalid_parent_fields = (
        set(parent_data.keys()) - allowed_parent_fields
    )

    if invalid_parent_fields:
        frappe.throw(
            "Invalid parent fields: "
            + ", ".join(sorted(invalid_parent_fields))
        )

    identifier = parent_data.get("identifier")

    if not identifier:
        frappe.throw("Please select Client Information.")

    if not frappe.db.exists("Client Information", identifier):
        frappe.throw(
            "Selected Client Information record does not exist."
        )

    # -----------------------------------------
    # Validation Helpers
    # -----------------------------------------

    def validate_amount(value, field_label):

        if value is None or value == "":
            frappe.throw(f"Please enter {field_label}.")

        if isinstance(value, bool):
            frappe.throw(f"Invalid value for {field_label}.")

        try:
            amount = Decimal(str(value).strip())
        except (InvalidOperation, ValueError, TypeError):
            frappe.throw(f"Please enter a valid {field_label}.")

        if not amount.is_finite() or amount < 0:
            frappe.throw(
                f"{field_label} must be a non-negative number."
            )

        if amount != amount.to_integral_value():
            frappe.throw(
                f"Please enter a whole number for {field_label}."
            )

        return int(amount)

    def validate_optional_amount(value, field_label):

        if value is None or value == "":
            return None

        return validate_amount(value, field_label)

    def validate_percentage(value, field_label, required=False):

        if value is None or value == "":
            if required:
                frappe.throw(f"Please enter {field_label}.")
            return None

        if isinstance(value, bool):
            frappe.throw(f"Invalid value for {field_label}.")

        try:
            percentage = Decimal(str(value).strip())
        except (InvalidOperation, ValueError, TypeError):
            frappe.throw(
                f"Please enter a valid {field_label}."
            )

        if not percentage.is_finite() or not (
            Decimal("0") <= percentage <= Decimal("100")
        ):
            frappe.throw(
                f"{field_label} must be between 0 and 100."
            )

        return float(percentage)

    def validate_date(value, field_label):

        if value is None or value == "":
            return None

        try:
            return getdate(value)
        except (ValueError, TypeError):
            frappe.throw(
                f"Please enter a valid {field_label}."
            )

    def validate_link(value, doctype, field_label, row_number):

        if not value:
            return None

        if not frappe.db.exists(doctype, value):
            frappe.throw(
                f"Invalid {field_label} in row {row_number}."
            )

        return value

    # -----------------------------------------
    # Generic Child Row Validation
    # -----------------------------------------

    def validate_rows(
        rows,
        allowed_fields,
        required_amount_fields,
        optional_amount_fields=None,
        percentage_fields=None,
        required_percentage_fields=None,
        link_fields=None,
        date_fields=None,
    ):

        optional_amount_fields = optional_amount_fields or {}
        percentage_fields = percentage_fields or {}
        required_percentage_fields = required_percentage_fields or {}
        link_fields = link_fields or {}
        date_fields = date_fields or {}

        if len(rows) > 50:
            frappe.throw(
                "Maximum 50 rows are allowed in each table."
            )

        validated_rows = []

        for index, row in enumerate(rows, start=1):

            if not isinstance(row, dict):
                frappe.throw(f"Invalid data in row {index}.")

            invalid_fields = set(row.keys()) - allowed_fields

            if invalid_fields:
                frappe.throw(
                    f"Invalid fields in row {index}: "
                    + ", ".join(sorted(invalid_fields))
                )

            # Skip completely empty rows.
            if not any(
                value not in (None, "")
                for value in row.values()
            ):
                continue

            validated_row = {}

            # Required numeric fields.
            for fieldname, field_label in required_amount_fields.items():

                validated_row[fieldname] = validate_amount(
                    row.get(fieldname),
                    field_label
                )

            # Optional numeric fields.
            for fieldname, field_label in optional_amount_fields.items():

                value = validate_optional_amount(
                    row.get(fieldname),
                    field_label
                )

                if value is not None:
                    validated_row[fieldname] = value

            # Optional percentage fields.
            for fieldname, field_label in percentage_fields.items():

                value = validate_percentage(
                    row.get(fieldname),
                    field_label
                )

                if value is not None:
                    validated_row[fieldname] = value

            # Required percentage fields.
            for fieldname, field_label in required_percentage_fields.items():

                validated_row[fieldname] = validate_percentage(
                    row.get(fieldname),
                    field_label,
                    required=True
                )

            # Link fields.
            for fieldname, doctype in link_fields.items():

                value = validate_link(
                    row.get(fieldname),
                    doctype,
                    fieldname.replace("_", " "),
                    index
                )

                if value:
                    validated_row[fieldname] = value

            # Date fields.
            for fieldname, field_label in date_fields.items():

                value = validate_date(
                    row.get(fieldname),
                    field_label
                )

                if value:
                    validated_row[fieldname] = value

            # Remaining permitted text fields.
            for fieldname in allowed_fields:

                if fieldname in validated_row:
                    continue

                if (
                    fieldname in required_amount_fields
                    or fieldname in optional_amount_fields
                    or fieldname in percentage_fields
                    or fieldname in required_percentage_fields
                    or fieldname in link_fields
                    or fieldname in date_fields
                ):
                    continue

                value = row.get(fieldname)

                if value is not None:
                    validated_row[fieldname] = value

            validated_rows.append(validated_row)

        return validated_rows

    # -----------------------------------------
    # Financial Assets
    # -----------------------------------------

    validated_financial_rows = validate_rows(

        financial_rows,

        allowed_fields={
            "asset_category",
            "institution_scheme_bank",
            "invested_value",
            "current_market_value",
            "return_rate",
            "maturity_review_date",
            "liquidity",
            "nomination",
            "remark",
        },

        required_amount_fields={
            "invested_value": "Invested Value",
            "current_market_value": "Current Market Value",
        },

        percentage_fields={
            "return_rate": "Return Rate",
        },

        link_fields={
            "asset_category":
                "Assets And Investments Financial Assets Master",
        },

        date_fields={
            "maturity_review_date": "Maturity / Review Date",
        },
    )

    # -----------------------------------------
    # Real Estate Assets
    # -----------------------------------------

    validated_real_estate_rows = validate_rows(

        real_estate_rows,

        allowed_fields={
            "property_type",
            "location_address",
            "ownership_percentage",
            "purchase_value",
            "current_market_value",
            "annual_rental_income",
            "loan_outstanding",
            "property_status",
            "remark",
        },

        required_amount_fields={
            "purchase_value": "Purchase Value",
            "current_market_value": "Current Market Value",
            "annual_rental_income": "Annual Rental Income",
        },

        optional_amount_fields={
            "loan_outstanding": "Loan Outstanding",
        },

        required_percentage_fields={
            "ownership_percentage": "Ownership Percentage",
        },

        link_fields={
            "property_type":
                "Assets And Investments Real Estate Assets Master",
        },
    )

    # -----------------------------------------
    # Business Assets
    # -----------------------------------------

    validated_business_rows = validate_rows(

    business_rows,

    allowed_fields={
        "entity_business_name",
        "nature_of_interest",
        "ownership_percentage",
        "book_value_of_capital",
        "estimated_market_value",
        "annual_drawings_dividend",
        "succession_plan",
        "remark",
    },

    required_amount_fields={
        "book_value_of_capital": "Book Value of Capital",
        "estimated_market_value": "Estimated Market Value",
        "annual_drawings_dividend": "Annual Drawings / Dividend",
    },

    percentage_fields={
        "ownership_percentage": "Ownership Percentage",
    },
)

    # -----------------------------------------
    # Other Assets
    # -----------------------------------------

    validated_other_rows = validate_rows(

        other_rows,

        allowed_fields={
            "other_asset",
            "description_details",
            "estimated_current_value",
            "remark",
        },

        required_amount_fields={
            "estimated_current_value": "Estimated Current Value",
        },

        link_fields={
            "other_asset":
                "Assets And Investments Other Assets Master",
        },
    )

        # -----------------------------------------
    # Create or Update Assets And Investments
    # -----------------------------------------

    doc, is_new = _get_or_create_public_assessment_doc(
        "Assets And Investments",
        identifier
    )

    # Replace existing child table rows.
    doc.set(
        "assets_and_investments_financial_assets",
        []
    )

    doc.set(
        "assets_and_investments_real_estate_assets",
        []
    )

    doc.set(
        "assets_and_investments_business_assets",
        []
    )

    doc.set(
        "assets_and_investments_other_assets",
        []
    )

    # Financial Assets
    for row in validated_financial_rows:
        doc.append(
            "assets_and_investments_financial_assets",
            row
        )

    # Real Estate Assets
    for row in validated_real_estate_rows:
        doc.append(
            "assets_and_investments_real_estate_assets",
            row
        )

    # Business Assets
    for row in validated_business_rows:
        doc.append(
            "assets_and_investments_business_assets",
            row
        )

    # Other Assets
    for row in validated_other_rows:
        doc.append(
            "assets_and_investments_other_assets",
            row
        )

    # Existing controller handles:
    # - Duplicate identifier validation
    # - Asset value calculations
    # - Gross total assets
    # - Document status
    # - Client Information status update

    return _save_public_assessment_doc(
        doc,
        is_new,
        "Assets & Investments"
    )

    # doc.insert(ignore_permissions=True)

    # return {
    #     "success": True,
    #     "name": doc.name,
    #     "message": "Assets And Investments saved successfully."
    # }



def _validate_public_assessment_rows(
    rows,
    allowed_fields,
    required_fields=None,
    amount_fields=None,
    integer_fields=None,
    percentage_fields=None,
    link_fields=None,
    date_fields=None,
):
    """Validate child rows submitted through public assessment forms."""

    import frappe
    from decimal import Decimal, InvalidOperation
    from frappe.utils import getdate

    required_fields = required_fields or {}
    amount_fields = amount_fields or {}
    integer_fields = integer_fields or {}
    percentage_fields = percentage_fields or {}
    link_fields = link_fields or {}
    date_fields = date_fields or {}

    if not isinstance(rows, list):
        frappe.throw("Invalid child table data.")

    if len(rows) > 50:
        frappe.throw("Maximum 50 rows are allowed in each table.")

    validated_rows = []

    def validate_number(value, label, whole_number=False, percentage=False):

        if value is None or value == "":
            frappe.throw(f"Please enter {label}.")

        if isinstance(value, bool):
            frappe.throw(f"Invalid value for {label}.")

        try:
            number = Decimal(str(value).strip())
        except (InvalidOperation, ValueError, TypeError):
            frappe.throw(f"Please enter a valid {label}.")

        if not number.is_finite() or number < 0:
            frappe.throw(f"{label} must be a non-negative number.")

        if whole_number and number != number.to_integral_value():
            frappe.throw(f"Please enter a whole number for {label}.")

        if percentage and number > 100:
            frappe.throw(f"{label} must be between 0 and 100.")

        return int(number) if whole_number else float(number)

    for index, row in enumerate(rows, start=1):

        if not isinstance(row, dict):
            frappe.throw(f"Invalid data in row {index}.")

        invalid_fields = set(row.keys()) - allowed_fields

        if invalid_fields:
            frappe.throw(
                f"Invalid fields in row {index}: "
                + ", ".join(sorted(invalid_fields))
            )

        # Skip completely empty rows.
        if not any(value not in (None, "") for value in row.values()):
            continue

        validated_row = {}

        # Required fields.
        for fieldname, label in required_fields.items():
            if row.get(fieldname) in (None, ""):
                frappe.throw(
                    f"Please enter {label} in row {index}."
                )

        # Amount fields: non-negative whole numbers.
        for fieldname, label in amount_fields.items():

            value = row.get(fieldname)

            if value in (None, ""):
                if fieldname in required_fields:
                    frappe.throw(
                        f"Please enter {label} in row {index}."
                    )
                continue

            validated_row[fieldname] = validate_number(
                value, label, whole_number=True
            )

        # Integer fields.
        for fieldname, label in integer_fields.items():

            value = row.get(fieldname)

            if value in (None, ""):
                if fieldname in required_fields:
                    frappe.throw(
                        f"Please enter {label} in row {index}."
                    )
                continue

            validated_row[fieldname] = validate_number(
                value, label, whole_number=True
            )

        # Percentage fields.
        for fieldname, label in percentage_fields.items():

            value = row.get(fieldname)

            if value in (None, ""):
                if fieldname in required_fields:
                    frappe.throw(
                        f"Please enter {label} in row {index}."
                    )
                continue

            validated_row[fieldname] = validate_number(
                value, label, percentage=True
            )

        # Link fields.
        for fieldname, linked_doctype in link_fields.items():

            value = row.get(fieldname)

            if value in (None, ""):
                if fieldname in required_fields:
                    frappe.throw(
                        f"Please enter {fieldname.replace('_', ' ')} "
                        f"in row {index}."
                    )
                continue

            if not frappe.db.exists(linked_doctype, value):
                frappe.throw(
                    f"Invalid {fieldname.replace('_', ' ')} "
                    f"in row {index}."
                )

            validated_row[fieldname] = value

        # Date fields.
        for fieldname, label in date_fields.items():

            value = row.get(fieldname)

            if value in (None, ""):
                if fieldname in required_fields:
                    frappe.throw(
                        f"Please enter {label} in row {index}."
                    )
                continue

            try:
                validated_row[fieldname] = getdate(value)
            except (ValueError, TypeError):
                frappe.throw(
                    f"Please enter a valid {label} in row {index}."
                )

        # Remaining permitted fields (text, Select, etc.).
        handled_fields = (
            set(amount_fields)
            | set(integer_fields)
            | set(percentage_fields)
            | set(link_fields)
            | set(date_fields)
        )

        for fieldname in allowed_fields - handled_fields:

            value = row.get(fieldname)

            if value is not None:
                validated_row[fieldname] = value

        validated_rows.append(validated_row)

    return validated_rows


def _get_saved_public_assessment_doc(doctype, identifier):

    if not identifier:
        frappe.throw("Client Information identifier is required.")

    if not frappe.db.exists("Client Information", identifier):
        return None

    # IMPORTANT:
    # Apply your existing public record-access / ownership
    # validation here before returning financial information.

    records = frappe.get_all(
        doctype,
        filters={"identifier": identifier},
        pluck="name",
        limit_page_length=2
    )

    if len(records) > 1:
        frappe.throw(
            "Multiple " + doctype + " records found for this Client Information."
        )

    if not records:
        return None

    return frappe.get_doc(doctype, records[0])

@frappe.whitelist(allow_guest=True)
def get_saved_loans_and_liabilities(identifier=None):

    doc = _get_saved_public_assessment_doc(
        "Loans And Liabilities",
        identifier
    )

    if not doc:
        return {
            "exists": False,
            "data": None
        }

    return {
        "exists": True,
        "data": doc.as_dict()
    }

@frappe.whitelist(allow_guest=True)
def get_saved_insurance_coverage(identifier=None):

    doc = _get_saved_public_assessment_doc(
        "Insurance Coverage",
        identifier
    )

    if not doc:
        return {
            "exists": False,
            "data": None
        }

    return {
        "exists": True,
        "data": doc.as_dict()
    }

@frappe.whitelist(allow_guest=True)
def get_saved_future_goals(identifier=None):

    doc = _get_saved_public_assessment_doc(
        "Future Goals",
        identifier
    )

    if not doc:
        return {
            "exists": False,
            "data": None
        }

    return {
        "exists": True,
        "data": doc.as_dict()
    }



@frappe.whitelist(allow_guest=True)
def save_loans_and_liabilities(data=None):

    import json
    import frappe

    if not data:
        frappe.throw("No form data received.")

    try:
        payload = json.loads(data) if isinstance(data, str) else data
    except (ValueError, TypeError):
        frappe.throw("Invalid form data.")

    if not isinstance(payload, dict):
        frappe.throw("Invalid form data format.")

    allowed_payload_keys = {
        "parent",
        "loans_and_liabilities_comprehensive_loan_schedule_child",
    }

    invalid_keys = set(payload) - allowed_payload_keys

    if invalid_keys:
        frappe.throw(
            "Invalid fields received: " + ", ".join(sorted(invalid_keys))
        )

    parent_data = payload.get("parent") or {}

    rows = payload.get(
        "loans_and_liabilities_comprehensive_loan_schedule_child"
    ) or []

    if not isinstance(parent_data, dict):
        frappe.throw("Invalid parent data.")

    invalid_parent_fields = set(parent_data) - {"identifier"}

    if invalid_parent_fields:
        frappe.throw(
            "Invalid parent fields: "
            + ", ".join(sorted(invalid_parent_fields))
        )

    identifier = parent_data.get("identifier")

    if not identifier:
        frappe.throw("Please select Client Information.")

    if not frappe.db.exists("Client Information", identifier):
        frappe.throw("Selected Client Information record does not exist.")

    validated_rows = _validate_public_assessment_rows(
        rows=rows,

        allowed_fields={
            "loan_type",
            "lender_bank",
            "purpose_asset_financed",
            "original_loan_amount",
            "outstanding_principal",
            "monthly_emi",
            "interest_rate",
            "remaining_tenure_months",
            "loan_start_date",
            "security_collateral",
            "prepayment_penalty",
            "remark",
        },

        required_fields={
            "original_loan_amount": "Original Loan Amount",
            "outstanding_principal": "Outstanding Principal",
            "monthly_emi": "Monthly EMI",
            "interest_rate": "Interest Rate",
        },

        amount_fields={
            "original_loan_amount": "Original Loan Amount",
            "outstanding_principal": "Outstanding Principal",
            "monthly_emi": "Monthly EMI",
        },

        integer_fields={
            "remaining_tenure_months": "Remaining Tenure",
        },

        percentage_fields={
            "interest_rate": "Interest Rate",
        },

        link_fields={
            "loan_type": "Loans And Liabilities Loan Type Master",
        },

        date_fields={
            "loan_start_date": "Loan Start Date",
        },
    )

        # -----------------------------------------
    # Create or Update Loans And Liabilities
    # -----------------------------------------

    doc, is_new = _get_or_create_public_assessment_doc(
        "Loans And Liabilities",
        identifier
    )

    # Replace existing child table rows.
    doc.set(
        "loans_and_liabilities_comprehensive_loan_schedule_child",
        []
    )

    for row in validated_rows:
        doc.append(
            "loans_and_liabilities_comprehensive_loan_schedule_child",
            row
        )

    return _save_public_assessment_doc(
        doc,
        is_new,
        "Loans & Liabilities"
    )



@frappe.whitelist(allow_guest=True)
def save_insurance_coverage(data=None):

    import json
    import frappe

    if not data:
        frappe.throw("No form data received.")

    try:
        payload = json.loads(data) if isinstance(data, str) else data
    except (ValueError, TypeError):
        frappe.throw("Invalid form data.")

    if not isinstance(payload, dict):
        frappe.throw("Invalid form data format.")

    allowed_payload_keys = {
        "parent",
        "insurance_coverage_life_insurance_policies",
        "insurance_coverage_health_insurance_policies",
        "insurance_coverage_general_and_other_insurance",
    }

    invalid_keys = set(payload) - allowed_payload_keys

    if invalid_keys:
        frappe.throw(
            "Invalid fields received: " + ", ".join(sorted(invalid_keys))
        )

    parent_data = payload.get("parent") or {}

    life_rows = payload.get(
        "insurance_coverage_life_insurance_policies"
    ) or []

    health_rows = payload.get(
        "insurance_coverage_health_insurance_policies"
    ) or []

    other_rows = payload.get(
        "insurance_coverage_general_and_other_insurance"
    ) or []

    if not isinstance(parent_data, dict):
        frappe.throw("Invalid parent data.")

    invalid_parent_fields = set(parent_data) - {"identifier"}

    if invalid_parent_fields:
        frappe.throw(
            "Invalid parent fields: "
            + ", ".join(sorted(invalid_parent_fields))
        )

    identifier = parent_data.get("identifier")

    if not identifier:
        frappe.throw("Please select Client Information.")

    if not frappe.db.exists("Client Information", identifier):
        frappe.throw("Selected Client Information record does not exist.")

    # Life Insurance Policies
    validated_life_rows = _validate_public_assessment_rows(
        rows=life_rows,

        allowed_fields={
            "insurance_company",
            "policy_name_number",
            "policy_type",
            "sum_assured",
            "annual_premium",
            "policy_term_years",
            "ppt_years",
            "start_date",
            "maturity_date",
            "nominee_name",
            "status",
        },

        required_fields={
            "sum_assured": "Sum Assured",
            "annual_premium": "Annual Premium",
        },

        amount_fields={
            "sum_assured": "Sum Assured",
            "annual_premium": "Annual Premium",
        },

        integer_fields={
            "policy_term_years": "Policy Term",
            "ppt_years": "PPT",
        },

        link_fields={
            "insurance_company":
                "Insurance Coverage Insurance Company Master",
        },

        date_fields={
            "start_date": "Start Date",
            "maturity_date": "Maturity Date",
        },
    )

    # Health Insurance Policies
    validated_health_rows = _validate_public_assessment_rows(
        rows=health_rows,

        allowed_fields={
            "insurer",
            "policy_type",
            "members_covered",
            "sum_insured",
            "annual_premium",
            "co_pay_percentage",
            "room_rent_sub_limit",
            "critical_illness_cover",
            "renewal_date",
            "status",
            "remark",
        },

        required_fields={
            "sum_insured": "Sum Insured",
            "annual_premium": "Annual Premium",
        },

        amount_fields={
            "sum_insured": "Sum Insured",
            "annual_premium": "Annual Premium",
            "room_rent_sub_limit": "Room Rent Sub-limit",
            "critical_illness_cover": "Critical Illness Cover",
        },

        percentage_fields={
            "co_pay_percentage": "Co-pay Percentage",
        },

        link_fields={
            "insurer": "Insurance Coverage Insurer Master",
        },

        date_fields={
            "renewal_date": "Renewal Date",
        },
    )

    # General & Other Insurance
    validated_other_rows = _validate_public_assessment_rows(
        rows=other_rows,

        allowed_fields={
            "type_of_insurance",
            "insurer",
            "asset_interest_covered",
            "sum_insured",
            "annual_premium",
            "renewal_date",
            "status",
            "remark",
        },

        required_fields={
            "sum_insured": "Sum Insured",
            "annual_premium": "Annual Premium",
        },

        amount_fields={
            "sum_insured": "Sum Insured",
            "annual_premium": "Annual Premium",
        },

        # FIX: "insurer" removed from link_fields because it is a
        # Data field in this child table (not a Link like in the
        # Health Insurance table).
        link_fields={
            "type_of_insurance":
                "Insurance Coverage Type of Insurance",
        },

        date_fields={
            "renewal_date": "Renewal Date",
        },
    )

       # -----------------------------------------
    # Create or Update Insurance Coverage
    # -----------------------------------------

    doc, is_new = _get_or_create_public_assessment_doc(
        "Insurance Coverage",
        identifier
    )

    # Replace existing child table rows.
    doc.set(
        "insurance_coverage_life_insurance_policies",
        []
    )

    doc.set(
        "insurance_coverage_health_insurance_policies",
        []
    )

    doc.set(
        "insurance_coverage_general_and_other_insurance",
        []
    )

    # Life Insurance Policies
    for row in validated_life_rows:
        doc.append(
            "insurance_coverage_life_insurance_policies",
            row
        )

    # Health Insurance Policies
    for row in validated_health_rows:
        doc.append(
            "insurance_coverage_health_insurance_policies",
            row
        )

    # General and Other Insurance
    for row in validated_other_rows:
        doc.append(
            "insurance_coverage_general_and_other_insurance",
            row
        )

    return _save_public_assessment_doc(
        doc,
        is_new,
        "Insurance Coverage"
    )


@frappe.whitelist(allow_guest=True)
def save_future_goals(data=None):

    import json
    import frappe

    if not data:
        frappe.throw("No form data received.")

    try:
        payload = json.loads(data) if isinstance(data, str) else data
    except (ValueError, TypeError):
        frappe.throw("Invalid form data.")

    if not isinstance(payload, dict):
        frappe.throw("Invalid form data format.")

    allowed_payload_keys = {
        "parent",
        "future_goal_based_financial_planning_matrix_child",
        "future_goals_additional_plans_and_intentions_child",
    }

    invalid_keys = set(payload) - allowed_payload_keys

    if invalid_keys:
        frappe.throw(
            "Invalid fields received: " + ", ".join(sorted(invalid_keys))
        )

    parent_data = payload.get("parent") or {}

    matrix_rows = payload.get(
        "future_goal_based_financial_planning_matrix_child"
    ) or []

    additional_rows = payload.get(
        "future_goals_additional_plans_and_intentions_child"
    ) or []

    if not isinstance(parent_data, dict):
        frappe.throw("Invalid parent data.")

    invalid_parent_fields = set(parent_data) - {"identifier"}

    if invalid_parent_fields:
        frappe.throw(
            "Invalid parent fields: "
            + ", ".join(sorted(invalid_parent_fields))
        )

    identifier = parent_data.get("identifier")

    if not identifier:
        frappe.throw("Please select Client Information.")

    if not frappe.db.exists("Client Information", identifier):
        frappe.throw("Selected Client Information record does not exist.")

    # Financial Planning Matrix
    validated_matrix_rows = _validate_public_assessment_rows(
        rows=matrix_rows,

        allowed_fields={
            "financial_goal",
            "target_year",
            "current_cost_today",
            "inflation",
            "existing_corpus_savings",
            "assumed_return",
            "priority",
        },

        required_fields={
            "target_year": "Target Year",
            "current_cost_today": "Current Cost Today",
            "inflation": "Inflation",
            "existing_corpus_savings": "Existing Corpus / Savings",
            "assumed_return": "Assumed Return",
            "priority": "Priority",
        },

        amount_fields={
            "current_cost_today": "Current Cost Today",
            "existing_corpus_savings": "Existing Corpus / Savings",
        },

        integer_fields={
            "target_year": "Target Year",
        },

        percentage_fields={
            "inflation": "Inflation",
            "assumed_return": "Assumed Return",
        },

        link_fields={
            "financial_goal": "Future Goals Financial Goal Master",
        },
    )

    # Additional Plans & Intentions
    validated_additional_rows = _validate_public_assessment_rows(
        rows=additional_rows,

        allowed_fields={
            "plan_topic",
            "clients_current_thinking_timeline",
            "gaps_issues_identified",
            "advisors_recommended_action",
        },

        link_fields={
            "plan_topic": "Future Goals Plan Or Topic",
        },
    )

        # -----------------------------------------
    # Create or Update Future Goals
    # -----------------------------------------

    doc, is_new = _get_or_create_public_assessment_doc(
        "Future Goals",
        identifier
    )

    # Replace existing child table rows.
    doc.set(
        "future_goal_based_financial_planning_matrix_child",
        []
    )

    doc.set(
        "future_goals_additional_plans_and_intentions_child",
        []
    )

    # Financial Planning Matrix
    for row in validated_matrix_rows:
        doc.append(
            "future_goal_based_financial_planning_matrix_child",
            row
        )

    # Additional Plans and Intentions
    for row in validated_additional_rows:
        doc.append(
            "future_goals_additional_plans_and_intentions_child",
            row
        )

    return _save_public_assessment_doc(
        doc,
        is_new,
        "Future Goals"
    )



import hashlib
import secrets

import frappe
from frappe.utils import validate_email_address



@frappe.whitelist(allow_guest=True)
def send_existing_client_otp(email=None):

    if not email:
        frappe.throw("Please enter your email address.")

    email = str(email).strip().lower()

    if not validate_email_address(email, throw=False):
        frappe.throw("Please enter a valid email address.")

    cache = frappe.cache()

    email_hash = hashlib.sha256(
        email.encode("utf-8")
    ).hexdigest()

    otp_cache_key = f"financial_assessment_otp:{email_hash}"
    resend_cache_key = f"financial_assessment_otp_resend:{email_hash}"
    hourly_cache_key = f"financial_assessment_otp_hourly:{email_hash}"

    if cache.get_value(resend_cache_key):
        return {
            "success": False,
            "message": "Please wait 60 seconds before requesting another OTP."
        }

    hourly_count = cache.get_value(hourly_cache_key) or 0

    if int(hourly_count) >= 50:
        return {
            "success": False,
            "message": "You have reached the OTP request limit. Please try again later."
        }

    client_exists = frappe.db.exists(
        "Client Information",
        {"email_address": email}
    )

    registration_exists = frappe.db.exists(
        "Register Clients",
        {"email": email}
    )

    generic_response = {
        "success": True,
        "message": "If this email address is registered, an OTP has been sent."
    }

    if not client_exists and not registration_exists:
        return generic_response

    otp = f"{secrets.randbelow(1000000):06d}"

    otp_hash = hashlib.sha256(
        f"{email}:{otp}".encode("utf-8")
    ).hexdigest()

    try:
        frappe.sendmail(
            recipients=[email],
            subject="Financial Assessment - Email Verification OTP",
            message=f"""
                <div style="font-family: Arial, sans-serif;">
                    <h2 style="color: #163b63;">Financial Assessment</h2>
                    <p>Dear Client,</p>
                    <p>We received a request to continue your Financial Assessment.</p>
                    <p>Your email verification OTP is:</p>
                    <h2 style="
                        color: #163b63;
                        letter-spacing: 5px;
                        background: #f1f4f7;
                        padding: 15px;
                        display: inline-block;
                    ">{otp}</h2>
                    <p>This OTP is valid for 5 minutes.</p>
                    <p>Please do not share your OTP with anyone.</p>
                    <p>Regards,<br>Financial Assessment Team</p>
                </div>
            """,
            delayed=False
        )

        cache.set_value(
            otp_cache_key,
            otp_hash,
            expires_in_sec=300
        )

        cache.set_value(
            resend_cache_key,
            1,
            expires_in_sec=60
        )

        cache.set_value(
            hourly_cache_key,
            int(hourly_count) + 1,
            expires_in_sec=3600
        )

    except Exception:
        frappe.log_error(
            frappe.get_traceback(),
            "Financial Assessment OTP Email Error"
        )

        frappe.throw(
            "Unable to send the verification email. Please try again later."
        )

    return generic_response



@frappe.whitelist(allow_guest=True)
def verify_existing_client_otp(email=None, otp=None):

    """
    Verify the OTP sent to an existing client's email.
    On success, issue a short-lived verification token.
    """

    import hashlib
    import hmac
    import re
    import secrets

    if not email or not otp:
        return {
            "success": False,
            "message": "Please enter your email address and OTP."
        }

    email = str(email).strip().lower()
    otp = str(otp).strip()

    if not validate_email_address(email, throw=False):
        return {
            "success": False,
            "message": "Invalid email address."
        }

    if not re.fullmatch(r"\d{6}", otp):
        return {
            "success": False,
            "message": "Please enter a valid six-digit OTP."
        }

    cache = frappe.cache()

    email_hash = hashlib.sha256(
        email.encode("utf-8")
    ).hexdigest()

    otp_cache_key = f"financial_assessment_otp:{email_hash}"
    attempts_cache_key = f"financial_assessment_otp_attempts:{email_hash}"

    stored_otp_hash = cache.get_value(otp_cache_key)

    if not stored_otp_hash:
        return {
            "success": False,
            "message": "OTP has expired or is invalid. Please request a new OTP."
        }

    # Maximum five verification attempts per OTP
    attempts = int(cache.get_value(attempts_cache_key) or 0)

    if attempts >= 5:
        cache.delete_value(otp_cache_key)

        return {
            "success": False,
            "message": "Maximum verification attempts reached. Please request a new OTP."
        }

    entered_otp_hash = hashlib.sha256(
        f"{email}:{otp}".encode("utf-8")
    ).hexdigest()

    if not hmac.compare_digest(
        str(stored_otp_hash),
        entered_otp_hash
    ):

        attempts += 1

        cache.set_value(
            attempts_cache_key,
            attempts,
            expires_in_sec=300
        )

        if attempts >= 5:
            cache.delete_value(otp_cache_key)

            return {
                "success": False,
                "message": "Maximum verification attempts reached. Please request a new OTP."
            }

        remaining_attempts = 5 - attempts

        return {
            "success": False,
            "message": (
                f"Incorrect OTP. {remaining_attempts} "
                "attempts remaining."
            )
        }

    # Confirm that the email still belongs to an existing client
        # Confirm that the email exists in either DocType.
    client_exists = frappe.db.exists(
        "Client Information",
        {"email_address": email}
    )

    registration_exists = frappe.db.exists(
        "Register Clients",
        {"email": email}
    )

    if not client_exists and not registration_exists:
        return {
            "success": False,
            "message": "Unable to verify the client."
        }

    # if not existing_client:
    #     return {
    #         "success": False,
    #         "message": "Unable to verify the client."
    #     }

    # Generate a short-lived verification token
    verification_token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        verification_token.encode("utf-8")
    ).hexdigest()

    verification_cache_key = (
        f"financial_assessment_verified:{token_hash}"
    )

    # Token valid for 10 minutes
    cache.set_value(
        verification_cache_key,
        email,
        expires_in_sec=600
    )

    # Consume OTP after successful verification
    cache.delete_value(otp_cache_key)
    cache.delete_value(attempts_cache_key)

    # OTP has been consumed, so clear resend cooldown
    cache.delete_value(
        f"financial_assessment_otp_resend:{email_hash}"
    )

    return {
        "success": True,
        "verified": True,
        "verification_token": verification_token,
        "message": "Email verified successfully."
    }


import hashlib
import secrets


def _get_verified_existing_client_email(verification_token):

    if not verification_token:
        frappe.throw("Email verification is required.")

    token_hash = hashlib.sha256(
        verification_token.encode("utf-8")
    ).hexdigest()

    cache_key = f"financial_assessment_verified:{token_hash}"

    email = frappe.cache().get_value(cache_key)

    if not email:
        frappe.throw(
            "Your verification session has expired. Please verify your email again."
        )

    return email



@frappe.whitelist(allow_guest=True)
def get_existing_client_assessments(verification_token=None):

    import re
    from frappe.utils import getdate, nowdate

    email = _get_verified_existing_client_email(
        verification_token
    )

    # -----------------------------------------
    # Calculate Current Financial Year
    # April to March
    # -----------------------------------------

    today = getdate(nowdate())

    if today.month >= 4:
        start_year = today.year
        end_year = today.year + 1
    else:
        start_year = today.year - 1
        end_year = today.year

    def normalize_financial_year(value):

        if not value:
            return None

        numbers = re.findall(r"\d+", str(value))

        if len(numbers) != 2:
            return None

        fy_start = int(numbers[0])
        fy_end = int(numbers[1])

        if fy_end < 100:
            fy_end = (fy_start // 100) * 100 + fy_end

            if fy_end < fy_start:
                fy_end += 100

        return f"{fy_start}-{fy_end}"

    current_fy_label = f"FY {start_year}-{end_year}"

    normalized_current_fy = normalize_financial_year(
        current_fy_label
    )

    # -----------------------------------------
    # Find Current Financial Year in Master
    # -----------------------------------------

    financial_year_records = frappe.get_all(
        "Financial Year Master",
        fields=["name", "financial_year_name"]
    )

    current_fy_record = next(
        (
            record for record in financial_year_records
            if normalize_financial_year(
                record.financial_year_name
            ) == normalized_current_fy
        ),
        None
    )

    if not current_fy_record:
        frappe.throw(
            f"Financial Year {current_fy_label} not found "
            "in Financial Year Master."
        )

    current_fy_value = current_fy_record.name

    # -----------------------------------------
    # PRIORITY 1: Fetch Client Information
    # -----------------------------------------

    records = frappe.db.sql(
        """
        SELECT
            ci.name,
            ci.client_full_name_entity_name,
            ci.financial_year_of_assessment,
            fy.financial_year_name,
            ci.status
        FROM `tabClient Information` ci
        LEFT JOIN `tabFinancial Year Master` fy
            ON fy.name = ci.financial_year_of_assessment
        WHERE LOWER(ci.email_address) = %s
        ORDER BY ci.modified DESC
        """,
        (email,),
        as_dict=True
    )

    if records:

        current_year_records = [
            record for record in records
            if (
                record.financial_year_of_assessment == current_fy_value
                or normalize_financial_year(
                    record.financial_year_name
                ) == normalized_current_fy
            )
        ]

        if len(current_year_records) > 1:
            frappe.throw(
                f"Multiple Client Information records exist for "
                f"{current_fy_label}. Please resolve the duplicates."
            )

        # -----------------------------------------
        # CASE 1: Current FY record exists
        # -----------------------------------------

        if current_year_records:

            return {
                "success": True,
                "action": "load_existing",
                "client_information_name": current_year_records[0].name,
                "current_financial_year": current_fy_value,
                "current_financial_year_label": current_fy_label,
                "message": "Current financial year assessment found."
            }

        # -----------------------------------------
        # CASE 2: Only older FY records exist
        # Fetch previous Client Information details
        # -----------------------------------------

        previous_record_name = records[0].name

        previous_client_information = frappe.get_doc(
            "Client Information",
            previous_record_name
        ).as_dict()

        return {
            "success": True,
            "action": "new_current_fy",
            "email": email,
            "previous_client_information": previous_client_information,
            "current_financial_year": current_fy_value,
            "current_financial_year_label": current_fy_label,
            "message": (
                "Previous client details found. "
                "Please complete your new current financial year assessment."
            )
        }

    # -----------------------------------------
    # PRIORITY 2: Register Clients
    # Only when Client Information does not exist
    # -----------------------------------------

    register_records = frappe.db.sql(
        """
        SELECT
            name,
            name1,
            email,
            mobile_number,
            whatsapp_mobile_number,
            is_whatsapp
        FROM `tabRegister Clients`
        WHERE LOWER(email) = %s
        ORDER BY modified DESC
        """,
        (email,),
        as_dict=True
    )

    if register_records:

        if len(register_records) > 1:
            frappe.throw(
                "Multiple Register Clients records exist for this email."
            )

        return {
            "success": True,
            "action": "new_from_registration",
            "email": email,
            "registration": register_records[0],
            "current_financial_year": current_fy_value,
            "current_financial_year_label": current_fy_label,
            "message": "Registration details found."
        }

    # -----------------------------------------
    # CASE 4: No records found
    # -----------------------------------------

    return {
        "success": True,
        "action": "not_found",
        "message": "No client records were found for this email address."
    }


@frappe.whitelist(allow_guest=True)
def get_existing_client_assessment(
    verification_token=None,
    client_information_name=None
):

    """
    Retrieve Client Information and all associated
    financial assessment documents for a verified client.
    """

    email = _get_verified_existing_client_email(
        verification_token
    )

    if not client_information_name:
        frappe.throw("Please select an assessment.")

    # Verify that this Client Information belongs
    # to the verified email address.
    client_name = frappe.db.get_value(
        "Client Information",
        {
            "name": client_information_name,
            "email_address": email
        },
        "name"
    )

    if not client_name:
        frappe.throw(
            "The selected assessment does not belong to the verified email address."
        )

    # Fetch parent document
    client_doc = frappe.get_doc(
        "Client Information",
        client_name
    )

    # Associated assessment DocTypes
    assessment_doctypes = {

        "income_and_expenses": "Income And Expenses",

        "assets_and_investments": "Assets And Investments",

        "loans_and_liabilities": "Loans And Liabilities",

        "insurance_coverage": "Insurance Coverage",

        "future_goals": "Future Goals"

    }

    result = {

        "client_information": client_doc.as_dict()

    }

    # Fetch associated documents using identifier
    for key, doctype in assessment_doctypes.items():

        matching_records = frappe.get_all(
            doctype,
            filters={
                "identifier": client_name
            },
            pluck="name",
            limit_page_length=2
        )

        if len(matching_records) > 1:

            frappe.throw(
                f"Multiple {doctype} records exist for this assessment. "
                "Please resolve the duplicate records first."
            )

        if matching_records:

            assessment_doc = frappe.get_doc(
                doctype,
                matching_records[0]
            )

            result[key] = assessment_doc.as_dict()

        else:

            result[key] = None

    return {

        "success": True,

        "data": result,

        "message": "Existing assessment data retrieved successfully."

    }

@frappe.whitelist(allow_guest=True)
def get_saved_client_information(identifier=None):

    if not identifier:
        frappe.throw("Client Information identifier is required.")

    # Apply the same record-access validation used by
    # your existing public save API before fetching the document.

    if not frappe.db.exists("Client Information", identifier):
        return {
            "exists": False,
            "data": None
        }

    doc = frappe.get_doc("Client Information", identifier)

    return {
        "exists": True,
        "data": doc.as_dict()
    }


@frappe.whitelist(allow_guest=True)
def register_new_client(data=None):
    """
    Public registration API.

    Creates a Register Clients record only.
    Does not create a Client Information or assessment record.
    """

    import json
    import re

    if not data:
        frappe.throw("Please provide registration details.")

    try:
        payload = json.loads(data) if isinstance(data, str) else data
    except (ValueError, TypeError):
        frappe.throw("Invalid registration data.")

    if not isinstance(payload, dict):
        frappe.throw("Invalid registration data format.")

    allowed_fields = {
        "name1",
        "email",
        "mobile_number",
        "is_whatsapp",
        "whatsapp_mobile_number",
    }

    invalid_fields = set(payload.keys()) - allowed_fields

    if invalid_fields:
        frappe.throw(
            "Unexpected fields received: "
            + ", ".join(sorted(invalid_fields))
        )

    # -----------------------------------------
    # Read and normalize submitted values
    # -----------------------------------------

    name1 = str(payload.get("name1") or "").strip()
    email = str(payload.get("email") or "").strip().lower()
    mobile_number = str(payload.get("mobile_number") or "").strip()
    whatsapp_mobile_number = str(
        payload.get("whatsapp_mobile_number") or ""
    ).strip()

    is_whatsapp = payload.get("is_whatsapp")

    if isinstance(is_whatsapp, str):
        is_whatsapp = is_whatsapp.strip().lower() in (
            "1", "true", "yes", "on"
        )
    else:
        is_whatsapp = bool(is_whatsapp)

    # -----------------------------------------
    # Basic validation
    # -----------------------------------------

    if not name1:
        frappe.throw("Please enter your name.")

    if not email:
        frappe.throw("Please enter your email address.")

    if not validate_email_address(email, throw=False):
        frappe.throw("Please enter a valid email address.")

    if not mobile_number:
        frappe.throw("Please enter your mobile number.")

    # Validate phone number format while allowing
    # spaces, +, hyphens and brackets.
    # -----------------------------------------
# Validate and normalize Indian mobile numbers
# -----------------------------------------

    def validate_phone(value, label, required=False):

        if not value:
            if required:
                frappe.throw(f"Please enter your {label}.")
            return None

        value = str(value).strip()

        pattern = r"^(?:\+91-?)?([6-9][0-9]{9})$"

        match = re.fullmatch(pattern, value)

        if not match:
            frappe.throw(
                f"Please enter a valid Indian {label} "
                "(10 digits or +91-XXXXXXXXXX)."
            )

        # Always save in +91-XXXXXXXXXX format.
        return "+91-" + match.group(1)


    mobile_number = validate_phone(
        mobile_number,
        "mobile number",
        required=True
    )

    whatsapp_mobile_number = validate_phone(
        whatsapp_mobile_number,
        "WhatsApp mobile number"
    )

    # When Is WhatsApp is checked, use the mobile number.
    if is_whatsapp:
        whatsapp_mobile_number = mobile_number

    # If both numbers match, automatically mark Is WhatsApp.
    elif whatsapp_mobile_number:
        mobile_digits = re.sub(r"\D", "", mobile_number)
        whatsapp_digits = re.sub(
            r"\D", "", whatsapp_mobile_number
        )

        if mobile_digits == whatsapp_digits:
            is_whatsapp = True

    # -----------------------------------------
    # Create Register Clients record
    # -----------------------------------------

    doc = frappe.get_doc({
        "doctype": "Register Clients",
        "name1": name1,
        "email": email,
        "mobile_number": mobile_number,
        "is_whatsapp": 1 if is_whatsapp else 0,
        "whatsapp_mobile_number": (
            whatsapp_mobile_number or None
        ),
    })

    doc.insert(ignore_permissions=True)

    return {
        "success": True,
        "name": doc.name,
        "message": "Registration completed successfully."
    }

# Add to financial_assessment/financial_assessment/api/website.py
#
# One-time site setting (client ID from Google Cloud Console):
#   bench --site <yoursite> set-config google_client_id "XXXX.apps.googleusercontent.com"

import frappe
from frappe.rate_limiter import rate_limit
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

REGISTER_DOCTYPE = "Register Clients"


def _issue_verification_token(email):
    """Return the SAME short-lived token that verify_existing_client_otp returns.

    Copy the token-creation lines from your verify_existing_client_otp function
    into this body. While it returns None, the page falls back to the normal
    OTP step, so nothing breaks.
    """
    return None


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=60)
def register_with_google(credential):
    client_id = frappe.conf.get("google_client_id")

    if not client_id:
        return {"success": False, "message": "Google sign-in is not configured."}

    # Verify signature, issuer, audience and expiry on the server.
    try:
        info = id_token.verify_oauth2_token(
            credential, google_requests.Request(), client_id
        )
    except ValueError:
        return {
            "success": False,
            "message": "Google sign-in could not be verified. Please try again.",
        }

    if not info.get("email_verified"):
        return {
            "success": False,
            "message": "Your Google email address is not verified.",
        }

    email = (info.get("email") or "").strip().lower()
    full_name = (info.get("name") or email.split("@")[0]).strip()

    existing = frappe.db.get_value(REGISTER_DOCTYPE, {"email": email}, "name")
    is_new = not existing

    if is_new:
        doc = frappe.get_doc(
            {
                "doctype": REGISTER_DOCTYPE,
                "name1": full_name,
                "email": email,
                "is_whatsapp": 0,
            }
        )
        # Google does not share a phone number, so mobile stays empty.
        doc.insert(ignore_permissions=True, ignore_mandatory=True)
        frappe.db.commit()

    return {
        "success": True,
        "is_new": is_new,
        "email": email,
        "name": full_name,
        "verification_token": _issue_verification_token(email),
    }