# Copyright (c) 2026, ItsPrivate and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from yealink.api import get_linked_cdrs, get_make_call_context, make_outbound_call
from yealink.utils import normalize_syria_number, validate_and_format_syria_local


class TestPBXIntegration(FrappeTestCase):
	def test_syria_phone_validation_and_local_format(self):
		# Valid Syrian mobiles (09[3-9]XXXXXXX)
		self.assertEqual(validate_and_format_syria_local("00963937947943"), "0937947943")
		self.assertEqual(validate_and_format_syria_local("+963 994 519 787"), "0994519787")
		self.assertEqual(validate_and_format_syria_local("963968899102"), "0968899102")
		self.assertEqual(validate_and_format_syria_local("0951234567"), "0951234567")

		# Valid Syrian landlines with area code
		self.assertEqual(validate_and_format_syria_local("00963112136024"), "0112136024")
		self.assertEqual(validate_and_format_syria_local("+963213456789"), "0213456789")
		self.assertEqual(validate_and_format_syria_local("0411234567"), "0411234567")

		# Invalid mobile prefixes & bare 7-digit landlines
		for bad in ("0901234567", "0911234567", "0921234567", "2136024", "12345", "0191234567"):
			with self.assertRaises(frappe.ValidationError, msg=f"Should reject {bad}"):
				validate_and_format_syria_local(bad)

	def test_normalize_syria_number_uses_outbound_config_and_fallback(self):
		# Fallback strips 81/82 and leaves short numbers intact
		self.assertEqual(normalize_syria_number("810993224123"), "00963993224123")
		self.assertEqual(normalize_syria_number("820934935051"), "00963934935051")
		self.assertEqual(normalize_syria_number("81"), "81")
		self.assertEqual(normalize_syria_number("810"), "810")
		self.assertEqual(normalize_syria_number("0937947943"), "00963937947943")

		companies = frappe.get_all("Company", pluck="name", limit=1)
		if companies:
			company = companies[0]
			existing = frappe.db.exists("PBX Outbound Config", company)
			if not existing:
				cfg = frappe.get_doc({"doctype": "PBX Outbound Config", "company": company, "prefix": "83"})
				cfg.insert(ignore_permissions=True)
				try:
					self.assertEqual(normalize_syria_number("830937947943"), "00963937947943")
				finally:
					cfg.delete(ignore_permissions=True)
