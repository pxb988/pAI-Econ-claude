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
#   3. A locked Lean statement file is not edited (Edit|Write only).
#
# Protocol: reads the tool call as JSON on stdin. Exit 0 allows the call.
# Exit 2 blocks it and returns stderr to the model as feedback.
#
# Fails open on anything it cannot parse. A hook that blocks the pipeline
# because it could not read its own input is worse than no hook.

set -uo pipefail

payload="$(cat 2>/dev/null || true)"
[ -z "$payload" ] && exit 0

# ---- Rules 1 and 2: decided by protect_files.py -------------------------------
# The verdict is its output, never its exit code: `python3` exits 2 by itself when
# the script is missing, and that would block every call. No python3, no script, a
# crash or a timeout all leave the output empty, so the call goes through.
# -B keeps Python from writing a cache into the installed skill.
verdict="$(printf '%s' "$payload" | python3 -EsSB "$HOME/.claude/skills/econ-theory/scripts/hooks/protect_files.py" || true)"
case "$verdict" in
  "BLOCKED by "*) printf '%s\n' "$verdict" >&2; exit 2 ;;
esac

# Extract the target path. Prefer jq; fall back to a narrow grep.
if command -v jq >/dev/null 2>&1; then
  target="$(printf '%s' "$payload" | jq -r '.tool_input.file_path // empty' 2>/dev/null || true)"
else
  target="$(printf '%s' "$payload" | tr ',' '\n' \
            | grep -o '"file_path"[[:space:]]*:[[:space:]]*"[^"]*"' \
            | head -1 | sed 's/.*"file_path"[[:space:]]*:[[:space:]]*"//; s/"$//')"
fi
[ -z "$target" ] && exit 0

# Normalize separators so Windows and POSIX paths compare alike.
norm="$(printf '%s' "$target" | tr '\\' '/')"

block() {
  printf 'BLOCKED by scripts/hooks/protect-files.sh\n\n%s\n\n%s\n' "$1" "$2" >&2
  exit 2
}

# ---- Rule 3: a locked Lean statement file is not edited during proof search --
# Stage 7a locks ModelDefinitions.lean and ApprovedStatements.lean when the
# researcher approves the formalization. The integrity audit would catch an edit
# afterwards by its hash, but catching it at the write is better: it stops a
# proof from being built against a statement nobody approved. Blocked only once
# a lock exists, so writing the formalization in the first place is unaffected.
case "$norm" in
  */lean_proofs/EconLean/ModelDefinitions.lean|*/lean_proofs/EconLean/ApprovedStatements.lean)
    ws="${norm%/lean_proofs/EconLean/*}"
    if [ -f "$ws/verification/lean/statement_lock.json" ]; then
      block "This file is locked by a Stage 7a formalization approval: $norm"             "Only Proofs.lean may change during proof search. Editing the model definitions or the approved statements replaces the proposition the researcher reviewed, and the integrity audit reports STATEMENT LOCK VIOLATION.

If the proposition needs a different assumption, return to Stage 5 (Assumption Audit) and Stage 6 (Proposition Generation), revise it there, re-run the formalization audit, and take a fresh approval. The revised claim is a new claim at NOT VERIFIED."
    fi
    ;;
esac

# Deliberately NOT enforced here: a guard against whole-file Write over a
# completed stage artifact such as candidate_propositions.md. A gate failure
# with LOOP BACK TO STAGE 6 legitimately re-runs that stage and rewrites its
# output, so such a guard would block normal operation. The record of what
# changed is kept by git and by verification_record.json, where a rewritten
# claim's status resets to NOT VERIFIED on its claim_text_sha256.

exit 0
