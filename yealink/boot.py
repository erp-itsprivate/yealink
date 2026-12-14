# Copyright (c) 2026, ItsPrivate and contributors
# For license information, please see license.txt

import frappe


def extend_bootinfo(bootinfo):
	"""Attach enabled PBX Linked DocType configs to Desk bootinfo for generic form handling."""
	try:
		from yealink.yealink.doctype.pbx_linked_doctype.pbx_linked_doctype import get_enabled_linked_doctypes

		configs = get_enabled_linked_doctypes()
		bootinfo.yealink_linked_doctypes = {cfg["target_doctype"]: cfg for cfg in configs}
	except Exception:
		bootinfo.yealink_linked_doctypes = {}
