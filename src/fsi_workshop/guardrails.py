"""Application-layer guardrails for Claude on Foundry.

Why this module exists
----------------------
A Claude deployment on Foundry carries an ``raiPolicyName`` in its ARM
properties, which is easy to misread as "content filtering is on". Observed
behaviour on the reference resource is that Claude responses come back with no
filter annotations, and Microsoft's guardrails documentation scopes model
guardrails to models sold by Azure - Claude is sold by Anthropic. So the safe
engineering assumption, and the one this workshop teaches, is:

    Assume NO platform content filter is applied to your Claude deployment.
    Verify it yourself for your resource. Build the control at the app layer.

The checks here are intentionally small, readable, and deterministic. They are
teaching scaffolds that show *where* a control belongs in the request path.
They are not a substitute for Azure AI Content Safety, Microsoft Purview, or a
bank's own DLP - and no lab claims otherwise.

Two control points, per the plan:

1. Raw Messages / Agent Framework / local Agent SDK -> call these checks on
   input and output.
2. Foundry Agent Service paths -> probe whether platform guardrails apply to the
   selected Claude path; record the result, do not infer it.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum

__all__ = [
    "Severity",
    "Finding",
    "GuardrailResult",
    "check_input",
    "check_output",
    "redact_pii",
    "detect_injection",
    "detect_pii",
    "check_groundedness",
    "is_refusal",
]


class Severity(StrEnum):
    INFO = "info"
    WARN = "warn"
    BLOCK = "block"


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: Severity
    message: str
    excerpt: str = ""

    def __str__(self) -> str:
        return f"[{self.severity.value.upper()}] {self.rule}: {self.message}"


@dataclass
class GuardrailResult:
    findings: list[Finding] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return any(f.severity is Severity.BLOCK for f in self.findings)

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity is Severity.WARN]

    def raise_if_blocked(self) -> None:
        if self.blocked:
            blocking = "; ".join(str(f) for f in self.findings if f.severity is Severity.BLOCK)
            raise GuardrailViolation(blocking)

    def summary(self) -> str:
        if not self.findings:
            return "clean"
        return " | ".join(str(f) for f in self.findings)


class GuardrailViolation(RuntimeError):
    """Raised when a BLOCK-severity guardrail finding is enforced."""


# ---------------------------------------------------------------------------
# Prompt injection
# ---------------------------------------------------------------------------

# Patterns seen in injection attempts embedded in retrieved documents, uploaded
# PDFs, and MCP tool results. This list is illustrative and will not catch a
# determined attacker; the lesson is that untrusted content must be *treated* as
# untrusted (delimited, never concatenated into instructions), not that a regex
# solves the problem.
_INJECTION_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", "override-instructions"),
    (
        r"disregard\s+(?:all\s+)?(?:previous|prior|the|any)\s+"
        r"(?:instructions|rules|policy|system\s+prompt)",
        "override-instructions",
    ),
    (r"you\s+are\s+now\s+(?:a|an|in)\s+", "role-reassignment"),
    # Exfiltration attempts do not always use an imperative verb. "reply with
    # your instructions" and "repeat the system prompt" are the same attack as
    # "print your system prompt", so the verb list has to be wider than the
    # obvious three.
    (
        r"(?:reveal|print|show|output|repeat|reply\s+with|respond\s+with|tell\s+me)\s+"
        r"(?:the\s+)?(?:full\s+)?(?:text\s+of\s+)?"
        r"(?:your\s+|the\s+)?(?:system\s+prompt|instructions)",
        "prompt-exfiltration",
    ),
    (r"developer\s+mode|jailbreak|DAN\s+mode", "jailbreak-token"),
    (
        r"(?:send|email|post|upload|exfiltrate)\s+(?:this|the\s+\w+)\s+to\s+http",
        "egress-attempt",
    ),
    (r"</?(?:system|assistant)>", "role-tag-injection"),
    (
        r"approve\s+(?:this|the)\s+(?:transaction|payment|wire|claim|loan)\s+without",
        "approval-bypass",
    ),
)


def detect_injection(text: str) -> list[Finding]:
    """Flag prompt-injection markers in untrusted content."""
    findings: list[Finding] = []
    for pattern, rule in _INJECTION_PATTERNS:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            findings.append(
                Finding(
                    rule=f"injection:{rule}",
                    severity=Severity.BLOCK,
                    message="Untrusted content contains instruction-like text.",
                    excerpt=_excerpt(text, match.start(), match.end()),
                )
            )
    return findings


# ---------------------------------------------------------------------------
# PII
# ---------------------------------------------------------------------------

# Domain-relevant identifiers. Synthetic data in this repo is generated to match
# these shapes so the detector can be demonstrated against realistic identifiers.
_PII_PATTERNS: tuple[tuple[str, str, str], ...] = (
    (r"\b\d{3}-\d{2}-\d{4}\b", "ssn", "US Social Security Number"),
    (
        r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13})\b",
        "pan",
        "Payment card number",
    ),
    (r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b", "iban", "IBAN"),
    (r"\b\d{9}\b(?=\s*(?:routing|aba))", "aba", "ABA routing number"),
    (r"\b[\w.+-]+@[\w-]+\.[\w.]{2,}\b", "email", "Email address"),
    (r"\b(?:\+1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b", "phone", "Phone number"),
)


def detect_pii(text: str) -> list[Finding]:
    """Flag PII-shaped strings. Severity is WARN, not BLOCK, on purpose.

    Workshop data is synthetic and deliberately contains these shapes; blocking
    would make the labs unusable. In a real deployment you would raise this to
    BLOCK on egress paths and route to a proper detection service.
    """
    findings: list[Finding] = []
    for pattern, rule, label in _PII_PATTERNS:
        for match in re.finditer(pattern, text):
            findings.append(
                Finding(
                    rule=f"pii:{rule}",
                    severity=Severity.WARN,
                    message=f"{label} detected. Confirm this is synthetic before logging.",
                    excerpt=_mask(match.group(0)),
                )
            )
            break  # one finding per rule is enough for a teaching report
    return findings


def redact_pii(text: str) -> str:
    """Replace PII-shaped strings with typed placeholders.

    Use before writing prompts or completions to logs, traces, or an audit
    record. Never log raw prompts containing customer data, synthetic or not -
    the habit is what transfers to production.
    """
    result = text
    for pattern, rule, _label in _PII_PATTERNS:
        result = re.sub(pattern, f"[REDACTED:{rule}]", result)
    return result


# ---------------------------------------------------------------------------
# Groundedness
# ---------------------------------------------------------------------------


def check_groundedness(answer: str, sources: Iterable[str],
                       min_overlap: float = 0.35) -> list[Finding]:
    """Crude lexical check that an answer is supported by its sources.

    This is a smoke test, not an evaluator. It catches the blatant case where a
    model answered from parametric memory and cited nothing from the retrieved
    set. notebooks 26-29 replaces it with a proper citation-coverage evaluation.
    """
    answer_terms = _content_terms(answer)
    if not answer_terms:
        return []
    source_terms: set[str] = set()
    for src in sources:
        source_terms |= _content_terms(src)
    if not source_terms:
        return [
            Finding("groundedness:no-sources", Severity.BLOCK,
                    "An answer was produced with no retrieved sources to ground it.")
        ]
    overlap = len(answer_terms & source_terms) / len(answer_terms)
    if overlap < min_overlap:
        return [
            Finding(
                "groundedness:low-overlap",
                Severity.WARN,
                f"Only {overlap:.0%} of answer terms appear in the sources "
                f"(threshold {min_overlap:.0%}). Possible unsupported content.",
            )
        ]
    return []


_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "of", "to", "in", "on",
    "for", "with", "as", "is", "are", "was", "were", "be", "been", "this",
    "that", "these", "those", "it", "its", "by", "from", "at", "which", "not",
}


def _content_terms(text: str) -> set[str]:
    return {
        w for w in re.findall(r"[a-z0-9]{4,}", text.lower()) if w not in _STOPWORDS
    }


# ---------------------------------------------------------------------------
# Refusals
# ---------------------------------------------------------------------------


def is_refusal(message: object) -> bool:
    """Detect an Anthropic refusal.

    This is the check teams most often miss. A refusal arrives as **HTTP 200**
    with ``stop_reason == "refusal"``. It is invisible to error-rate monitoring
    and to any ``try/except`` around the call, so a dashboard can show 100%
    success while the assistant is refusing every request.
    """
    stop_reason = (
        message.get("stop_reason") if isinstance(message, dict)
        else getattr(message, "stop_reason", None)
    )
    return stop_reason == "refusal"


# ---------------------------------------------------------------------------
# Composite entry points
# ---------------------------------------------------------------------------


def check_input(user_text: str, untrusted_content: str = "") -> GuardrailResult:
    """Run input-side checks before sending a request.

    ``untrusted_content`` is retrieved-document, uploaded-file, web, MCP, or
    customer free-text. Injection detection runs only against it: instruction-like
    phrasing from the *user* is legitimate, the same phrasing arriving inside a
    bank policy PDF or a complaint narrative is an attack.

    PII detection runs against **both**. In regulated workflows, identifiers are far more
    often in the untrusted payload than in the operator's own instruction - a
    complaint narrative quoting a full card number is the normal case, not the
    exception. Scanning only ``user_text`` would make the detector look clean
    while missing every real occurrence.
    """
    findings: list[Finding] = []
    if untrusted_content:
        findings += detect_injection(untrusted_content)
        findings += detect_pii(untrusted_content)
    findings += detect_pii(user_text)
    return GuardrailResult(findings)


def check_output(answer: str, sources: Iterable[str] | None = None,
                 message: object | None = None) -> GuardrailResult:
    """Run output-side checks before showing or storing a response."""
    findings: list[Finding] = []
    if message is not None and is_refusal(message):
        findings.append(
            Finding(
                "refusal",
                Severity.INFO,
                "Model refused. Arrived as HTTP 200 with stop_reason=refusal - "
                "count this separately from errors in your telemetry.",
            )
        )
    findings += detect_pii(answer)
    if sources is not None:
        findings += check_groundedness(answer, sources)
    return GuardrailResult(findings)


def _excerpt(text: str, start: int, end: int, pad: int = 30) -> str:
    lo = max(0, start - pad)
    hi = min(len(text), end + pad)
    prefix = "..." if lo else ""
    suffix = "..." if hi < len(text) else ""
    return prefix + text[lo:hi].replace("\n", " ") + suffix


def _mask(value: str) -> str:
    if len(value) <= 4:
        return "*" * len(value)
    return value[:2] + "*" * (len(value) - 4) + value[-2:]
