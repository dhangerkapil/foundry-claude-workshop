"""Shared workshop package for the Claude on Microsoft Foundry FSI immersion.

This package deliberately stays small. It owns the things that are identical in
every lab - authentication, model-role resolution, cost ceilings, audit records -
so that lab notebooks can spend their lines on the Claude concept being taught
rather than on boilerplate.

It does NOT wrap the Anthropic Messages API. Learners must see the real request
and response shapes, because the whole point of the workshop is that they can
reproduce the pattern in their own codebase without this package.
"""

__version__ = "0.1.0"

__all__ = ["__version__"]
