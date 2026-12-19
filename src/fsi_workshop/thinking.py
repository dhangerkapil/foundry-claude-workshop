"""Per-model thinking controls and output caps for the Claude 5.5 family.

Adaptive thinking is the default on every 5.5 model, so a request that omits
``thinking`` can still come back with a ``thinking`` block, and that block
spends ``max_tokens``. A cap sized for the visible answer alone then stops at
``max_tokens`` before the answer is complete (T101 live evidence, 2026-12-16:
Haiku 5.5 returned unrequested thinking and truncated in notebooks 07, 17, 19,
24, 26 and 29).

Turning thinking off is model-specific on Hosted on Azure (T9 probe,
docs/probes/2026-12-15-thinking-modes.md):

* Haiku 5.5 accepts ``{"type": "disabled"}``.
* Sonnet 5.5 rejects ``disabled`` and needs ``{"type": "between_tools"}``; it
  does not think before answering, but short updates between tool calls come
  back as thinking blocks.
* Opus 5.5 accepts only ``adaptive``; thinking cannot be turned off, so the
  cap must leave room for it.

Labs that are not about thinking call :func:`thinking_off` and
:func:`output_cap` so the request is valid on every role and the cap stays
honest. The validation ledger and the per-lab cost guards reserve whatever
``max_tokens`` is sent, so a larger cap is reserved, never hidden.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from fsi_workshop.config import ModelSpec

_FAMILY = re.compile(r"claude-(opus|sonnet|haiku)-")

# The request that turns thinking off, per family. Opus has none.
_OFF: dict[str, dict[str, str]] = {
    "haiku": {"type": "disabled"},
    "sonnet": {"type": "between_tools"},
}

# Extra output tokens reserved above the visible answer when thinking can
# still appear: between-tool updates on Sonnet, adaptive thinking on Opus or
# on an unrecognised model.
BETWEEN_TOOLS_HEADROOM_TOKENS = 512
ADAPTIVE_HEADROOM_TOKENS = 2048


def model_family(spec: ModelSpec | str) -> str | None:
    """``"opus"``, ``"sonnet"``, ``"haiku"`` or ``None`` from the model ID.

    A spec without a recognisable ID (including a duck-typed stand-in with
    neither attribute) is ``None``: no thinking override and the conservative
    adaptive headroom.
    """
    # The standalone Messages container receives a model ID without the config package.
    name = spec if isinstance(spec, str) else (
        getattr(spec, "model_id", None) or getattr(spec, "deployment", None)
    )
    match = _FAMILY.search(name) if isinstance(name, str) else None
    return match.group(1) if match else None


def thinking_off(spec: ModelSpec | str) -> dict[str, Any]:
    """Keyword arguments that turn thinking off on ``spec``'s model.

    Returns ``{}`` where thinking cannot be turned off (Opus 5.5, or a model
    this table does not know); size the cap with :func:`output_cap` instead.
    Splat it into the call: ``client.messages.create(..., **thinking_off(model))``.
    """
    mode = _OFF.get(model_family(spec) or "")
    return {"thinking": dict(mode)} if mode else {}


def thinking_headroom(spec: ModelSpec) -> int:
    """Output tokens thinking may still spend after :func:`thinking_off`."""
    family = model_family(spec)
    if family == "haiku":
        return 0
    if family == "sonnet":
        return BETWEEN_TOOLS_HEADROOM_TOKENS
    return ADAPTIVE_HEADROOM_TOKENS


def output_cap(spec: ModelSpec, answer_tokens: int) -> int:
    """``max_tokens`` for a visible answer of ``answer_tokens`` on ``spec``.

    Use it together with :func:`thinking_off`: the visible answer plus whatever
    thinking the model can still emit.
    """
    if isinstance(answer_tokens, bool) or not isinstance(answer_tokens, int) or answer_tokens <= 0:
        raise ValueError("answer_tokens must be a positive integer")
    return answer_tokens + thinking_headroom(spec)
