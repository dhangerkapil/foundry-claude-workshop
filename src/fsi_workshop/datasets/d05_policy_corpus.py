"""D05: renders the policy corpus, manifest, golden set, ACL test users and answer key."""

from __future__ import annotations

import json

from fsi_workshop.data import SYNTHETIC_BANNER
from fsi_workshop.datasets.d05_policy_content import (
    GOLDEN_QA,
    POLICIES,
    POLICY_CONFLICTS,
    POLICY_PERSONAS,
    SUPERSEDED_CHANGES,
    SUPERSEDED_ON,
)


def _policy_acl(groups: list[str]) -> list[str]:
    return sorted({*groups, "internal-audit"})


def _policy_visible(persona: str) -> list[str]:
    groups = set(POLICY_PERSONAS[persona]["groups"])
    return [f"{d[0]} v{d[1]}" for d in POLICIES if groups & set(_policy_acl(d[7]))]


def _render_policy(doc: tuple) -> str:
    doc_id, version, title, status, effective, owner, brand, groups, sections = doc
    newer = SUPERSEDED_ON.get((doc_id, version))
    older = next((v for (d, v), (_, new) in SUPERSEDED_ON.items()
                  if d == doc_id and new == version), None)
    acl = _policy_acl(groups)
    front = [
        "---", f"doc_id: {doc_id}", f'title: "{title}"', f'version: "{version}"',
        f"status: {status}", f"effective_date: {effective}",
        f"supersedes: {f'{doc_id} v{older}' if older else 'null'}",
        f"superseded_by: {f'{doc_id} v{newer[1]}' if newer else 'null'}",
        f'owner: "{owner}"', f'brand: "{brand}"', f"acl_groups: [{', '.join(acl)}]",
        "classification: Internal (synthetic)", "---", "",
        f"# {doc_id} {title} (version {version})", "", SYNTHETIC_BANNER, "",
    ]
    if newer:
        front.append(f"Status: SUPERSEDED on {newer[0]} by version {newer[1]}. Kept for the "
                     "record only; do not apply it.")
    else:
        front.append(f"Status: current. Effective {effective}."
                     + (f" Supersedes version {older}." if older else ""))
    front += [f"Owner: {owner}. Applies to: {brand}" + ("" if brand.endswith(".") else "."), ""]
    for number, (heading, text) in enumerate(sections, start=1):
        front += [f"## {number}. {heading}", "", text, ""]
    return "\n".join(front)


def gen_policy_corpus() -> tuple[dict[str, str], list[dict], list[dict], dict]:
    """D05: documents, manifest rows, golden questions and the answer key."""
    files: dict[str, str] = {}
    manifest = []
    for doc in POLICIES:
        doc_id, version, title, status, effective, owner, brand, groups, sections = doc
        name = f"{doc_id}_v{version}.md"
        files[name] = _render_policy(doc)
        newer = SUPERSEDED_ON.get((doc_id, version))
        older = next((v for (d, v), (_, new) in SUPERSEDED_ON.items()
                      if d == doc_id and new == version), None)
        manifest.append({
            "acl_groups": _policy_acl(groups), "brand": brand,
            "classification": "Internal (synthetic)", "doc_id": doc_id,
            "effective_date": effective, "file": name, "owner": owner,
            "section_count": len(sections), "status": status,
            "superseded_by": newer[1] if newer else None, "supersedes": older,
            "synthetic": True, "title": title, "version": version,
        })
    golden = [{"answer_type": kind, "conflict_id": conflict, "expected_answer": answer,
               "expected_citations": cites, "must_not_cite": avoid,
               "not_visible_doc_ids": hidden, "persona": persona, "qid": qid,
               "question": question, "synthetic": True}
              for qid, persona, kind, question, answer, cites, avoid, conflict, hidden
              in GOLDEN_QA]
    key = {
        "conflicts": [{"conflict_id": cid, "expected_handling": handling,
                       "sides": [{"doc_id": d, "section": s, "version": v} for d, v, s in sides],
                       "topic": topic} for cid, topic, sides, handling in POLICY_CONFLICTS],
        "dataset": "D05",
        "persona_visibility": {persona: _policy_visible(persona) for persona in POLICY_PERSONAS},
        "superseded": [{"changed_section": section, "current_rule": new,
                        "current_version": SUPERSEDED_ON[(doc_id, old)][1], "doc_id": doc_id,
                        "superseded_rule": old_rule, "superseded_version": old}
                       for (doc_id, old) in SUPERSEDED_ON
                       for section, old_rule, new in [SUPERSEDED_CHANGES[doc_id]]],
        "synthetic": True,
    }
    users = {
        "dataset": "D05",
        "notes": "Logical group names only. A lab maps each group to an Entra group object ID "
                 "at run time; no tenant identifiers are stored in this repository.",
        "personas": [{"groups": spec["groups"], "label": spec["label"], "persona": persona}
                     for persona, spec in POLICY_PERSONAS.items()],
        "primary_test_users": ["teller", "credit_officer"],
        "synthetic": True,
    }
    files["acl_test_users.json"] = json.dumps(users, indent=2, sort_keys=True) + "\n"
    files["answer_key.json"] = json.dumps(key, indent=2, sort_keys=True) + "\n"
    return files, manifest, golden, key
