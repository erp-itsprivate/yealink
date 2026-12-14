# Copyright (c) 2026, ItsPrivate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

OUTBOUND_PREFIXES_CACHE_KEY = "yealink:outbound_prefixes"
DEFAULT_OUTBOUND_PREFIXES = ("81", "82")


class PBXOutboundConfig(Document):
	def validate(self):
		self.prefix = (self.prefix or "").strip()
		if not self.prefix or not self.prefix.isdigit():
			frappe.throw(_("Prefix must contain digits only (e.g. 81 or 82)."))

	def on_update(self):
		clear_outbound_prefixes_cache()

	def on_trash(self):
		clear_outbound_prefixes_cache()


def clear_outbound_prefixes_cache():
	frappe.cache.delete_value(OUTBOUND_PREFIXES_CACHE_KEY)


def get_outbound_prefixes():
	"""Return cached list of configured outbound prefixes sorted longest-first, falling back to ('81', '82')."""
	cached = frappe.cache.get_value(OUTBOUND_PREFIXES_CACHE_KEY)
	if cached is not None:
		return cached

	prefixes = []
	if frappe.db.table_exists("PBX Outbound Config"):
		rows = frappe.get_all("PBX Outbound Config", pluck="prefix")
		prefixes = sorted({p.strip() for p in rows if p and p.strip()}, key=len, reverse=True)

	if not prefixes:
		prefixes = list(DEFAULT_OUTBOUND_PREFIXES)

	frappe.cache.set_value(OUTBOUND_PREFIXES_CACHE_KEY, prefixes)
	return prefixes
