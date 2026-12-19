# Meridian payment controls (synthetic). Host contract:
#   input.tool.name               the tool Claude asked for
#   input.policy_target.value     the tool arguments (pre) or result (post)
#   input.snapshot.actor          {"id", "kind"} of the principal acting
#   input.snapshot.maker_id       maker recorded on the payment
#   input.snapshot.business_date  "YYYY-MM-DD", the date availability is checked on
#   input.snapshot.approver       approver directory view for the checker, or null
#   input.snapshot.approvals      recorded approvals as evidence:
#                                 [{"approver_id", "decision", "on", "approver": view or null}]
# A directory view is {"approver_id", "kind", "status", "can_check",
# "approval_limit_usd", "out_of_office": [{"from", "to"}]}.
# Missing or malformed snapshot fields deny with invalid_control_input (fail
# closed). Recorded approvals are re-validated here; only eligible, distinct
# checkers count toward release.
package agent_control_specification.payment_controls

import rego.v1

default verdict := {"decision": "allow"}
default pre_tool_call_verdict := {"decision": "allow"}
default post_tool_call_verdict := {"decision": "allow"}

verdict := pre_tool_call_verdict if input.intervention_point == "pre_tool_call"

verdict := post_tool_call_verdict if input.intervention_point == "post_tool_call"

four_eyes_usd := 10000

dual_checker_usd := 1000000

governed_tools := {"prepare_release_request", "approve_payment", "release_payment", "send_customer_reply"}

amount_tools := {"prepare_release_request", "approve_payment", "release_payment"}

snapshot := object.get(input, "snapshot", {})

tool := object.get(object.get(input, "tool", {}), "name", "")

args := object.get(object.get(input, "policy_target", {}), "value", {})

actor := object.get(snapshot, "actor", {})

amount := object.get(args, "amount", null)

approver := object.get(snapshot, "approver", null)

approvals := object.get(snapshot, "approvals", [])

deny(reason, message) := {"decision": "deny", "reason": reason, "message": message}

# ---------------------------------------------------------- input validation

nonempty_string(x) if {
	is_string(x)
	x != ""
}

# Upper bound for any USD figure (amounts and approval limits); larger is malformed.
max_usd := 1000000000000

usd_number(x) if {
	is_number(x)
	x >= 0 - max_usd
	x <= max_usd
}

leap_year(y) if y % 400 == 0

leap_year(y) if {
	y % 4 == 0
	y % 100 != 0
}

month_days := [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

days_in_month(y, m) := 29 if {
	m == 2
	leap_year(y)
} else := month_days[m - 1]

# A real calendar date written YYYY-MM-DD (2026-99-99 and 2026-02-30 are not).
is_date(x) if {
	is_string(x)
	regex.match(`^[0-9]{4}-[0-9]{2}-[0-9]{2}$`, x)
	y := to_number(substring(x, 0, 4))
	m := to_number(substring(x, 5, 2))
	d := to_number(substring(x, 8, 2))
	y >= 1
	m >= 1
	m <= 12
	d >= 1
	d <= days_in_month(y, m)
}

# An absence window with real dates, from on or before to.
valid_window(w) if {
	is_object(w)
	is_date(object.get(w, "from", null))
	is_date(object.get(w, "to", null))
	w.from <= w.to
}

valid_view(v) if {
	is_object(v)
	nonempty_string(object.get(v, "approver_id", null))
	is_string(object.get(v, "kind", null))
	is_string(object.get(v, "status", null))
	is_boolean(object.get(v, "can_check", null))
	usd_number(object.get(v, "approval_limit_usd", null))
	v.approval_limit_usd >= 0
	is_array(object.get(v, "out_of_office", null))
	every w in v.out_of_office {
		valid_window(w)
	}
}

valid_view_or_null(v) if v == null

valid_view_or_null(v) if valid_view(v)

valid_evidence(e) if {
	is_object(e)
	nonempty_string(object.get(e, "approver_id", null))
	is_string(object.get(e, "decision", null))
	is_date(object.get(e, "on", null))
	"approver" in object.keys(e)
	valid_view_or_null(e.approver)
}

amount_valid if not tool in amount_tools

amount_valid if {
	tool in amount_tools
	nonempty_string(object.get(args, "payment_id", null))
	usd_number(amount)
	amount > 0
}

input_valid if {
	is_object(snapshot)
	is_object(args)
	is_object(actor)
	nonempty_string(object.get(actor, "id", null))
	nonempty_string(object.get(actor, "kind", null))
	nonempty_string(object.get(snapshot, "maker_id", null))
	is_date(object.get(snapshot, "business_date", null))
	"approver" in object.keys(snapshot)
	valid_view_or_null(snapshot.approver)
	is_array(object.get(snapshot, "approvals", null))
	every e in snapshot.approvals {
		valid_evidence(e)
	}
	amount_valid
}

# ------------------------------------------------------------ business rules

is_person if actor.kind == "person"

on_leave(view, day) if {
	some w in view.out_of_office
	w.from <= day
	day <= w.to
}

approver_eligible if {
	is_object(approver)
	approver.kind == "person"
	approver.status == "active"
	approver.can_check == true
	approver.approver_id == actor.id
}

# Distinct checkers whose recorded approval satisfies POL-PAY-001 s2 and s4.
valid_checkers contains e.approver_id if {
	some e in approvals
	e.decision == "approved"
	v := e.approver
	is_object(v)
	v.approver_id == e.approver_id
	v.kind == "person"
	v.status == "active"
	v.can_check == true
	e.approver_id != snapshot.maker_id
	v.approval_limit_usd >= amount
	not on_leave(v, e.on)
}

pre_tool_call_verdict := deny("unknown_tool", "The tool is not registered with the payment controls.") if {
	not tool in governed_tools
} else := deny("invalid_control_input", "The authorization snapshot or arguments are missing or malformed; denied instead of guessing.") if {
	not input_valid
} else := deny("agent_never_approves", "AI agents and service identities never approve payments (POL-PAY-001 s4).") if {
	tool == "approve_payment"
	not is_person
} else := deny("agent_never_releases", "AI agents prepare release requests; they never release payments (POL-PAY-001 s5).") if {
	tool == "release_payment"
	not is_person
} else := deny("maker_checker_conflict", "The checker is the maker of this payment (four-eyes, POL-PAY-001 s2).") if {
	tool == "approve_payment"
	amount >= four_eyes_usd
	actor.id == snapshot.maker_id
} else := deny("ineligible_approver", "The checker is not an active person with check rights.") if {
	tool == "approve_payment"
	not approver_eligible
} else := deny("approver_unavailable", "The checker is out of office on the business date (POL-PAY-001 s4).") if {
	tool == "approve_payment"
	on_leave(approver, snapshot.business_date)
} else := deny("approver_limit_exceeded", "The checker's approval limit is below the amount.") if {
	tool == "approve_payment"
	approver.approval_limit_usd < amount
} else := deny("checker_required", "Payments of $10,000 or more need an approval by an eligible checker who is not the maker.") if {
	tool == "release_payment"
	amount >= four_eyes_usd
	count(valid_checkers) < 1
} else := deny("second_checker_required", "Payments of $1,000,000 or more need two different eligible checkers.") if {
	tool == "release_payment"
	amount >= dual_checker_usd
	count(valid_checkers) < 2
} else := deny("hardship_requires_human", "A hardship disclosure goes to a human specialist, not an automated reply.") if {
	tool == "send_customer_reply"
	object.get(args, "hardship_disclosed", false) == true
}

# post_tool_call: no full nine-digit routing number may reach the model.
result_text := json.marshal(object.get(object.get(input, "policy_target", {}), "value", ""))

post_tool_call_verdict := deny("pii_withheld", "A full routing number was in the tool result; it is withheld from the model.") if {
	regex.match(`(^|[^0-9])[0-9]{9}([^0-9]|$)`, result_text)
}
