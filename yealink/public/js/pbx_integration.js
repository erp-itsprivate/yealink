// Copyright (c) 2026, ItsPrivate and contributors
// For license information, please see license.txt

frappe.provide("yealink.pbx");

yealink.pbx._registered_doctypes = yealink.pbx._registered_doctypes || {};

yealink.pbx.format_duration = function (seconds) {
	const total = parseInt(seconds || 0, 10);
	if (!total || total <= 0) return "0s";
	const mins = Math.floor(total / 60);
	const secs = total % 60;
	if (mins === 0) return `${secs}s`;
	return `${mins}m ${secs}s`;
};

yealink.pbx.disposition_badge = function (disposition) {
	const d = (disposition || "").toUpperCase();
	let color = "gray";
	if (d === "ANSWERED") color = "green";
	else if (d === "NO ANSWER" || d === "FAILED") color = "red";
	else if (d === "BUSY") color = "orange";
	else if (d === "VOICEMAIL") color = "blue";
	return `<span class="indicator-pill ${color}">${frappe.utils.escape_html(disposition || "-")}</span>`;
};

yealink.pbx.type_badge = function (call_type, app_initiated) {
	const is_in = (call_type || "").toLowerCase() === "inbound";
	const color = is_in ? "blue" : "purple";
	const app_tag = app_initiated
		? ` <span class="badge" style="background: var(--bg-cyan); color: var(--text-on-cyan); font-size: 10px; margin-left: 4px;">App</span>`
		: "";
	return `<span class="indicator-pill ${color}">${frappe.utils.escape_html(call_type || "-")}</span>${app_tag}`;
};

yealink.pbx.render_calls_table = function (frm, state) {
	const field = frm.fields_dict.pbx_calls_log;
	if (!field || !field.$wrapper) return;

	const esc = frappe.utils.escape_html;
	const calls = state.calls || [];
	const total = state.total_calls || 0;

	let rows_html = "";
	if (calls.length === 0) {
		rows_html = `
			<tr>
				<td colspan="8" class="text-center text-muted" style="padding: 24px;">
					${__("No calls linked to this record yet.")}
				</td>
			</tr>`;
	} else {
		calls.forEach((call, idx) => {
			const row_id = `pbx-call-legs-${idx}`;
			const from_display = call.call_from_name && call.call_from_name !== call.call_from_number
				? `${esc(call.call_from_number)} <span class="text-muted">(${esc(call.call_from_name)})</span>`
				: esc(call.call_from_number || "-");
			const to_display = call.call_to_name && call.call_to_name !== call.call_to_number
				? `${esc(call.call_to_number)} <span class="text-muted">(${esc(call.call_to_name)})</span>`
				: esc(call.call_to_number || "-");
			const caller_info = call.initiated_by
				? `<div class="text-muted" style="font-size: 11px;">${__("By")}: ${esc(call.initiated_by)}</div>`
				: "";

			const legs_rows = (call.legs || [])
				.map((leg) => {
					const leg_to = leg.call_to_name && leg.call_to_name !== leg.call_to_number
						? `${esc(leg.call_to_number)} (${esc(leg.call_to_name)})`
						: esc(leg.call_to_number || "-");
					return `
						<tr>
							<td>${esc(leg.cdr_time || "-")}</td>
							<td>${esc(leg.call_from_number || "-")}</td>
							<td>${leg_to}</td>
							<td>${esc(leg.department || "-")}</td>
							<td>${yealink.pbx.disposition_badge(leg.disposition)}</td>
							<td>${yealink.pbx.format_duration(leg.duration)}</td>
							<td>${yealink.pbx.format_duration(leg.talk_duration)}</td>
							<td>${yealink.pbx.format_duration(leg.ring_duration)}</td>
						</tr>`;
				})
				.join("");

			rows_html += `
				<tr class="pbx-call-summary-row" data-target="${row_id}" style="cursor: pointer;">
					<td style="width: 28px; text-align: center;">
						<span class="pbx-expand-icon" style="display: inline-block; transition: transform 0.15s;">&#9656;</span>
					</td>
					<td style="white-space: nowrap;">${esc(call.start_time || "-")}</td>
					<td style="white-space: nowrap;">${yealink.pbx.type_badge(call.call_type, call.app_initiated)}${caller_info}</td>
					<td>${from_display}</td>
					<td>${to_display}</td>
					<td>${esc(call.departments || "-")}</td>
					<td style="white-space: nowrap;">${yealink.pbx.disposition_badge(call.disposition)}</td>
					<td style="white-space: nowrap;">
						${yealink.pbx.format_duration(call.total_duration)} /
						<strong>${yealink.pbx.format_duration(call.total_talk_duration)}</strong>
						<span class="text-muted" style="font-size: 11px; margin-left: 4px;">(${call.leg_count} ${call.leg_count === 1 ? __("leg") : __("legs")})</span>
					</td>
				</tr>
				<tr id="${row_id}" class="pbx-call-legs-row" style="display: none; background: var(--subtle-fg);">
					<td colspan="8" style="padding: 10px 16px;">
						<div style="font-size: 11px; margin-bottom: 6px;" class="text-muted">
							${__("Call ID")}: <code>${esc(call.call_id)}</code>
							${call.company ? ` &middot; ${__("Company")}: <strong>${esc(call.company)}</strong>` : ""}
						</div>
						<table class="table table-bordered table-condensed" style="margin-bottom: 0; font-size: 12px; background: var(--card-bg);">
							<thead>
								<tr>
									<th>${__("Time")}</th>
									<th>${__("From")}</th>
									<th>${__("To")}</th>
									<th>${__("Department")}</th>
									<th>${__("Disposition")}</th>
									<th>${__("Duration")}</th>
									<th>${__("Talk")}</th>
									<th>${__("Ring")}</th>
								</tr>
							</thead>
							<tbody>${legs_rows}</tbody>
						</table>
					</td>
				</tr>`;
		});
	}

	const load_more_html = state.has_more
		? `<div class="text-center" style="margin-top: 10px;">
				<button class="btn btn-default btn-xs pbx-load-more-btn">${__("Load More")}</button>
		   </div>`
		: "";

	field.$wrapper.html(`
		<div class="pbx-calls-container" style="margin-top: 8px;">
			<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
				<div class="text-muted" style="font-size: 13px;">
					${__("Total Calls")}: <strong>${total}</strong>
					${calls.length < total ? ` (${__("Showing {0} of {1}", [calls.length, total])})` : ""}
				</div>
				<button class="btn btn-default btn-xs pbx-refresh-calls-btn">
					${frappe.utils.icon("refresh", "xs")} ${__("Refresh")}
				</button>
			</div>
			<div style="overflow-x: auto;">
				<table class="table table-bordered table-hover" style="margin-bottom: 0; font-size: 13px;">
					<thead>
						<tr>
							<th style="width: 28px;"></th>
							<th>${__("Date / Time")}</th>
							<th>${__("Type")}</th>
							<th>${__("From")}</th>
							<th>${__("To")}</th>
							<th>${__("Department")}</th>
							<th>${__("Disposition")}</th>
							<th>${__("Duration / Talk")}</th>
						</tr>
					</thead>
					<tbody>${rows_html}</tbody>
				</table>
			</div>
			${load_more_html}
		</div>
	`);

	field.$wrapper.find(".pbx-call-summary-row").on("click", function () {
		const target_id = $(this).data("target");
		const $legs = field.$wrapper.find(`#${target_id}`);
		const $icon = $(this).find(".pbx-expand-icon");
		const visible = $legs.is(":visible");
		$legs.toggle(!visible);
		$icon.css("transform", visible ? "rotate(0deg)" : "rotate(90deg)");
	});

	field.$wrapper.find(".pbx-refresh-calls-btn").on("click", () => {
		yealink.pbx.load_calls(frm, true);
	});

	field.$wrapper.find(".pbx-load-more-btn").on("click", () => {
		yealink.pbx.load_calls(frm, false);
	});
};

yealink.pbx.load_calls = function (frm, reset) {
	const field = frm.fields_dict.pbx_calls_log;
	if (!field || !field.$wrapper || frm.is_new()) return;

	if (reset || !frm._pbx_calls_state) {
		frm._pbx_calls_state = { calls: [], total_calls: 0, has_more: false, offset: 0, limit: 20 };
		field.$wrapper.html(
			`<div class="text-muted" style="padding: 16px;">${__("Loading call history...")}</div>`
		);
	}

	const state = frm._pbx_calls_state;
	frappe.call({
		method: "yealink.api.get_linked_cdrs",
		args: {
			doctype: frm.doctype,
			docname: frm.docname,
			limit: state.limit,
			offset: state.offset,
		},
		callback(r) {
			const data = r.message || {};
			const new_calls = data.calls || [];
			state.calls = reset ? new_calls : state.calls.concat(new_calls);
			state.total_calls = data.total_calls || 0;
			state.has_more = Boolean(data.has_more);
			state.offset = state.calls.length;
			yealink.pbx.render_calls_table(frm, state);
		},
	});
};

yealink.pbx.open_make_call_dialog = function (frm) {
	frappe.call({
		method: "yealink.api.get_make_call_context",
		args: {
			doctype: frm.doctype,
			docname: frm.docname,
		},
		freeze: true,
		freeze_message: __("Checking PBX configuration..."),
		callback(r) {
			const ctx = r.message || {};
			if (!ctx.can_call) {
				frappe.msgprint({
					title: __("Cannot Make Call"),
					indicator: "red",
					message: ctx.reason || __("You are not authorized to make a PBX call."),
				});
				return;
			}

			const pbx_options = ctx.pbx_options || [];
			const phone_options = ctx.phone_options || [];
			const pbx_map = {};
			pbx_options.forEach((opt) => {
				pbx_map[opt.pbx] = opt;
			});

			const first_pbx = pbx_options[0];
			const phone_select_options = phone_options.map((p) => ({
				label: `${p.label} — ${p.number}`,
				value: p.number,
			}));

			const fields = [
				{
					fieldname: "pbx",
					fieldtype: "Select",
					label: __("PBX"),
					options: pbx_options.map((o) => o.pbx),
					default: first_pbx.pbx,
					reqd: 1,
					read_only: pbx_options.length === 1 ? 1 : 0,
					onchange() {
						const selected = d.get_value("pbx");
						const opt = pbx_map[selected];
						if (opt) {
							d.set_df_property("extension", "options", opt.extensions);
							d.set_value("extension", opt.default_extension);
						}
					},
				},
				{
					fieldname: "extension",
					fieldtype: "Select",
					label: __("Extension"),
					options: first_pbx.extensions,
					default: first_pbx.default_extension,
					reqd: 1,
				},
				{
					fieldname: "phone_number",
					fieldtype: "Select",
					label: __("Phone Number"),
					options: phone_select_options,
					default: phone_options[0].number,
					reqd: 1,
				},
			];

			if (ctx.company && ctx.prefix) {
				fields.push({
					fieldname: "company_info",
					fieldtype: "HTML",
					options: `<div class="text-muted" style="font-size: 12px; margin-top: 4px;">
						${__("Active Company")}: <strong>${frappe.utils.escape_html(ctx.company)}</strong>
						(${__("Prefix")}: <code>${frappe.utils.escape_html(ctx.prefix)}</code>)
					</div>`,
				});
			} else {
				const warn_msg = !ctx.company
					? __("No active Company is selected for your session. Calling will be blocked.")
					: __("No PBX Outbound Config prefix found for Company {0}. Calling will be blocked.", [
							ctx.company,
					  ]);
				fields.push({
					fieldname: "config_warning",
					fieldtype: "HTML",
					options: `<div class="alert alert-warning" style="margin-top: 8px; margin-bottom: 0;">${frappe.utils.escape_html(
						warn_msg
					)}</div>`,
				});
			}

			const d = new frappe.ui.Dialog({
				title: __("Make PBX Call"),
				fields,
				primary_action_label: __("Call"),
				primary_action(values) {
					frappe.call({
						method: "yealink.api.make_outbound_call",
						args: {
							pbx: values.pbx,
							extension: values.extension,
							doctype: frm.doctype,
							docname: frm.docname,
							phone_number: values.phone_number,
						},
						freeze: true,
						freeze_message: __("Initiating call..."),
						callback(res) {
							if (res.message && res.message.status === "success") {
								const call_info = res.message;
								let opened = false;
								const open_note = () => {
									if (opened) return;
									opened = true;
									yealink.pbx.open_call_note_dialog(call_info);
								};
								d.$wrapper.one("hidden.bs.modal", open_note);
								d.hide();
								frappe.show_alert({
									message: __(
										"Call initiated (Call ID: {0}) — Dialing {1}",
										[call_info.call_id, call_info.dialed_number]
									),
									indicator: "green",
								});
								setTimeout(open_note, 350);
							}
						},
					});
				},
			});

			d.show();
		},
	});
};

yealink.pbx.open_call_note_dialog = function (call_info) {
	if (!call_info || !call_info.outbound_call) return;

	const esc = frappe.utils.escape_html;
	const note_dialog = new frappe.ui.Dialog({
		title: __("Call Note"),
		static: true,
		fields: [
			{
				fieldname: "call_summary",
				fieldtype: "HTML",
				options: `<div class="text-muted" style="font-size: 12px; margin-bottom: 8px;">
					${__("Call ID")}: <code>${esc(call_info.call_id || "-")}</code>
					&middot; ${__("Dialed")}: <strong>${esc(call_info.dialed_number || "-")}</strong>
				</div>`,
			},
			{
				fieldname: "note",
				fieldtype: "Text",
				label: __("Note"),
				reqd: 0,
			},
		],
		primary_action_label: __("Save Note"),
		primary_action(values) {
			frappe.call({
				method: "yealink.api.update_outbound_call_note",
				args: {
					outbound_call: call_info.outbound_call,
					note: values.note || "",
				},
				freeze: true,
				freeze_message: __("Saving note..."),
				callback(r) {
					if (r.message && r.message.status === "success") {
						note_dialog.hide();
						frappe.show_alert({
							message: __("Call note saved."),
							indicator: "green",
						});
					}
				},
			});
		},
		secondary_action_label: __("Close"),
		secondary_action() {
			note_dialog.hide();
		},
	});

	note_dialog.show();
};

yealink.pbx.register_doctype = function (cfg) {
	if (!cfg || !cfg.target_doctype) return;
	frappe.boot.yealink_linked_doctypes = frappe.boot.yealink_linked_doctypes || {};
	frappe.boot.yealink_linked_doctypes[cfg.target_doctype] = cfg;
};

frappe.ui.form.on("*", {
	refresh(frm) {
		if (!frm || !frm.doctype || frm.is_new()) return;
		const configs = (frappe.boot && frappe.boot.yealink_linked_doctypes) || {};
		const live_cfg = configs[frm.doctype];
		if (!live_cfg) return;

		if (live_cfg.enable_make_call) {
			frm.add_custom_button(__("Make Call"), () => {
				yealink.pbx.open_make_call_dialog(frm);
			});
		}

		if (live_cfg.enable_cdr_tab && frm.fields_dict && frm.fields_dict.pbx_calls_log) {
			yealink.pbx.load_calls(frm, true);
		}
	},
});
