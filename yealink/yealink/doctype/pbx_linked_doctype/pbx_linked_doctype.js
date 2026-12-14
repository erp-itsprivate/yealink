// Copyright (c) 2026, ItsPrivate and contributors
// For license information, please see license.txt

frappe.ui.form.on("PBX Linked DocType", {
	refresh(frm) {
		frm.trigger("load_target_doctype_fields");
	},

	after_save(frm) {
		if (window.yealink && yealink.pbx && yealink.pbx.register_doctype && frm.doc.enabled) {
			yealink.pbx.register_doctype({
				target_doctype: frm.doc.target_doctype,
				company_field: frm.doc.company_field,
				enable_cdr_tab: frm.doc.enable_cdr_tab,
				tab_label: frm.doc.tab_label || "Calls",
				enable_make_call: frm.doc.enable_make_call,
				phone_fields: (frm.doc.phone_fields || []).map((r) => ({
					fieldname: r.fieldname,
					label: r.label || r.fieldname,
				})),
			});
		}
	},

	target_doctype(frm) {
		frm.set_value("company_field", "");
		frm.clear_table("phone_fields");
		frm.refresh_field("phone_fields");
		frm.trigger("load_target_doctype_fields");
	},

	load_target_doctype_fields(frm) {
		if (!frm.doc.target_doctype) {
			frm._phone_field_label_map = {};
			return;
		}

		frappe.call({
			method: "yealink.yealink.doctype.pbx_linked_doctype.pbx_linked_doctype.get_doctype_fields",
			args: { target_doctype: frm.doc.target_doctype },
			callback(r) {
				const data = r.message || {};
				const phone_fields = data.phone_fields || [];
				const company_fields = data.company_fields || [];

				frm._phone_field_label_map = {};
				const phone_options = phone_fields.map((f) => {
					frm._phone_field_label_map[f.fieldname] = f.label;
					return { value: f.fieldname, description: f.label };
				});

				const company_options = company_fields.map((f) => ({
					value: f.fieldname,
					description: f.label,
				}));

				frm.set_df_property("company_field", "options", company_options);
				if (frm.fields_dict.company_field && frm.fields_dict.company_field.set_data) {
					frm.fields_dict.company_field.set_data(company_options);
				}

				const grid = frm.fields_dict.phone_fields.grid;
				grid.update_docfield_property("fieldname", "options", phone_options);
				frm.refresh_field("phone_fields");

				if (!frm.doc.company_field && company_fields.length === 1 && frm.is_new()) {
					frm.set_value("company_field", company_fields[0].fieldname);
				}
			},
		});
	},
});

frappe.ui.form.on("PBX Linked DocType Field", {
	fieldname(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		const label_map = frm._phone_field_label_map || {};
		if (row.fieldname && label_map[row.fieldname]) {
			frappe.model.set_value(cdt, cdn, "label", label_map[row.fieldname]);
		}
	},
});
