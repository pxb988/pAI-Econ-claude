#!/usr/bin/env bash
# PreToolUse hook on Edit|Write and Bash for pAI-Econ-claude.
#
# Makes the Stage 7a proof-search budget a hard constraint rather than a
# convention. Every Lean invocation is supposed to go through
# `scripts/lean_verification/runner/lean_verify.py`, which reads a persisted counter and
# increments it before spawning the compiler. A direct `lean` or `lake` call
# bypasses the counter, so an agent that reached its attempt limit could simply
# keep going. This hook blocks that route.
#
# It also refuses to let the provider Mathlib project be modified: the harness
# borrows that build read-only, and `lake update`, `lake clean` or an edit there
# would damage an installation this repository does not own.
#
# It catches common mistakes and is not absolute protection: file names piped into
# `xargs`, and what happens inside another program (`python3`, `find -exec`, `git`), are not seen.
#
# Protocol: reads the tool call as JSON on stdin. Exit 0 allows. Exit 2 blocks
# and returns stderr to the model as feedback.
#
# Fails open on anything it cannot parse. A hook that blocks the pipeline
# because it could not read its own input is worse than no hook.

set -uo pipefail

# The verdict is guard_lean.py's output, never its exit code: `python3` exits 2 by
# itself when the script is missing, and that would block every call. No python3, no
# script, a crash or a timeout all leave the output empty, so the call goes through.
# -B keeps Python from writing a cache into the installed skill.
verdict="$(python3 -EsSB "$(dirname "$0")/guard_lean.py" || true)"
case "$verdict" in
  "BLOCKED by "*) printf '%s\n' "$verdict" >&2; exit 2 ;;
esac

exit 0
