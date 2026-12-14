# Copyright (c) 2026, ItsPrivate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.model.document import Document

ALLOWED_PHONE_FIELDTYPES = {"Data", "Phone", "Small Text"}
LINKED_DOCTYPES_CACHE_KEY = "yealink:linked_doctypes"
PBX_TAB_FIELDNAME = "pbx_calls_tab"
PBX_LOG_FIELDNAME = "pbx_calls_log"


class PBXLinkedDocType(Document):
	def validate(self):
		if not self.target_doctype or not frappe.db.exists("DocType", self.target_doctype):
			frappe.throw(_("Target DocType {0} does not exist.").format(self.target_doctype))

		meta = frappe.get_meta(self.target_doctype)
		if meta.istable or meta.issingle:
			frappe.throw(_("Target DocType {0} cannot be a Child Table or Single DocType.").format(self.target_doctype))

		if self.company_field:
			self.company_field = self.company_field.strip()
			company_df = meta.get_field(self.company_field)
			if not company_df:
				frappe.throw(
					_("Company Field '{0}' does not exist on DocType '{1}'.").format(
						self.company_field, self.target_doctype
					)
				)
			if company_df.fieldtype != "Link" or company_df.options != "Company":
				frappe.throw(
					_("Company Field '{0}' on '{1}' must be a Link field to Company.").format(
						self.company_field, self.target_doctype
					)
				)

		if not self.phone_fields:
			frappe.throw(_("Please add at least one Phone Field for {0}.").format(self.target_doctype))

		seen = set()
		for row in self.phone_fields:
			row.fieldname = (row.fieldname or "").strip()
			if not row.fieldname:
				frappe.throw(_("Fieldname is required in Phone Fields row {0}.").format(row.idx))
			if row.fieldname in seen:
				frappe.throw(_("Duplicate Phone Field '{0}' in row {1}.").format(row.fieldname, row.idx))
			seen.add(row.fieldname)

			df = meta.get_field(row.fieldname)
			if not df:
				frappe.throw(
					_("Field '{0}' does not exist on DocType '{1}'.").format(
						row.fieldname, self.target_doctype
					)
				)
			if df.fieldtype not in ALLOWED_PHONE_FIELDTYPES:
				frappe.throw(
					_("Field '{0}' on '{1}' has unsupported fieldtype '{2}'. Expected Data or Phone.").format(
						row.fieldname, self.target_doctype, df.fieldtype
					)
				)
			if not row.label:
				row.label = df.label or row.fieldname

	def on_update(self):
		self.sync_custom_fields()
		clear_linked_doctypes_cache()

	def on_trash(self):
		self.remove_custom_fields()
		clear_linked_doctypes_cache()

	def sync_custom_fields(self):
		should_show = bool(self.enabled and self.enable_cdr_tab)
		tab_label = (self.tab_label or "Calls").strip() or "Calls"

		tab_cf_name = frappe.db.get_value(
			"Custom Field", {"dt": self.target_doctype, "fieldname": PBX_TAB_FIELDNAME}, "name"
		)
		log_cf_name = frappe.db.get_value(
			"Custom Field", {"dt": self.target_doctype, "fieldname": PBX_LOG_FIELDNAME}, "name"
		)

		if should_show:
			if not tab_cf_name or not log_cf_name:
				last_field = self._get_last_fieldname()
				custom_fields = {
					self.target_doctype: [
						{
							"fieldname": PBX_TAB_FIELDNAME,
							"fieldtype": "Tab Break",
							"label": tab_label,
							"insert_after": last_field,
							"hidden": 0,
						},
						{
							"fieldname": PBX_LOG_FIELDNAME,
							"fieldtype": "HTML",
							"label": "Calls Log",
							"insert_after": PBX_TAB_FIELDNAME,
							"hidden": 0,
						},
					]
				}
				create_custom_fields(custom_fields, update=True)
			else:
				frappe.db.set_value(
					"Custom Field", tab_cf_name, {"label": tab_label, "hidden": 0}, update_modified=False
				)
				frappe.db.set_value("Custom Field", log_cf_name, {"hidden": 0}, update_modified=False)
		else:
			if tab_cf_name:
				frappe.db.set_value("Custom Field", tab_cf_name, "hidden", 1, update_modified=False)
			if log_cf_name:
				frappe.db.set_value("Custom Field", log_cf_name, "hidden", 1, update_modified=False)

		frappe.clear_cache(doctype=self.target_doctype)

	def remove_custom_fields(self):
		for fieldname in (PBX_LOG_FIELDNAME, PBX_TAB_FIELDNAME):
			cf_name = frappe.db.get_value(
				"Custom Field", {"dt": self.target_doctype, "fieldname": fieldname}, "name"
			)
			if cf_name:
				frappe.delete_doc("Custom Field", cf_name, ignore_permissions=True, force=True)
		frappe.clear_cache(doctype=self.target_doctype)

	def _get_last_fieldname(self):
		meta = frappe.get_meta(self.target_doctype)
		fields = [
			f.fieldname
			for f in meta.fields
			if f.fieldname not in (PBX_TAB_FIELDNAME, PBX_LOG_FIELDNAME)
		]
		return fields[-1] if fields else ""


def clear_linked_doctypes_cache():
	frappe.cache.delete_value(LINKED_DOCTYPES_CACHE_KEY)


def get_enabled_linked_doctypes():
	"""Return cached list of enabled PBX Linked DocType configs ordered by priority ASC."""
	cached = frappe.cache.get_value(LINKED_DOCTYPES_CACHE_KEY)
	if cached is not None:
		return cached

	if not frappe.db.table_exists("PBX Linked DocType"):
		return []

	parents = frappe.get_all(
		"PBX Linked DocType",
		filters={"enabled": 1},
		fields=[
			"name",
			"target_doctype",
			"priority",
			"company_field",
			"enable_cdr_tab",
			"tab_label",
			"enable_make_call",
		],
		order_by="priority asc, name asc",
	)

	configs = []
	for p in parents:
		p_fields = frappe.get_all(
			"PBX Linked DocType Field",
			filters={"parent": p.name, "parenttype": "PBX Linked DocType"},
			fields=["fieldname", "label"],
			order_by="idx asc",
		)
		configs.append(
			{
				"target_doctype": p.target_doctype,
				"priority": p.priority,
				"company_field": p.company_field,
				"enable_cdr_tab": int(p.enable_cdr_tab or 0),
				"tab_label": p.tab_label or "Calls",
				"enable_make_call": int(p.enable_make_call or 0),
				"phone_fields": [{"fieldname": f.fieldname, "label": f.label or f.fieldname} for f in p_fields],
			}
		)

	frappe.cache.set_value(LINKED_DOCTYPES_CACHE_KEY, configs)
	return configs


@frappe.whitelist()
def get_doctype_fields(target_doctype):
	"""Return valid phone fields and company link fields for target_doctype."""
	frappe.only_for("System Manager")
	if not target_doctype or not frappe.db.exists("DocType", target_doctype):
		return {"phone_fields": [], "company_fields": []}

	meta = frappe.get_meta(target_doctype)
	phone_fields = []
	company_fields = []
	for df in meta.fields:
		if df.fieldtype in ALLOWED_PHONE_FIELDTYPES and df.fieldname not in (
			PBX_TAB_FIELDNAME,
			PBX_LOG_FIELDNAME,
		):
			phone_fields.append({"fieldname": df.fieldname, "label": df.label or df.fieldname})
		if df.fieldtype == "Link" and df.options == "Company":
			company_fields.append({"fieldname": df.fieldname, "label": df.label or df.fieldname})

	return {"phone_fields": phone_fields, "company_fields": company_fields}
