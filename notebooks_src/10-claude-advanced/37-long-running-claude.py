#%% md
# 37 - Long-running Claude: compaction, task budgets, threads and effort

**Duration** 45 minutes | **Tier** Core | **Path** Claude advanced

[![capability: compaction](https://img.shields.io/badge/compaction-beta-steelblue)](../docs/compatibility.md)
[![capability: task budgets](https://img.shields.io/badge/task%20budgets-beta-steelblue)](../docs/compatibility.md)
[![capability: message threads](https://img.shields.io/badge/message%20threads-beta-steelblue)](../docs/compatibility.md)
[![capability: per-message effort](https://img.shields.io/badge/per--message%20effort-beta-steelblue)](../docs/compatibility.md)
**Accepted on 17 December 2026.** The long case ran on Claude Haiku 5.5 with pacing at 50,000 input tokens per minute. It did not trigger server compaction. The 200,000-token-per-minute path remains unverified. See the [earlier feature probes](../docs/probes/2026-12-15-long-running-claude.md).

## What you will learn

- Compare a baseline with server-side compaction enabled (`compact-2026-01-12`). Distinguish a request below the trigger from a billed compaction iteration in `usage.iterations`.
- Give Claude a task budget (`task-budgets-2026-03-13`) for a covenant memo and explain how it differs from `max_tokens`.
- Change effort for one turn with a per-message effort system message, without editing the top-level request.
- Keep a review conversation on the server with a message thread and explain why the request shrinks but the bill does not.
- Recognise the combinations Microsoft Foundry refuses, and the error each returns.

## Example scenario and your role

You are a credit officer at Meridian Financial Group working scenario S04, credit memo and covenant monitoring. A relationship manager has sent six synthetic loan packets, the 10-K risk-factor extract, the credit policies and a deposit-account extract for covenant monitoring. Your review conversation runs long: it re-reads the case file, asks follow-up questions and ends in a covenant memo. Claude prepares evidence and a draft; the credit decision stays with you and the credit committee.

## Architecture and accessible text equivalent

```mermaid
flowchart LR
    F[Synthetic S04 case file: 10-K extract, credit policies, six loan packets, account extract] --> N[Notebook on your machine]
    N -->|BudgetGuard check before every call| G[Local cost ceiling]
    N -->|Entra ID, beta headers| C[Claude Haiku 5.5 on Microsoft Foundry]
    C -->|compaction block, usage iterations| N
    C -.->|thread kept for minutes| T[Server-held message thread]
    N --> M[Draft covenant memo for the credit officer]
```

The notebook selects either the loan applications, tax returns and credit policy or the full case file locally and checks a cost ceiling before every request. It calls Claude on your Foundry resource over TLS with an Entra ID token and the beta headers each step needs. Compaction returns a summary block that the notebook keeps in its own copy of the conversation. A message thread holds the conversation on the service for a few minutes, so later requests carry only new messages. The output is a draft memo for a human credit officer. The diagram carries no information that is absent from this description.

## Prerequisites and cost ceiling

- Complete [setup](../00-setup/README.md) and notebooks 18 (effort) and 20 (prompt caching).
- A `small` role in `config/models.yaml` mapped to a Claude Haiku 5.5 deployment, with its prices.
- **Ceiling: USD 0.20 per learner per run**, enforced by `BudgetGuard` (at most 20 requests). Before each request the notebook reserves a conservative cost for every iteration it can bill (a compaction pass and the answer, each priced on its own prompt size and each at the request's full `max_tokens` of output, because the summarising pass is capped only by `max_tokens`), holds that reservation while the request is in flight, and afterwards replaces it with the exact billed cost of every iteration. A request the service rejects (HTTP 4xx) releases its reservation; a timeout, server error or interrupted stream keeps it, because the work may have been billed. Automatic retries are off, and a client middleware (`AttemptGate`) counts every HTTP attempt against the request ceiling before it is sent, including a failed one and a message-thread replay, so rerunning cells cannot exceed the ceiling. On a 429, stop and check shared capacity with the facilitator. The notebook budgets each cacheable pass at the higher of the normal, cache-write and cache-read rates. With the full file, the 2026-12-15 probe measured a compacted first turn at about USD 0.016 (the summarising pass and the answer each read the full file) and the next turn at about USD 0.009, which itself compacted again. The full run's measured cost goes in the run sheet once validated. On Sonnet 5.5 the same lab costs about twenty times more; keep the `small` role.

## Data classification

The classroom path uses only application files, tax returns and the credit policy from `data/synthetic/loan_packets/`. The full path adds the remaining evidence. Every file used is synthetic Public data generated by `src/fsi_workshop/generate_data.py`: `data/synthetic/meridian_10k_risk_factors.md`, the `POL-CRD-*` credit policies in `data/synthetic/policy_corpus/`, `data/synthetic/loan_packets/` (without its answer key, which is grading material) and the first 120,000 characters of `data/synthetic/accounts_transactions.jsonl`. Meridian Financial Group is fictional. No real customer data is used or required.

## Environment variables and authentication

| Variable | Purpose | Required |
|---|---|---|
| `FSI_WORKSHOP_MODELS_CONFIG` | Optional replacement for the gitignored `config/models.yaml` (deployment roles and prices) | Optional |
| `AZURE_TENANT_ID` | Pins the shared Azure CLI credential to the workshop tenant | Required for a tenant-specific workshop |
| `AZURE_CONFIG_DIR` | Azure CLI profile holding your existing sign-in | Optional |
| `ANTHROPIC_FOUNDRY_RESOURCE`, `ANTHROPIC_FOUNDRY_BASE_URL` | SDK locator variables; the configured base URL takes precedence | Optional; do not set both |
| `ANTHROPIC_FOUNDRY_API_KEY`, `ANTHROPIC_API_KEY` | Key credentials; the shared client refuses to start if one is set | Must be unset |

The lab uses Entra ID only, through the shared refreshing token provider in `fsi_workshop.clients`. There are no API keys.

## Minimum live path and safe stop point

Steps 1 to 3 are the minimum live path. **Safe stop after step 3** when you have compared three turns with the beta off and on. Only a returned compaction block and a billed summarising iteration establish that compaction actually ran. Steps 4 to 7 add task budgets, per-message effort, mid-conversation system messages and threads; step 8 is the negative tests.

#%% code
import os
import sys
from pathlib import Path

REPO_ROOT = Path.cwd()
while not (REPO_ROOT / "src" / "fsi_workshop").exists():
    if REPO_ROOT.parent == REPO_ROOT:
        raise RuntimeError("Could not locate the repository root from this notebook.")
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
os.environ.pop("ANTHROPIC_API_KEY", None)

from fsi_workshop.budget import BudgetGuard, OtpmPacer
from fsi_workshop.clients import workshop_client
from fsi_workshop.long_running import (
    BETA_COMPACTION,
    BETA_PER_MESSAGE_EFFORT,
    BETA_TASK_BUDGET,
    BETA_THREADS,
    COMPACTION_MIN_TRIGGER,
    DEFAULT_LEDGER_CHARS,
    LONG_CONTEXT_PRICE_LINE,
    AttemptGate,
    TurnPacer,
    append_reply,
    credit_case_documents,
    credit_case_text,
    expect_rejection,
    guarded_call,
    has_compaction,
    reply_text,
    request_passes,
    text_token_bound,
    transcript_token_bound,
)
from fsi_workshop.thinking import ADAPTIVE_HEADROOM_TOKENS

client, model, cfg = workshop_client("small")
guard = BudgetGuard(max_usd=0.20, max_requests=20, label="nb37-long-running")
# No automatic retries, and AttemptGate counts every HTTP attempt (including a thread
# replay) against the request ceiling before it is sent, even one that then fails.
client = client.with_options(max_retries=0, middleware=[AttemptGate(guard)])
pacer = TurnPacer()
ledger = []
print(f"role 'small' resolves to deployment: {model.deployment}")
print(f"run ceiling: USD {guard.max_usd:.2f}, {guard.max_requests} requests")

#%% md
## Step 1: size the case file

The reference Haiku deployment allows 50,000 uncached input tokens per minute (ITPM). Even one cold prompt over the minimum 50,000-token trigger is too large. A summarising pass and an answering pass can each read the whole file. Sleeping cannot make that first request fit.

- **Classroom path.** Below 200,000 ITPM, keep the six applications, available tax returns and the credit policy. The beta is live but expect zero compaction passes. Use the dated [probe](../docs/probes/2026-12-15-long-running-claude.md) to examine a real compaction receipt separately.
- **Full path.** At 200,000 ITPM or more, include the complete packets, risk extract, policies and account lines. This allows two prompts of up to 100,000 tokens. The free `count_tokens` check verifies the file crosses the trigger and stays below Haiku's long-context price tier.

A five-minute cache breakpoint marks the repeated case text. The pacer assumes a cache miss on every turn and allows for every possible pass and the requested output cap. Facilitators should expect several pauses of up to about a minute each. Keep the kernel running. Demonstrate once per shared deployment or stagger groups on separate capacity. Each kernel sees only its own traffic.

Expect one line per document, a path label and the measured input count.

#%% code
if not model.tpm or not model.otpm:
    raise ValueError("Set the small deployment's tpm (ITPM) and otpm in config/models.yaml.")
CLASSROOM = model.tpm < 2 * LONG_CONTEXT_PRICE_LINE
LEDGER_CHARS = 0 if CLASSROOM else DEFAULT_LEDGER_CHARS
docs = credit_case_documents(ledger_chars=LEDGER_CHARS, classroom=CLASSROOM)
case_text = credit_case_text(ledger_chars=LEDGER_CHARS, classroom=CLASSROOM)
print("Classroom path, below trigger" if CLASSROOM else "Full path, above trigger")
counted = client.messages.count_tokens(
    model=model.deployment, messages=[{"role": "user", "content": case_text}]
).input_tokens
for name, text in docs:
    print(f"{name:<62} {len(text):>8,} chars")
print(f"case file: {len(case_text):,} chars, {counted:,} input tokens")
if CLASSROOM and counted >= min(model.tpm, COMPACTION_MIN_TRIGGER) - 15_000:
    raise RuntimeError("Insufficient ITPM for the classroom case plus follow-up turns. Check pool size.")
if not CLASSROOM and not COMPACTION_MIN_TRIGGER < counted < LONG_CONTEXT_PRICE_LINE:
    raise RuntimeError(
        f"case file is {counted:,} tokens; this lab needs {COMPACTION_MIN_TRIGGER:,} to {LONG_CONTEXT_PRICE_LINE:,}. "
        f"Change LEDGER_CHARS at the top of this cell (now {LEDGER_CHARS:,}; lower it if the file is too large, "
        "raise it if too small) and rerun this cell."
    )

SYSTEM = (
    "You are a credit analyst assistant at Meridian Financial Group. All data is synthetic. "
    "Answer from the case file only, cite the packet ID for every figure, and keep answers short. "
    "You prepare drafts; the credit officer decides."
)
QUESTIONS = [
    "List each loan packet ID with its borrower and requested amount, one line each.",
    "Which packet has the weakest debt-service coverage, and by how much does it miss policy? Two sentences.",
    "Draft a three-bullet covenant watch note for that borrower.",
]

#%% md
## Step 2: the baseline, a long conversation without compaction

Every stateless request resends the case. Put the cache breakpoint before the changing questions. Watch `cache_write`, `cache_read` and ordinary `input` across the three turns. A miss is valid and costs more than a hit.

#%% code
# This lab keeps adaptive thinking on, because effort (which steers thinking) is part of the
# lesson, so a thinking block can arrive before the answer and spend max_tokens. Each cap is the
# visible answer plus fsi_workshop.thinking's adaptive headroom, and every reservation below uses
# the same cap, so the guard is checked at what is actually sent.
ANSWER_CAP = OtpmPacer.cap(model, 800 + ADAPTIVE_HEADROOM_TOKENS)
THREAD_CAP = OtpmPacer.cap(model, 400 + ADAPTIVE_HEADROOM_TOKENS)
MEMO_CAP = OtpmPacer.cap(model, 8_000)


def first_turn():
    return [{"role": "user", "content": [
        {"type": "text", "text": case_text, "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": QUESTIONS[0]},
    ]}]


def passes_for(messages, max_tokens, compaction):
    # Leave room for system text, questions and framing. Bound prior model turns
    # at their full caps, including a possible summary on the full-file path.
    turns = sum(m["role"] == "assistant" for m in messages)
    history = turns * ANSWER_CAP * (2 if compaction and not CLASSROOM else 1)
    bound = max(transcript_token_bound(messages, counted + 1_000), counted + 2_000 + history)
    if CLASSROOM and bound >= COMPACTION_MIN_TRIGGER:
        raise ValueError("Classroom conversation grew too large. Stop before crossing the trigger.")
    return request_passes(bound, max_tokens, compaction and bound >= COMPACTION_MIN_TRIGGER)


def ask(messages, label, **kwargs):
    # guarded_call reserves the worst case, holds it while the request is in flight, then
    # records the exact per-iteration cost (or keeps the hold if the outcome is unknown).
    reply = guarded_call(
        guard, model, passes_for(messages, ANSWER_CAP, "context_management" in kwargs),
        lambda: client.beta.messages.create(
            model=model.deployment, max_tokens=ANSWER_CAP, system=SYSTEM, messages=messages, **kwargs
        ),
        label, ledger, pacer=pacer, cached_prefix=True,
    )
    print(f"{label:<28} stop={reply.stop_reason!s:<10} {ledger[-1]}")
    if reply.stop_reason != "end_turn" or not reply_text(reply).strip():
        raise RuntimeError(f"Incomplete response for {label}. Check the ledger.")
    return reply


baseline = first_turn()
for i, question in enumerate(QUESTIONS):
    if i:
        baseline.append({"role": "user", "content": question})
    reply = ask(baseline, f"baseline turn {i + 1}")
    append_reply(baseline, reply)
print("\nLast baseline answer:\n" + reply_text(reply)[:600])
print(guard.summary())

#%% md
## Step 3: the same conversation with compaction

Add the compaction beta and a `compact_20260112` edit with the lowest allowed trigger, 50,000 input tokens. When the request crosses the trigger, the service first summarises the history (the **compaction iteration**), then answers from the summary (the **message iteration**). Both are billed. The top-level `usage` shows only the message iteration, so `turn_usage` sums `usage.iterations`.

Keep the whole `reply.content` in your copy of the conversation. The `compaction` block replaces the earlier history on the next request; if you keep only the text, the next request sends the full case file again.

Expect no `compaction` block on the classroom path. The full path should return a block and show `compaction_in` near the file size on the first turn. The 2026-12-15 probe also saw the first turn's message iteration read the full file again, and a second compaction on the next turn before a message iteration of under 200 input tokens. Read your own `compaction_in` and `input` columns rather than assuming the saving.

#%% code
COMPACTION = {
    "betas": [BETA_COMPACTION],
    "context_management": {
        "edits": [{"type": "compact_20260112", "trigger": {"type": "input_tokens", "value": 50_000}}]
    },
}
compacted = first_turn()
saw_block = False
for i, question in enumerate(QUESTIONS):
    if i:
        compacted.append({"role": "user", "content": question})
    reply = ask(compacted, f"beta turn {i + 1}", **COMPACTION)
    saw_block |= has_compaction(reply)
    print(f"   compaction block in reply: {has_compaction(reply)}")
    append_reply(compacted, reply)
print("\nLast answer with compaction enabled:\n" + reply_text(reply)[:600])

base_total = sum(r["usd"] for r in ledger if r["turn"].startswith("baseline"))
comp_total = sum(r["usd"] for r in ledger if r["turn"].startswith("beta turn"))
print(f"\nbaseline three turns : USD {base_total:.6f}")
comp_passes = sum(1 for r in ledger if r["turn"].startswith("beta turn") and r["compaction_in"])
print(f"beta on, three turns: USD {comp_total:.6f} (includes every summarising iteration)")
print(f"turns that ran a summarising pass: {comp_passes} of 3")
if CLASSROOM:
    if saw_block or comp_passes:
        raise RuntimeError("Unexpected compaction below the trigger. Inspect the receipt.")
    print("Below trigger. No server compaction observed. Use the dated probe for that example.")
elif not saw_block or not comp_passes:
    raise RuntimeError("Missing full-case compaction block or billed iteration. Inspect the receipt.")
print("Read the rows above rather than assuming a saving: each summarising pass is billed, and the")
print("service can compact again on a later turn (the 2026-12-15 probe saw it twice in a row).")

#%% md
### Safe stop point

You have measured three turns with the beta off and on. Below the trigger this measures cache behavior only. If time is short, stop here and go to "Why this works".

## Step 4: task budget for the covenant memo

A task budget tells Claude how many tokens the whole task should take, so it paces itself and finishes instead of being cut off. `max_tokens` is a hard per-response cut-off the model does not see. The budget is advisory, counted in tokens, and the minimum `total` is 20,000. Streaming is used because task-budget requests usually carry a large `max_tokens`.

Compare the output tokens for two complete memos. A truncated or empty memo stops the cell after the guard records usage.

#%% code
MEMO = (
    "Using the case file and earlier answers, write the covenant monitoring memo for the weakest borrower: "
    "facts, covenant tests, early-warning signals, recommended conditions. Mark it DRAFT."
)


def memo(label, output_config, betas):
    messages = compacted + [{"role": "user", "content": MEMO}]

    def send():
        with client.beta.messages.stream(
            model=model.deployment, max_tokens=MEMO_CAP, system=SYSTEM, messages=messages,
            betas=betas + COMPACTION["betas"], context_management=COMPACTION["context_management"],
            output_config=output_config,
        ) as stream:
            return stream.get_final_message()

    # An interrupted stream keeps its reservation: the service may already have billed it.
    reply = guarded_call(guard, model, passes_for(messages, MEMO_CAP, compaction=True), send, label,
                         ledger, pacer=pacer, cached_prefix=True)
    if reply.stop_reason != "end_turn" or not reply_text(reply).strip():
        raise RuntimeError(f"Incomplete memo for {label}. Check the ledger.")
    print(f"{label:<28} stop={reply.stop_reason:<10} {ledger[-1]}")
    return reply


free = memo("memo, no task budget", {"effort": "medium"}, [])
budgeted = memo(
    "memo, task budget 20,000",
    {"effort": "medium", "task_budget": {"type": "tokens", "total": 20_000}},
    [BETA_TASK_BUDGET],
)
print("\nBudgeted memo (first 500 chars):\n" + reply_text(budgeted)[:500])

#%% md
## Step 5: per-message effort

A `role: "system"` message with empty content and `output_config.effort` changes effort from the next user turn onwards, without changing the top-level request. That keeps the cached prefix intact; changing the top-level `effort` between requests would not. Here routine lookups run at `low` and the judgement question returns to `high`.

Expected output: a low-effort lookup and a high-effort judgement, each with its output tokens. If your deployment refuses the beta, the cell prints the refusal instead.

#%% code
effort_conversation = list(compacted) + [
    {"role": "system", "content": [], "output_config": {"effort": "low"}},
    {"role": "user", "content": "What is the requested amount on LP-2026-0003? One line."},
]
try:
    low = ask(effort_conversation, "per-message effort low", betas=COMPACTION["betas"] + [BETA_PER_MESSAGE_EFFORT],
              context_management=COMPACTION["context_management"], output_config={"effort": "medium"})
    append_reply(effort_conversation, low)
    effort_conversation += [
        {"role": "system", "content": [], "output_config": {"effort": "high"}},
        {"role": "user", "content": "Should LP-2026-0003 go to committee with conditions? Give the two strongest reasons."},
    ]
    high = ask(effort_conversation, "per-message effort high", betas=COMPACTION["betas"] + [BETA_PER_MESSAGE_EFFORT],
               context_management=COMPACTION["context_management"], output_config={"effort": "medium"})
    print("\nHigh-effort answer:\n" + reply_text(high)[:500])
except Exception as exc:
    if getattr(exc, "status_code", None) != 400:
        raise
    print(f"per-message effort refused on this deployment: HTTP 400 {str(exc)[:300]}")

#%% md
## Step 6: a mid-conversation system message

An operator instruction that arrives during a conversation (for example, "the examiner is now reading along") belongs in a `role: "system"` message appended after the latest user turn, not in an edited top-level `system`. Anthropic documents this as generally available on its API, its platform table lists it as unavailable on Foundry, and Microsoft Learn labels it beta. The workshop probe on 2026-12-15 found the Haiku 5.5 deployment accepted it. Because the sources disagree, the cell still reports the outcome instead of assuming it.

This is a positive observation, not one of the negative tests in step 8. Expected output: a short answer that follows the operator instruction. A printed HTTP 400 refusal here is a change from the recorded probe; note it for your facilitator. Any other error stops the cell.

#%% code
operator = list(compacted) + [
    {"role": "user", "content": "Summarise the watch note for the file."},
    {"role": "system", "content": "Examiner mode: answer in at most two sentences and name the packet ID."},
]
try:
    print(reply_text(ask(operator, "mid-conversation system", **COMPACTION))[:400])
    print("mid-conversation system message: accepted (matches the 2026-12-15 probe)")
except Exception as exc:
    if getattr(exc, "status_code", None) != 400:
        raise
    print(f"mid-conversation system message refused on this deployment: HTTP 400 {str(exc)[:300]}")

#%% md
## Step 7: a message thread

With a message thread the service keeps the conversation for a few minutes, so each later request carries only the new messages. The SDK helper `client.beta.messages.thread(...)` creates the thread, leaves `system` out of continue requests and replays the conversation from its own copy if the service has dropped it. Threads change request size and time to first token, not price: the model still reads the whole conversation, so input tokens and cost are the same as a stateless call.

A thread refuses the usual compaction edit (step 8 shows the error; the only compaction form a thread accepts is `pause_after_compaction: true` without custom instructions, which this lab does not cover). So this thread starts from a short summary rather than the full case file. Here the summary is the model's last answer from step 3, labelled as an unreviewed model draft; in real work the credit officer reads and corrects it before it becomes the thread's context.

Expected output: two thread turns with input tokens that include the history, although the second request sent only one new message.

#%% code
summary = reply_text(reply)[:1_500]
thread = client.beta.messages.thread(model=model.deployment, max_tokens=THREAD_CAP, system=SYSTEM)
thread_copy = []  # our own copy: the source of truth, and the size of a possible replay
for i, question in enumerate([
    "Case summary (unreviewed model-generated draft, not verified by the credit officer):\n" + summary
    + "\n\nWhich covenant needs the earliest re-test?",
    "Who must approve a waiver of that covenant under the credit policy? One line.",
]):
    message = {"role": "user", "content": question}
    thread_copy.append(message)
    # The model reads the whole thread, and a replay re-sends it, so reserve for all of it.
    # AttemptGate counts the replay as a second request if the service dropped the thread.
    turn = guarded_call(
        guard, model, request_passes(text_token_bound(thread_copy, SYSTEM), THREAD_CAP, compaction=False),
        lambda: thread.send(message), f"thread turn {i + 1}", ledger, pacer=pacer,
    )
    append_reply(thread_copy, turn)
    print(f"thread turn {i + 1}: sent 1 new message, billed {ledger[-1]}")
    print("   " + reply_text(turn)[:300])
print(guard.summary())

#%% md
## Step 8: negative tests, combinations Foundry refuses

Each request below is one the documentation says is invalid. Only an HTTP 400 whose message names the expected field or error code counts as the refusal; any other error (an authentication failure, a missing deployment, an unrelated 400, a throttle) stops the cell, because it says nothing about the feature. Each attempt passes the guard first and counts against the request ceiling. A refusal costs nothing because the service rejects it before inference; if the service unexpectedly accepts one, its usage is recorded and the cell then fails, because that is a change to report. These are the model- and feature-specific errors item 20 of the lab contract asks for.

Expected output: four `refused=True status=400` lines, each naming the problem.

#%% code
Q = "One sentence: what is a DSCR covenant?"
# name: (text the HTTP 400 must contain, from docs/probes/2026-12-15-long-running-claude.md; request)
negative = {
    "thread plus compaction": ("thread_unsupported_request", lambda: client.beta.messages.create(
        model=model.deployment, max_tokens=50, betas=[BETA_THREADS, BETA_COMPACTION],
        thread={"type": "create"}, context_management=COMPACTION["context_management"],
        messages=[{"role": "user", "content": Q}])),
    "compaction trigger below 50,000": ("trigger.value must be at least 50000", lambda: client.beta.messages.create(
        model=model.deployment, max_tokens=50, betas=[BETA_COMPACTION],
        context_management={"edits": [{"type": "compact_20260112", "trigger": {"type": "input_tokens", "value": 10_000}}]},
        messages=[{"role": "user", "content": Q}])),
    "task budget below 20,000": ("must be at least 20,000 tokens", lambda: client.beta.messages.create(
        model=model.deployment, max_tokens=50, betas=[BETA_TASK_BUDGET],
        output_config={"task_budget": {"type": "tokens", "total": 5_000}},
        messages=[{"role": "user", "content": Q}])),
    "per-message effort without its beta": ("output_config: Extra inputs are not permitted", lambda: client.beta.messages.create(
        model=model.deployment, max_tokens=50,
        messages=[{"role": "system", "content": [], "output_config": {"effort": "low"}},
                  {"role": "user", "content": Q}])),
}
accepted = []
for name, (expected, call) in negative.items():
    # Reserved as if accepted with compaction. The attempt counts against the request
    # ceiling whatever happens; a 400 refusal releases the reservation (nothing billed),
    # an unexpected success records its real usage, and any other error keeps it.
    result = expect_rejection(
        lambda: guarded_call(guard, model, request_passes(500, 50, compaction=True), call,
                             f"negative: {name}", ledger, pacer=pacer),
        expected,
    )
    if not result.refused:
        accepted.append(name)
    print(f"{name:<38} refused={result.refused} status={result.status} {result.message[:220]}")
if accepted:
    raise AssertionError(f"the service accepted combinations documented as invalid: {accepted}")

#%% md
## Step 9: the token and cost ledger

Expected output: one row per billed turn, and the run total against the ceiling.

#%% code
print(f"{'turn':<28}{'input':>9}{'output':>8}{'comp in':>9}{'comp out':>9}{'usd':>11}")
for r in ledger:
    print(f"{r['turn']:<28}{r['input']:>9,}{r['output']:>8,}{r['compaction_in']:>9,}{r['compaction_out']:>9,}{r['usd']:>11.6f}")
print(guard.summary())

#%% md
## Why this works

**Compaction** moves summarisation to the service. Above the trigger, Claude writes a summary of the earlier conversation into a `compaction` block, and the next request is priced from that summary instead of the full history. Every summarising pass is billed, and the service can compact more than once (the 2026-12-15 probe saw a second compaction on the very next turn), so compaction is not guaranteed to save money; measure it on your own conversation from the per-turn ledger. If you drop the `compaction` block from your copy, every later turn pays full price again, silently.

**A task budget** is information for the model: a countdown it sees while working. It changes how Claude plans the answer, not when the service cuts it off. `max_tokens` remains the hard limit, and `BudgetGuard` remains the hard limit in money. Use all three: the budget for pacing, `max_tokens` against runaway answers, the guard against a runaway loop.

**Per-message effort** puts the effort change in the conversation rather than the request header, so the request prefix, and therefore the prompt cache, stays the same. Changing the top-level effort between turns restarts the cache.

**Mid-conversation system messages** give operator instructions system-prompt authority without editing the original system prompt, so the cached prefix survives. The documentation disagrees about Foundry; the workshop measured acceptance on 2026-12-15 and the notebook keeps measuring.

**Message threads** shrink requests, not bills. They help long tool loops that resend large histories, and they are best effort: your own copy of the conversation is the source of truth. The probe's second thread turn sent one new message and was still billed for the whole history.

The default 150,000-token trigger would leave both case files below threshold. Cache hits can still change the bill.

## Security and responsible-AI checkpoint

- A compaction summary is model-written. It can omit or distort a covenant figure. In the 2026-12-15 probe, the turn after compaction answered that the summary no longer held the packet figures and declined to guess: correct behaviour, and proof that the summary had dropped evidence. Keep the original case file as the record, and check every figure in a memo against the packet it cites. See `docs/governance/responsible-ai.md`.
- A server-held thread is kept by the service for minutes after the last request. Message threads are not eligible for zero data retention; use synthetic data, as here, until your data-handling review accepts that.
- A task budget is not a spending control. Spend control is `BudgetGuard` here and an Azure budget in a real deployment.
- Mid-conversation system messages carry operator authority. Only your application should write them; never copy user or document text into one.
- The memo is a draft. The credit officer and committee make the decision.

## Knowledge check

1. Why must you append the whole `reply.content`, not just the text, when compaction is on?
2. A compacted turn shows 3,000 input tokens in `usage.input_tokens`. Why can the bill be much higher?
3. What is the difference between `task_budget` and `max_tokens`?
4. Why does a message thread not reduce cost?
5. Why combine a short summary with a thread instead of turning compaction on for the thread?

<details>
<summary>Answers</summary>

1. The `compaction` block replaces the earlier history on the next request. Without it the service has nothing to replace, and the full history is resent.
2. Top-level usage covers only the final message iteration. The summarising compaction iteration is in `usage.iterations` and is billed too.
3. The task budget is advisory and visible to the model, which paces itself against it. `max_tokens` is a hard limit per response that the model does not see.
4. The model still reads the full conversation; only the request upload is smaller. Price and rate limits are unchanged.
5. The service refuses a thread with the usual compaction edit (step 8); the only form it accepts is `pause_after_compaction: true` without custom instructions. You start a new thread from a short, human-checked summary instead.

</details>

## Stretch challenge (optional)

On a full-capacity deployment, run step 3 again with five more follow-up questions and plot cumulative cost for the baseline and compacted conversations. Find the turn where compaction starts to save money. Keep the `small` role. The guard keeps its USD 0.20 ceiling and stops the extra turns once their reservations no longer fit; that is the guard working. To continue, create a new `BudgetGuard` with a ceiling you choose deliberately, note what you set, and rebind the client middleware to it. `AttemptGate` keeps a reference to the guard it was built with, so replacing only `guard` leaves the request gate counting against the old ceiling:

```python
guard = BudgetGuard(max_usd=0.40, max_requests=30, label="nb37-stretch")  # your deliberate ceiling
client = client.with_options(max_retries=0, middleware=[AttemptGate(guard)])
```

`ask` and `memo` look up `client` and `guard` when they run, so the next turn uses both new objects.

## Expected output (illustrative classroom run)

```text
role 'small' resolves to deployment: <your-small-deployment>
Classroom path, below trigger
case file: <characters> chars, <counted> input tokens
baseline turn 1              stop=end_turn   {'turn': 'baseline turn 1', ...}
beta turn 1                  stop=end_turn   {'turn': 'beta turn 1', ...}
   compaction block in reply: False
Below trigger. No server compaction observed. Use the dated probe for that example.
thread plus compaction                 refused=True status=400 ...
[nb37-long-running] N request(s) | ... | ~$0.0xxx of $0.20 ceiling
```

## Accessibility notes

All results are printed as text tables; there are no charts and no colour-coded output. The Mermaid diagram has a full prose equivalent above. Long model answers are truncated in print; read the full text from the variables if you use a screen reader.

## What this notebook did not cover

Context editing (clearing old tool results) is a separate beta from compaction and is not exercised here. Turn-scoped `clear_at` system messages and mid-conversation tool changes were not probed; the Anthropic platform table lists them as unavailable on Foundry, but the same table was wrong about mid-conversation system messages on 2026-12-15, so treat both as unverified. The Claude Agent SDK's own task budget belongs to notebook 33.

## References

- Anthropic: [Compaction](https://platform.claude.com/docs/en/build-with-claude/compaction), [Task budgets](https://platform.claude.com/docs/en/build-with-claude/task-budgets), [Message threads](https://platform.claude.com/docs/en/build-with-claude/message-threads), [Effort](https://platform.claude.com/docs/en/build-with-claude/effort), [Mid-conversation system messages and tool changes](https://platform.claude.com/docs/en/build-with-claude/mid-conversation-system-messages) and [Claude in Microsoft Foundry](https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry)
- Microsoft Learn: [Claude models in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/claude-models)
- `config/compatibility.yaml`: compaction, claude-task-budgets, claude-message-threads, claude-per-message-effort and claude-mid-conversation-system rows
- `docs/probes/2026-12-15-long-running-claude.md`
