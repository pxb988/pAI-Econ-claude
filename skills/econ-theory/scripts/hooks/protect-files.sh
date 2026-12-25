#!/usr/bin/env bash
# PreToolUse hook on Edit|Write and Bash for pAI-Econ-claude.
#
# Catches common mistakes against rules the skill states. It is not absolute
# protection: file names piped into `xargs`, and writes made inside another program
# (`python3`, `git checkout`, `find -delete`), are not seen.
#   1. `initial_context/hypothesis.md` is never modified after it is written
#      (SKILL.md, Implementation Notes).
#   2. Recorded verification evidence is never overwritten
#      (references/prompts/07b-numerical-simulation.md, §4 req. 11). Appending is fine.
#   3. A locked Lean statement file is not edited. Stage 7a locks ModelDefinitions.lean
#      and ApprovedStatements.lean when the researcher approves the formalization.
#      The integrity audit would catch an edit afterwards by its hash, but catching
#      it at the write is better: it stops a proof from being built against a
#      statement nobody approved. Blocked only once a lock exists, so writing the
#      formalization in the first place is unaffected.
#   4. The records the Lean tool keeps under verification/lean/ (attempt counter,
#      statement lock, status) are not written by hand. Its search log can be appended to.
#
# Protocol: reads the tool call as JSON on stdin. Exit 0 allows the call.
# Exit 2 blocks it and returns stderr to the model as feedback.
#
# Fails open on anything it cannot parse. A hook that blocks the pipeline
# because it could not read its own input is worse than no hook.

set -uo pipefail

# The verdict is protect_files.py's output, never its exit code: `python3` exits 2 by
# itself when the script is missing, and that would block every call. No python3, no
# script, a crash or a timeout all leave the output empty, so the call goes through.
# -B keeps Python from writing a cache into the installed skill.
verdict="$(python3 -EsSB "$(dirname "$0")/protect_files.py" || true)"
case "$verdict" in
  "BLOCKED by "*) printf '%s\n' "$verdict" >&2; exit 2 ;;
esac

# Deliberately NOT enforced here: a guard against whole-file Write over a
# completed stage artifact such as candidate_propositions.md. A gate failure
# with LOOP BACK TO STAGE 6 legitimately re-runs that stage and rewrites its
# output, so such a guard would block normal operation. The record of what
# changed is kept by git and by verification_record.json, where a rewritten
# claim's status resets to NOT VERIFIED on its claim_text_sha256.

exit 0
