
frappe.ui.form.on("Register Clients", {
    refresh(frm) {
        if (frm.doc.is_whatsapp) {
            frm.set_value(
                "whatsapp_mobile_number",
                frm.doc.mobile_number || ""
            );
        }
    },

    mobile_number(frm) {
        if (frm.doc.is_whatsapp) {
            frm.set_value(
                "whatsapp_mobile_number",
                frm.doc.mobile_number || ""
            );
        } else {
            check_whatsapp_match(frm);
        }
    },

    whatsapp_mobile_number(frm) {
        check_whatsapp_match(frm);
    },

    is_whatsapp(frm) {
        if (frm.doc.is_whatsapp) {
            frm.set_value(
                "whatsapp_mobile_number",
                frm.doc.mobile_number || ""
            );
        } else {
            frm.set_value("whatsapp_mobile_number", "");
        }
    }
});

function normalize_number(number) {
    return (number || "").replace(/\D/g, "");
}

function check_whatsapp_match(frm) {
    const mobile = normalize_number(frm.doc.mobile_number);
    const whatsapp = normalize_number(frm.doc.whatsapp_mobile_number);

    if (!mobile || !whatsapp) {
        return;
    }

    const is_same = mobile === whatsapp;

    if (is_same && !frm.doc.is_whatsapp) {
        frm.set_value("is_whatsapp", 1);
    }
}
