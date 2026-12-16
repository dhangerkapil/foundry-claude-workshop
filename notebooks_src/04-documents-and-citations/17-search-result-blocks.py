#%% md
# 17 - Search result blocks, and the citations-on-user-text 400

**Duration** 20 minutes | **Tier** Core | **Path** Search-result content blocks

## What you will learn

1. How to pass retrieved snippets as native `search_result` blocks.
2. Why API version `2026-10-21` rejects a `citations` array on user text.
3. How to capture the observed behavior as evidence.

## Example scenario

A filing-review PoC wants RAG snippets with source names, and citations that point back to them.

All snippets are synthetic.

#%% md
## 1. Matrix check

The matrix marks search-result-blocks as native on both hosting versions (an earlier "conflict" row is closed). The notebook still prints what the endpoint returns, because the response shape matters to downstream code.

REJECTED: trusting the matrix row without a live call, because a deployment can lag the documentation.

This probe uses the shape accepted by the endpoint: a string `source`, a required `title`, and `content` as an array of text blocks.

#%% code
import os
import sys
from pathlib import Path

REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT:
        raise RuntimeError("Could not locate the repo root from this notebook.")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
os.environ.pop("ANTHROPIC_API_KEY", None)

from fsi_workshop.clients import workshop_client
from fsi_workshop.telemetry import timed
from fsi_workshop.thinking import output_cap, thinking_off

client, model, cfg = workshop_client("small")
print(f"role 'small' resolves to deployment : {model.deployment}")

#%% code
search_block = {
    "type": "search_result",
    "source": "synthetic_filings_index",
    "title": "Meridian Bancorp synthetic risk excerpt",
    "content": [{"type": "text", "text": "Meridian reports elevated operational risk from legacy core-banking integration and third-party payment processors."}],
}
# Citations on a search_result are opt-in: without "citations": {"enabled": true}
# the model can only cite in prose, and the text blocks carry citations=None.
cited_block = {**search_block, "citations": {"enabled": True}}
try:
    with timed() as t:
        msg = client.messages.create(
            model=model.deployment,
            max_tokens=output_cap(model, 500),
            **thinking_off(model),
            messages=[{"role": "user", "content": [
                cited_block,
                {"type": "text", "text": "Using only the search result, state the main operational risk and cite the source if citations are returned."},
            ]}],
        )
    print(f"search-result block accepted: YES stop_reason={msg.stop_reason} latency_ms={t['ms']:.0f}")
    native = []
    for block in msg.content:
        print(f"type={block.type}")
        if block.type == "text":
            print(block.text)
            cites = getattr(block, "citations", None) or []
            print(f"citations={cites}")
            native += [c for c in cites if getattr(c, "type", None) == "search_result_location"]
    if msg.stop_reason != "end_turn":
        print(f"CHECK: the answer is incomplete (stop_reason={msg.stop_reason}); do not judge citations on it")
    elif native:
        print(f"PASS: {len(native)} native search_result_location citation(s) point back to the search result")
    else:
        print("CHECK: no native search_result_location citation was returned; a source named in prose is not a citation")
except Exception as exc:
    print("search-result block accepted: NO")
    print(f"observed error type: {type(exc).__name__}")
    print(str(exc)[:1200])

#%% md
## 2. The negative cell: citations on user text

`anthropic` 2.x sends `anthropic-version: 2026-10-21`. Under that version the API rejects a non-empty `citations` array on a user `text` block, including inside a `search_result`. Code that echoes a previous answer's citations back into the next user turn worked under `2023-06-01` and now gets HTTP 400. Citations are something Claude returns, not something you send.

Two small requests with an otherwise valid citation: the cited `search_result` is in the same request, the location covers its whole content (`start_block_index` 0, exclusive `end_block_index` 1) and `cited_text` is the full block text. The only thing wrong is *where* the citation sits. The first request uses the SDK's default API version. The cell reads the service's own error message and reports PASS only when it refuses citations on user content outright; a 400 that validates a citation field (range, index, cited text) or names something else is reported as CHECK (inconclusive), never as the lesson. The second request is a control that pins the historical `2023-06-01` version on the identical body. The cell claims a version contrast only when the default request gets the intended rejection *and* the control is accepted; any other combination is reported as not established.

#%% code
from anthropic import BadRequestError

SEARCH_TEXT = search_block["content"][0]["text"]
echoed_text = {
    "type": "text",
    "text": "Earlier you said Meridian reports elevated operational risk.",
    "citations": [{
        "type": "search_result_location",
        "source": search_block["source"],
        "title": search_block["title"],
        "cited_text": SEARCH_TEXT,
        "search_result_index": 0,  # the first search_result block in this request
        "start_block_index": 0,
        "end_block_index": 1,  # exclusive: covers the one content block
    }],
}
body = dict(
    model=model.deployment,
    max_tokens=output_cap(model, 50),
    **thinking_off(model),
    messages=[{"role": "user", "content": [
        search_block, echoed_text, {"type": "text", "text": "Reply OK."},
    ]}],
)


FIELD_ERRORS = ("start_block_index", "end_block_index", "cited_text", "search_result_index",
                "greater than", "out of range", "does not match", "not found")
PROHIBITION = ("user", "role", "not allowed", "not permitted", "not supported", "cannot", "may not")


def service_message(exc: BadRequestError) -> str:
    """The service's own error message (structured body), not the SDK's wrapper text."""
    body = exc.body if isinstance(exc.body, dict) else {}
    err = body.get("error", body)
    return str(err.get("message", "") if isinstance(err, dict) else err) or str(exc)


def classify(exc: BadRequestError) -> str:
    """'intended' only for the citations-on-user-text prohibition; everything else is 'other'."""
    msg = service_message(exc).lower()
    if exc.status_code != 400 or "citation" not in msg:
        return "other"
    if any(term in msg for term in FIELD_ERRORS):
        return "other"  # a citation was validated (range, index, text), so it was not refused outright
    return "intended" if any(term in msg for term in PROHIBITION) else "other"


def attempt(label: str, **extra) -> tuple[str, str]:
    try:
        client.messages.create(**body, **extra)
        return "accepted", ""
    except BadRequestError as exc:
        msg = service_message(exc)
        print(f"{label}: HTTP {exc.status_code}: {msg[:300]}")
        return classify(exc), msg


sdk_version = client.default_headers.get("anthropic-version", "<unset>")
print(f"SDK default anthropic-version: {sdk_version}")
first, _ = attempt(f"default ({sdk_version})")
if first == "intended":
    print("PASS: HTTP 400 naming the citations on user text (the intended rejection)")
elif first == "accepted":
    print("CHECK: citations on user text were accepted; record the date and API version")
else:
    print("CHECK (inconclusive): a 400 for a different reason, such as citation field validation;")
    print("fix the fixture or read the message above before drawing a conclusion")

print()
print("Control: identical body pinned to anthropic-version 2023-06-01")
control, _ = attempt("control (2023-06-01)", extra_headers={"anthropic-version": "2023-06-01"})
print(f"control outcome: {control}")
if first == "intended" and control == "accepted":
    print("Version contrast shown: the same body is accepted under 2023-06-01 and refused under the default.")
else:
    print("Version contrast not established by this run (it needs the intended rejection above and an")
    print("accepted control); the default-version result stands or falls on its own message.")

#%% md
## What this notebook did not cover

It did not build a retriever. If search-result blocks are rejected, the workaround is to pass retrieved snippets as normal text with source metadata and verify quotes manually or use document citations where supported.

## Primary sources

- Anthropic search result blocks documentation
- Anthropic Messages API reference - content block types
- Anthropic API versioning - `2026-10-21` changes
- config/compatibility.yaml - search-result-blocks row
