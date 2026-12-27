## Create or Open a Workspace

The **start folder** is the folder Claude Code was started in. `SKILL.md → Skill Root` gives its path; `pwd` and the git root can differ from it. Replace `<START_FOLDER>`, `<SKILL_ROOT>` and the other placeholders, then run each command as written. Keep the single quotes around a path, and write a `'` inside it as `'\''`.

### Check the start folder

New run or resume, do this first:

```bash
d='<START_FOLDER>'; d="${d%/}"; h=scripts/hooks
while [ -n "$d" ] && [ ! -f "$d/.claude/skills/econ-theory/$h/protect-files.sh" ]; do d="${d%/*}"; done
[ -n "$d" ] && echo "PROTECTED BY: $d" || echo "NOT PROTECTED"
```

`NOT PROTECTED` means Claude Code was started above the paper folder, or outside it. The protection hooks cannot find their scripts from there, so the original idea, the recorded evidence and Lean are unguarded. Create nothing yet. Tell the researcher this, name the paper folder (the one that holds `.claude/skills/econ-theory`), and ask them to start Claude Code there and type the `/econ-theory` command again. Then wait for their answer. Go on from here only if they say to, knowing the protection is off.

### Create it

All projects are stored under `Exploration/` in the start folder, one folder each: `Exploration/Project_NNN_<ModelAbbrev>/` (e.g., `Exploration/Project_003_RationalInattention/`).

**Derive the model abbreviation**: from the research input, identify the core economic model or mechanism (e.g., `BNE`, `PrincipalAgent`, `MatchingSearch`, `SignalGame`, `RoyModel`). Keep it concise (≤20 chars, no spaces — use CamelCase or hyphens). You will refine this abbreviation after Stage 0 if the intake reveals a more precise model family.

Then run this. It takes the highest existing number plus one, falls back to `~/Desktop/Exploration/` and numbers again there if the start folder is not writable, and keeps the research out of the paper's git commits. An existing `.gitignore` stays as it is.

```bash
START='<START_FOLDER>'; SKILL='<SKILL_ROOT>'; NAME='<ModelAbbrev>'
in_skill() (
  p="$1"; while [ ! -d "$p" ]; do p="$(dirname "$p")"; done; p="$(cd "$p" 2>/dev/null && pwd -P)" || exit 1
  until [ "$p" -ef "$SKILL" ]; do [ "$p" = / ] && exit 1; p="$(dirname "$p")"; done
)
(
  [ -d "$START" ] && [ -d "$SKILL/references" ] || { echo "FAILED: check both paths: $START and $SKILL"; exit 1; }
  for base in "$START" "$HOME/Desktop"; do
    E="${base%/}/Exploration"
    in_skill "$E" && { echo "REFUSED: $E is inside the skill folder $SKILL"; exit 1; }
    mkdir -p "$E" 2>/dev/null && [ -w "$E" ] && [ -x "$E" ] || continue
    [ -e "$E/.gitignore" ] || echo '*' > "$E/.gitignore"
    N="$(command ls "$E" | sed -n 's/^Project_\([0-9][0-9]*\)_.*/\1/p' | sort -n | awk '{n = $1} END {printf "%03d", n + 1}')"
    W="$E/Project_${N}_$NAME"
    mkdir "$W" && mkdir "$W/initial_context" "$W/outputs" "$W/gates" "$W/logs" || continue
    git -C "$W" rev-parse 2>/dev/null && ! git -C "$W" check-ignore -q state.json && echo "NOT IGNORED BY GIT: $E/.gitignore"
    echo "WORKSPACE: $W"; exit 0
  done
  echo "FAILED: could not create a workspace in $START or on the Desktop"; exit 1
)
```

- `WORKSPACE: <path>`: all outputs go inside this directory. Record the full path in `state.json`.
- `REFUSED`: updating the skill empties that folder, so anything written there would be lost. Say so, ask the researcher to start from the paper folder, and stop. Do not pick another place yourself.
- `FAILED`: correct a mistyped path and run it again; otherwise show the error and ask where to put it.
- `NOT IGNORED BY GIT` (printed besides `WORKSPACE`): the `.gitignore` that was already there lets this research into the paper's commits. Tell the researcher, and leave the file as it is unless they ask.

To publish one project on purpose, the researcher can run `git add -f` on its folder.

### Resume one

Give the path as the researcher typed it, with a leading `~` written out in full. A relative path counts from the start folder.

```bash
W='<WORKSPACE>'; START='<START_FOLDER>'; SKILL='<SKILL_ROOT>'
(
  case "$W" in /*) ;; *) W="${START%/}/$W" ;; esac
  p="$(cd "$W" 2>/dev/null && pwd -P)" || { echo "NOT FOUND: $W"; exit 1; }
  R="$p"
  until [ "$p" = / ]; do
    [ "$p" -ef "$SKILL" ] && { echo "REFUSED: $W is inside the skill folder $SKILL"; exit 1; }
    p="$(dirname "$p")"
  done
  [ -f "$R/state.json" ] && echo "WORKSPACE: $R" || echo "NOT A WORKSPACE: $R has no state.json"
)
```

- `WORKSPACE: <path>`: use this path for the rest of the run, then follow `SKILL.md → Resume Protocol`.
- `REFUSED`: updating the skill empties that folder. Write nothing there. Ask the researcher to move the workspace to the paper's `Exploration/` and resume it from there.
- `NOT FOUND` or `NOT A WORKSPACE`: run `ls` on the start folder's `Exploration/` and on `~/Desktop/Exploration/`, show the `Project_*` folders and ask which one is meant.

## Workspace Layout

```
Exploration/
└── Project_NNN_<ModelAbbrev>/          ← e.g. Project_003_RationalInattention
    ├── state.json
    ├── verification_record.json                 # Per-claim status and evidence (from Stage 6)
    ├── verification/
    │   ├── derivations/                         # One file per re-derived claim: the working
    │   ├── numerical/                           # Optimality systems; independent reimplementations
    │   ├── counterexamples/                     # Search scripts and the instances found
    │   └── lean/                                # Stage 7a — statement lock, budget, status, search log
    ├── lean_proofs/                             # Stage 7a — Lean sources (only if 7a ran)
    │   ├── EconLean/ModelDefinitions.lean        #   LOCKED at formalization approval
    │   ├── EconLean/ApprovedStatements.lean      #   LOCKED at formalization approval
    │   ├── EconLean/Proofs.lean                  #   the only file proof search may modify
    │   ├── EconLean/VerificationAudit.lean       #   type lock + #print axioms
    │   └── build/                                #   oleans, git-ignored
    ├── initial_context/
    │   └── hypothesis.md                        # Raw user input (verbatim, never modified)
    ├── outputs/
    │   ├── research_intake.md                   # Stage 0
    │   ├── empirical_scope.md                   # Stage 0-EC  ← empirical-companion mode only
    │   ├── research_puzzle.md                   # Stage 1
    │   ├── literature_positioning.md            # Stage 2
    │   ├── empirical_reality_check.md           # Stage 2a
    │   ├── persona_council.md                   # Stage 3
    │   ├── canonical_model_match.md             # Stage 3b
    │   ├── model_primitives.md                  # Stage 4
    │   ├── minimality_check.md                  # Stage 4    ← empirical-companion mode only
    │   ├── empirical_theory_map.md              # Stage 4/6  ← empirical-companion mode only
    │   ├── assumption_audit.md                  # Stage 5
    │   ├── candidate_propositions.md            # Stage 6
    │   ├── scope_notes.md                       # Stages 4–8 ← empirical-companion mode only
    │   ├── proof_sketches.md                    # Stage 7
    │   ├── formalization_audit.md                # Stage 7a — only if 7a ran
    │   ├── lean_verification_report.md           # Stage 7a — only if 7a ran
    │   ├── numerical_simulation_decision.md     # Stage 7b — HiL-N1 decision record (always, once decided)
    │   ├── numerical_simulation_plan.md         # Stage 7b — only if PLAN ONLY / CUSTOM / YES
    │   ├── parameter_definitions.md             # Stage 7b — only if CUSTOM / YES
    │   ├── numerical_simulation_report.md       # Stage 7b — only after approved execution
    │   ├── numerical_code/                      # Stage 7b — Python scripts (only after APPROVE PLAN)
    │   ├── numerical_results/                   # Stage 7b — CSV results (only after APPROVE PLAN)
    │   ├── numerical_figures/                   # Stage 7b — PNG + PDF figures (only after APPROVE PLAN)
    │   ├── counterexamples_and_edge_cases.md    # Stage 8
    │   ├── economic_interpretation.md           # Stage 9
    │   ├── manuscript_skeleton.md               # Stage 10 — research scaffold
    │   ├── manuscript.tex                       # Stage 10 — LaTeX source
    │   └── manuscript.pdf                       # Stage 10 — academic PDF (pdflatex)
    ├── gates/
    │   ├── gate-01-novelty-risk.md              # After Stage 2
    │   ├── gate-01b-reality-fit.md              # After Stage 2a
    │   ├── gate-02b-canonical-fit.md            # After Stage 3b
    │   ├── gate-02c-theory-lineage.md           # After Stage 3b
    │   ├── gate-02-model-coherence.md           # After Stage 4
    │   ├── gate-03-non-triviality.md            # After Stage 6
    │   ├── gate-04-proof-integrity.md           # After Stage 7
    │   ├── gate-04b-numerical-integrity.md      # After Stage 7b (only if simulation ran)
    │   ├── gate-04r-revision-regate.md          # After HiL-6 (revised claims only)
    │   ├── gate-05-economic-meaning.md          # After Stage 9
    │   ├── gate-06-math-review.md               # Stage 10 completion (manuscript.tex written, before PDF)
    │   └── gate-ec-empirical-alignment.md       # After Stage 6 ← empirical-companion mode only
    └── logs/
        ├── stage-log.md                         # Running progress log
        └── superseded_rev<N>/                   # Old copies kept before a change to a finished paper
```
