# Copyright (c) 2025, ItsPrivate and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

logger_exception = frappe.logger("Yealink.error", allow_site=True, file_count=50)
logger_exception.setLevel(20)


class PBXUser(Document):
	def validate(self):
		duplicate = frappe.db.exists(
			"PBX User",
			{
				"pbx_user": self.pbx_user,
				"pbx": self.pbx,
				"name": ["!=", self.name],
			},
		)
		if duplicate:
			frappe.throw(
				_("PBX User already exists for User {0} on PBX {1}.").format(self.pbx_user, self.pbx)
			)

		default_count = 0
		for ext in self.user_exts or []:
			if ext.disabled and ext.is_default:
				frappe.throw(_("You can't deactivate the default Extension."))
			if ext.is_default:
				default_count += 1

		if default_count > 1:
			frappe.throw(_("You can't set multiple default Extensions."))
