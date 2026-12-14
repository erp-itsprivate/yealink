# Copyright (c) 2026, ItsPrivate and contributors
# For license information, please see license.txt

from collections import OrderedDict

import frappe
from frappe import _
from frappe.utils import cint, now_datetime

from yealink.utils import get_user_pbx_options, validate_and_format_syria_local
from yealink.yealink.doctype.pbx_linked_doctype.pbx_linked_doctype import get_enabled_linked_doctypes


def _get_linked_doctype_config(doctype):
	for cfg in get_enabled_linked_doctypes():
		if cfg["target_doctype"] == doctype:
			return cfg
	return None


def _get_current_user_company(user=None):
	"""Return the current session/user active company (Gatekeeper active_company -> User Default -> Global Default)."""
	user = user or frappe.session.user
	if "gatekeeper" in frappe.get_installed_apps():
		try:
			from gatekeeper.company_context import get_company_context

			ctx = get_company_context(user=user, initialize=False, use_cache=True) or {}
			active_company = (ctx.get("active_company") or "").strip()
			if active_company:
				return active_company
		except Exception:
			pass

	return (
		frappe.defaults.get_user_default("company", user=user)
		or frappe.defaults.get_global_default("company")
		or None
	)


@frappe.whitelist()
def get_linked_doctype_configs():
	"""Return enabled PBX Linked DocType configurations keyed by target_doctype."""
	return {cfg["target_doctype"]: cfg for cfg in get_enabled_linked_doctypes()}


@frappe.whitelist()
def get_make_call_context(doctype, docname):
	"""Return PBX options, user extensions, document phone numbers, and company prefix status for Make Call dialog."""
	frappe.has_permission(doctype, "read", docname, throw=True)

	cfg = _get_linked_doctype_config(doctype)
	if not cfg or not cfg.get("enable_make_call"):
		return {
			"can_call": False,
			"reason": _("Make Call is not enabled for {0}.").format(doctype),
		}

	pbx_options = get_user_pbx_options(frappe.session.user)
	if not pbx_options:
		return {
			"can_call": False,
			"reason": _(
				"You do not have an active PBX User record with an enabled extension on an active PBX."
			),
		}

	phone_fields = cfg.get("phone_fields") or []
	fields_to_fetch = [f["fieldname"] for f in phone_fields if f.get("fieldname")]

	doc_values = frappe.db.get_value(doctype, docname, fields_to_fetch, as_dict=True) or {}

	phone_options = []
	for f in phone_fields:
		fname = f["fieldname"]
		val = (doc_values.get(fname) or "").strip() if isinstance(doc_values.get(fname), str) else str(doc_values.get(fname) or "").strip()
		if val:
			phone_options.append(
				{
					"fieldname": fname,
					"label": f.get("label") or fname,
					"number": val,
				}
			)

	if not phone_options:
		return {
			"can_call": False,
			"reason": _("No phone numbers are available on this {0}.").format(doctype),
		}

	company = _get_current_user_company(frappe.session.user)
	prefix = frappe.db.get_value("PBX Outbound Config", company, "prefix") if company else None

	return {
		"can_call": True,
		"pbx_options": pbx_options,
		"phone_options": phone_options,
		"company": company,
		"prefix": prefix,
	}


@frappe.whitelist()
def make_outbound_call(pbx, extension, doctype, docname, phone_number):
	"""Validate user extension, Syrian number, and company prefix, initiate Yeastar call, and log PBX Outbound Call."""
	frappe.has_permission(doctype, "read", docname, throw=True)

	cfg = _get_linked_doctype_config(doctype)
	if not cfg or not cfg.get("enable_make_call"):
		frappe.throw(_("Make Call is not enabled for {0}.").format(doctype))

	# Verify PBX & user extension
	pbx_options = get_user_pbx_options(frappe.session.user)
	selected_pbx_opt = next((opt for opt in pbx_options if opt["pbx"] == pbx), None)
	if not selected_pbx_opt:
		frappe.throw(
			_("You do not have an active PBX User configuration for PBX '{0}'.").format(pbx)
		)

	extension = str(extension or "").strip()
	if not extension or extension not in selected_pbx_opt["extensions"]:
		frappe.throw(
			_("Extension '{0}' is not an enabled extension for your user on PBX '{1}'.").format(
				extension, pbx
			)
		)

	# Verify selected phone number belongs to one of the configured phone fields on the document
	phone_fields = [f["fieldname"] for f in (cfg.get("phone_fields") or []) if f.get("fieldname")]
	doc_values = frappe.db.get_value(doctype, docname, phone_fields, as_dict=True) or {}
	doc_numbers = {
		str(doc_values.get(fn)).strip()
		for fn in phone_fields
		if doc_values.get(fn) is not None and str(doc_values.get(fn)).strip()
	}

	phone_number = str(phone_number or "").strip()
	if not phone_number or phone_number not in doc_numbers:
		frappe.throw(
			_("Selected phone number must come from the configured phone fields on {0} {1}.").format(
				doctype, docname
			)
		)

	# Validate Syrian mobile / landline and format to local 10-digit number
	local_number = validate_and_format_syria_local(phone_number)

	# Enforce Current Session / User Company and PBX Outbound Config prefix
	company = _get_current_user_company(frappe.session.user)
	if not company:
		frappe.throw(
			_("Cannot place call: No active Company is selected for your session.")
		)

	prefix = frappe.db.get_value("PBX Outbound Config", company, "prefix")
	if not prefix:
		frappe.throw(
			_("Cannot place call: No PBX Outbound Config found for Company '{0}'.").format(company)
		)

	dialed_number = f"{prefix.strip()}{local_number}"

	pbx_doc = frappe.get_doc("PBX Settings", pbx)
	if int(pbx_doc.disable or 0) == 1:
		frappe.throw(_("PBX '{0}' is currently disabled.").format(pbx))

	res = pbx_doc.make_call(extension, dialed_number)
	if not isinstance(res, dict) or res.get("errcode") != 0:
		errmsg = res.get("errmsg") if isinstance(res, dict) else _("No response from PBX")
		frappe.throw(_("PBX Call failed: {0}").format(errmsg))

	call_id = str(res.get("call_id") or "").strip()
	if not call_id:
		frappe.throw(_("PBX Call succeeded without returning a call_id."))

	outbound_doc = frappe.get_doc(
		{
			"doctype": "PBX Outbound Call",
			"call_id": call_id,
			"pbx": pbx,
			"company": company,
			"reference_doctype": doctype,
			"reference_name": docname,
			"user": frappe.session.user,
			"extension": extension,
			"original_number": phone_number,
			"dialed_number": dialed_number,
			"call_time": now_datetime(),
			"linked_to_cdr": 0,
		}
	)
	outbound_doc.insert(ignore_permissions=True)
	frappe.db.commit()

	return {
		"status": "success",
		"errcode": 0,
		"errmsg": res.get("errmsg", "SUCCESS"),
		"call_id": call_id,
		"outbound_call": outbound_doc.name,
		"dialed_number": dialed_number,
	}


@frappe.whitelist()
def update_outbound_call_note(outbound_call, note=""):
	"""Update the optional Note field on a PBX Outbound Call record."""
	if not outbound_call or not frappe.db.exists("PBX Outbound Call", outbound_call):
		frappe.throw(_("PBX Outbound Call '{0}' does not exist.").format(outbound_call))

	outbound_doc = frappe.get_doc("PBX Outbound Call", outbound_call)

	is_sys_mgr = "System Manager" in frappe.get_roles(frappe.session.user)
	if outbound_doc.user != frappe.session.user and not is_sys_mgr:
		frappe.throw(_("You are not allowed to update the note for this call."), frappe.PermissionError)

	frappe.has_permission(outbound_doc.reference_doctype, "read", outbound_doc.reference_name, throw=True)

	note_val = str(note).strip() if note is not None else ""
	frappe.db.set_value("PBX Outbound Call", outbound_doc.name, "note", note_val)
	frappe.db.commit()

	return {
		"status": "success",
		"outbound_call": outbound_doc.name,
		"note": note_val,
	}


@frappe.whitelist()
def get_linked_cdrs(doctype, docname, limit=20, offset=0):
	"""Return CDRs linked to (doctype, docname) grouped by call_id, with expandable leg details."""
	frappe.has_permission(doctype, "read", docname, throw=True)

	limit = max(1, min(cint(limit) or 20, 100))
	offset = max(0, cint(offset))

	params = {
		"doctype": doctype,
		"docname": docname,
		"limit": limit,
		"offset": offset,
	}

	total_row = frappe.db.sql(
		"""
		SELECT COUNT(DISTINCT COALESCE(NULLIF(call_id, ''), name)) AS total_calls
		FROM `tabPBX CDRs`
		WHERE related_doctype = %(doctype)s
		  AND related_doctype_id = %(docname)s
		""",
		params,
		as_dict=True,
	)
	total_calls = cint(total_row[0].total_calls) if total_row else 0
	if total_calls == 0:
		return {"total_calls": 0, "calls": [], "has_more": False}

	call_id_rows = frappe.db.sql(
		"""
		SELECT
			COALESCE(NULLIF(call_id, ''), name) AS group_key,
			MAX(STR_TO_DATE(cdr_time, '%%d/%%m/%%Y %%H:%%i:%%s')) AS latest_time,
			MAX(creation) AS latest_creation
		FROM `tabPBX CDRs`
		WHERE related_doctype = %(doctype)s
		  AND related_doctype_id = %(docname)s
		GROUP BY group_key
		ORDER BY latest_time DESC, latest_creation DESC
		LIMIT %(limit)s OFFSET %(offset)s
		""",
		params,
		as_dict=True,
	)

	group_keys = [r.group_key for r in call_id_rows]
	if not group_keys:
		return {"total_calls": total_calls, "calls": [], "has_more": False}

	legs = frappe.db.sql(
		"""
		SELECT
			cdr.name,
			cdr.pbx,
			cdr.company,
			cdr.cdr_id,
			cdr.call_id,
			COALESCE(NULLIF(cdr.call_id, ''), cdr.name) AS group_key,
			cdr.cdr_time,
			STR_TO_DATE(cdr.cdr_time, '%%d/%%m/%%Y %%H:%%i:%%s') AS parsed_time,
			cdr.call_type,
			cdr.call_from_number,
			cdr.call_from_name,
			cdr.call_to_number,
			cdr.call_to_name,
			cdr.disposition,
			cdr.duration,
			cdr.talk_duration,
			cdr.ring_duration,
			cdr.reason,
			ivr.department AS department
		FROM `tabPBX CDRs` cdr
		LEFT JOIN `tabPBX IVR` ivr
			ON cdr.company = ivr.company
			AND cdr.call_to_number = ivr.path
		WHERE cdr.related_doctype = %(doctype)s
		  AND cdr.related_doctype_id = %(docname)s
		  AND COALESCE(NULLIF(cdr.call_id, ''), cdr.name) IN %(group_keys)s
		ORDER BY parsed_time ASC, cdr.creation ASC
		""",
		{"doctype": doctype, "docname": docname, "group_keys": tuple(group_keys)},
		as_dict=True,
	)

	# Check if any of these call_ids were initiated via PBX Outbound Call
	outbound_map = {}
	if frappe.db.table_exists("PBX Outbound Call"):
		outbound_rows = frappe.get_all(
			"PBX Outbound Call",
			filters={"call_id": ["in", group_keys]},
			fields=["name", "call_id", "user", "extension", "dialed_number"],
		)
		for ob in outbound_rows:
			outbound_map[ob.call_id] = ob

	grouped = OrderedDict((gk, []) for gk in group_keys)
	for leg in legs:
		grouped[leg.group_key].append(leg)

	calls = []
	for gk, call_legs in grouped.items():
		if not call_legs:
			continue
		first_leg = call_legs[0]
		last_leg = call_legs[-1]

		departments = []
		for leg in call_legs:
			if leg.department and leg.department not in departments:
				departments.append(leg.department)

		final_to_num = str(last_leg.call_to_number or "")
		call_type = first_leg.call_type or ""
		if call_type == "Inbound" and len(final_to_num) != 3:
			final_disposition = "NO ANSWER"
		else:
			final_disposition = last_leg.disposition or ""

		total_duration = sum(cint(l.duration) for l in call_legs)
		total_talk_duration = sum(cint(l.talk_duration) for l in call_legs)

		ob = outbound_map.get(gk)
		calls.append(
			{
				"call_id": first_leg.call_id or gk,
				"pbx": first_leg.pbx,
				"company": first_leg.company,
				"call_type": call_type,
				"start_time": first_leg.cdr_time,
				"call_from_number": first_leg.call_from_number,
				"call_from_name": first_leg.call_from_name,
				"call_to_number": last_leg.call_to_number,
				"call_to_name": last_leg.call_to_name,
				"departments": " | ".join(departments),
				"disposition": final_disposition,
				"total_duration": total_duration,
				"total_talk_duration": total_talk_duration,
				"leg_count": len(call_legs),
				"app_initiated": bool(ob),
				"initiated_by": ob.user if ob else None,
				"outbound_call": ob.name if ob else None,
				"legs": [
					{
						"name": l.name,
						"cdr_id": l.cdr_id,
						"cdr_time": l.cdr_time,
						"call_from_number": l.call_from_number,
						"call_from_name": l.call_from_name,
						"call_to_number": l.call_to_number,
						"call_to_name": l.call_to_name,
						"department": l.department or "",
						"disposition": l.disposition,
						"duration": cint(l.duration),
						"talk_duration": cint(l.talk_duration),
						"ring_duration": cint(l.ring_duration),
						"reason": l.reason or "",
					}
					for l in call_legs
				],
			}
		)

	return {
		"total_calls": total_calls,
		"calls": calls,
		"has_more": (offset + len(calls)) < total_calls,
	}
