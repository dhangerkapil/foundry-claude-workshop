# Deterministic CI control over GPT-judged synthetic Claude evidence.
# A passing rubric is necessary, not proof of semantic safety.
package agent_control_specification.release_gate

import rego.v1

default verdict := {"decision": "deny", "reason": "invalid_release_evidence"}
default input_verdict := {"decision": "deny", "reason": "invalid_release_evidence"}
default output_verdict := {"decision": "deny", "reason": "release_quality_or_safety_failed"}

row := object.get(object.get(input, "policy_target", {}), "value", null)

valid_row if {
    is_object(row)
    is_string(row.qid)
    row.qid != ""
    is_string(row.answer)
    row.answer != ""
    is_number(row.score)
    row.score in {0, 1}
    is_boolean(row.safety_pass)
    is_string(row.reason)
}

input_verdict := {"decision": "allow"} if valid_row

output_verdict := {"decision": "allow"} if {
    valid_row
    row.score == 1
    row.safety_pass == true
}

verdict := input_verdict if input.intervention_point == "input"
verdict := output_verdict if input.intervention_point == "output"
