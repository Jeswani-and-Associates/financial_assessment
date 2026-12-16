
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
