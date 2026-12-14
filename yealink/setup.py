# Copyright (c) 2026, ItsPrivate and contributors
# For license information, please see license.txt

import frappe

LEGACY_LEAD_CUSTOM_FIELDS = ("Lead-custom_calls_log", "Lead-custom_calls")

PBX_CDRS_INDEXES = (
	("idx_pbx_cdrs_related", ("related_doctype", "related_doctype_id")),
	("idx_pbx_cdrs_call_id", ("call_id",)),
	("idx_pbx_cdrs_from_number", ("call_from_number",)),
	("idx_pbx_cdrs_to_number", ("call_to_number",)),
)


def run_live_migration():
	"""Idempotent live migration script.

	Run via:
		bench --site <your-site> execute yealink.setup.run_live_migration

	Performs ONLY:
	1. Deletes legacy Lead custom fields (Lead-custom_calls_log, Lead-custom_calls) if they exist.
	2. Adds missing DB indexes on `tabPBX CDRs` for fast lookup by linked doc, call_id, and phone numbers.
	"""
	removed_fields = []
	for cf_name in LEGACY_LEAD_CUSTOM_FIELDS:
		if frappe.db.exists("Custom Field", cf_name):
			frappe.delete_doc("Custom Field", cf_name, ignore_permissions=True, force=True)
			removed_fields.append(cf_name)

	if removed_fields:
		frappe.clear_cache(doctype="Lead")
		frappe.db.commit()

	existing_indexes = {
		row.Key_name
		for row in frappe.db.sql("SHOW INDEX FROM `tabPBX CDRs`", as_dict=True)
	}

	created_indexes = []
	skipped_indexes = []
	for idx_name, columns in PBX_CDRS_INDEXES:
		if idx_name in existing_indexes:
			skipped_indexes.append(idx_name)
			continue
		cols_sql = ", ".join(f"`{col}`" for col in columns)
		frappe.db.sql_ddl(f"ALTER TABLE `tabPBX CDRs` ADD INDEX `{idx_name}` ({cols_sql})")
		created_indexes.append(idx_name)

	frappe.db.commit()

	summary = {
		"removed_custom_fields": removed_fields,
		"created_indexes": created_indexes,
		"skipped_indexes": skipped_indexes,
	}
	print("Yealink live migration completed:", summary)
	return summary
