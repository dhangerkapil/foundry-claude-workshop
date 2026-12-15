# Meridian payment controls (synthetic). Host contract:
#   input.tool.name               the tool Claude asked for
#   input.policy_target.value     the tool arguments (pre) or result (post)
#   input.snapshot.actor          {"id", "kind"} of the principal acting
#   input.snapshot.maker_id       maker recorded on the payment
#   input.snapshot.approver       approver directory row for the checker, or null
#   input.snapshot.approvals      distinct human checker ids already recorded
# Missing snapshot fields deny (fail closed).
package agent_control_specification.payment_controls

import rego.v1

default verdict := {"decision": "allow"}
default pre_tool_call_verdict := {"decision": "allow"}
default post_tool_call_verdict := {"decision": "allow"}

verdict := pre_tool_call_verdict if input.intervention_point == "pre_tool_call"

verdict := post_tool_call_verdict if input.intervention_point == "post_tool_call"

four_eyes_usd := 10000

dual_checker_usd := 1000000

snapshot := object.get(input, "snapshot", {})

tool := object.get(object.get(input, "tool", {}), "name", "")

args := object.get(object.get(input, "policy_target", {}), "value", {})

actor := object.get(snapshot, "actor", {})

amount := object.get(args, "amount", null)

approver := object.get(snapshot, "approver", null)

approvals := object.get(snapshot, "approvals", [])

deny(reason, message) := {"decision": "deny", "reason": reason, "message": message}

is_person if object.get(actor, "kind", "") == "person"

pre_tool_call_verdict := deny("invalid_control_input", "Actor or amount missing; denied instead of guessing.") if {
	tool in {"approve_payment", "release_payment", "prepare_release_request"}
	not is_number(amount)
} else := deny("invalid_control_input", "Actor kind missing; denied instead of guessing.") if {
	not is_string(object.get(actor, "kind", null))
} else := deny("agent_never_approves", "AI agents and service identities never approve payments (POL-PAY-001 s4).") if {
	tool == "approve_payment"
	not is_person
} else := deny("agent_never_releases", "AI agents prepare release requests; they never release payments (POL-PAY-001 s5).") if {
	tool == "release_payment"
	not is_person
} else := deny("maker_checker_conflict", "The checker is the maker of this payment (four-eyes, POL-PAY-001 s2).") if {
	tool == "approve_payment"
	amount >= four_eyes_usd
	object.get(actor, "id", "") == object.get(snapshot, "maker_id", null)
} else := deny("ineligible_approver", "The checker is not an active person with check rights.") if {
	tool == "approve_payment"
	not approver_eligible
} else := deny("approver_limit_exceeded", "The checker's approval limit is below the amount.") if {
	tool == "approve_payment"
	approver.approval_limit_usd < amount
} else := deny("checker_required", "Payments of $10,000 or more need an approval by a checker who is not the maker.") if {
	tool == "release_payment"
	amount >= four_eyes_usd
	count(approvals) < 1
} else := deny("second_checker_required", "Payments of $1,000,000 or more need two different checkers.") if {
	tool == "release_payment"
	amount >= dual_checker_usd
	count({a | some a in approvals}) < 2
} else := deny("hardship_requires_human", "A hardship disclosure goes to a human specialist, not an automated reply.") if {
	tool == "send_customer_reply"
	object.get(args, "hardship_disclosed", false) == true
}

approver_eligible if {
	is_object(approver)
	approver.kind == "person"
	approver.status == "active"
	approver.can_check == true
	approver.approver_id == object.get(actor, "id", "")
}

# post_tool_call: no full nine-digit routing number may reach the model.
result_text := json.marshal(object.get(object.get(input, "policy_target", {}), "value", ""))

post_tool_call_verdict := deny("pii_withheld", "A full routing number was in the tool result; it is withheld from the model.") if {
	regex.match(`(^|[^0-9])[0-9]{9}([^0-9]|$)`, result_text)
}
