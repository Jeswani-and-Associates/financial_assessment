
# Copyright (c) 2026, DigiOpen Services Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class RegisterClients(Document):

    def validate(self):
        if self.is_whatsapp:
            if not self.mobile_number:
                frappe.throw("Please enter Mobile Number.")

            self.whatsapp_mobile_number = self.mobile_number

    def after_insert(self):
        self.send_registration_emails()

    def send_registration_emails(self):
        try:
            # Fetch active users having the exact Financial Assessment role.
            users = frappe.db.sql("""
                SELECT DISTINCT u.email
                FROM `tabHas Role` hr
                INNER JOIN `tabUser` u ON u.name = hr.parent
                WHERE hr.role = %s
                  AND u.enabled = 1
                  AND u.user_type = 'System User'
                  AND u.email IS NOT NULL
                  AND u.email != ''
                  AND u.name != 'Guest'
            """, ("Financial Assessment",), as_dict=True)

            recipient_emails = list({
                user.email for user in users if user.email
            })

            # Prepare client registration details.
            subject = f"New Client Registration - {self.name1}"

            message = f"""
                <p>Dear Team,</p>

                <p>A new client has registered in the Financial Assessment application.</p>

                <table border="1" cellpadding="8" cellspacing="0">
                    <tr>
                        <th align="left">Client Name</th>
                        <td>{frappe.utils.escape_html(self.name1 or '')}</td>
                    </tr>
                    <tr>
                        <th align="left">Email</th>
                        <td>{frappe.utils.escape_html(self.email or '')}</td>
                    </tr>
                    <tr>
                        <th align="left">Mobile Number</th>
                        <td>{frappe.utils.escape_html(self.mobile_number or '')}</td>
                    </tr>
                    <tr>
                        <th align="left">WhatsApp Number</th>
                        <td>{frappe.utils.escape_html(self.whatsapp_mobile_number or '')}</td>
                    </tr>
                </table>

                <p>Please log in to the Financial Assessment application
                to review the registration.</p>

                <p>Regards,<br>Financial Assessment Team</p>
            """

            if recipient_emails:
                frappe.sendmail(
                    recipients=recipient_emails,
                    subject=subject,
                    message=message,
                    reference_doctype=self.doctype,
                    reference_name=self.name
                )

            # Send registration confirmation to the client.
            if self.email:
                client_message = f"""
                    <p>Dear {frappe.utils.escape_html(self.name1 or 'Client')},</p>

                    <p>Thank you for registering with our Financial Assessment application.</p>

                    <p>Your registration has been successfully received.</p>

                    <p>Regards,<br>Financial Assessment Team</p>
                """

                frappe.sendmail(
                    recipients=[self.email],
                    subject="Financial Assessment - Registration Successful",
                    message=client_message,
                    reference_doctype=self.doctype,
                    reference_name=self.name
                )

        except Exception:
            frappe.log_error(
                title="Register Client Email Notification Failed",
                message=frappe.get_traceback()
            )
