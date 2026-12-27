## Human Checkpoint (HiL) Protocol

At HiL stages, **stop and present** the output to the researcher. Use the exact format below for each checkpoint. Do not continue until the researcher responds.

After the block, add the line about reopening from `SKILL.md → Where to Continue`, in the language of the conversation. You cannot see that a conversation was reopened, so a message that names no option and only wants to go on (“继续”, “接着做”, "continue") is a sign of it. It is never a decision: reply with that line first, then list the options again. If no decision is open, ask them to type the command or to confirm that the conversation was never closed, then go on.

### HiL-1 — Research Puzzle Review (after Stage 1)

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HiL-1 | Research Puzzle Review
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[Paste the key sections of research_puzzle.md here]

Please choose one:
  APPROVE     — Proceed to Stage 2 (Literature Positioning)
  REDIRECT    — Provide revised framing; I will re-run Stage 1
  CLARIFY     — Ask me a question before deciding
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### HiL-2 — Literature Positioning + Novelty Review + Reality Check (after Stage 2 + Gate 1 + Stage 2a + Gate 1b)

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HiL-2 | Literature Positioning + Novelty Review + Reality Check
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Gate 1 result: [PASS / FAIL — one-line reason]

Key positioning findings:
[3-5 bullet summary of literature_positioning.md]

Gate 1b (Reality Fit) result: [PASS / CONDITIONAL PASS (REFRAME) / FAIL — one-line reason]

Reality check summary:
  Supported facts:       [list]
  Unsupported:           [list]
  Potentially false:     [list]
  Recommendation:        [PROCEED / REFRAME / REROUTE]

Please choose one:
  APPROVE     — Proceed to Stage 3 (Persona Council)
  ADJUST      — Specify which positioning to change; I will revise
  SCOPE DOWN  — Narrow the claim to sidestep the novelty risk; specify
  REFRAME     — Confirm the paper will describe a stylized market (not the real market)
  REROUTE     — Specify the corrected empirical setting or alternative model family
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### HiL-3 — Persona Council Review (after Stage 3)

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HiL-3 | Theory Persona Council Review
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Verdict summary:
  Mechanism Theorist:        [ACCEPT / CONCERN / REJECT] — [one line]
  Mathematical Referee:      [ACCEPT / CONCERN / REJECT] — [one line]
  Economic Intuition Ref.:   [ACCEPT / CONCERN / REJECT] — [one line]
  Journal Positioning Ref.:  [ACCEPT / CONCERN / REJECT] — [one line]
  Brutal Skeptic:            [ACCEPT / CONCERN / REJECT] — [one line]

Council synthesis: [2-3 sentence summary]

Please choose one:
  APPROVE     — Accept the synthesis and proceed to Stage 3b
  OVERRIDE [Persona] — Disagree with a specific verdict; specify why
  REVISE      — Provide changes to the puzzle or approach; I will re-run Stage 3
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### HiL-4 — Model Primitives + Equilibrium Concept ★ HARD STOP (after Stage 4 + Gate 2)

This is a mandatory hard stop. The equilibrium concept determines everything downstream. Do not proceed without explicit researcher confirmation.

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HiL-4 ★ HARD STOP | Model Primitives + Equilibrium Concept
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Gate 2 result: [PASS / FAIL — one-line reason]

Model summary:
  Agents:               [extracted from model_primitives.md]
  Timing:               [extracted]
  Information:          [extracted]
  Action spaces:        [extracted]

★ Proposed equilibrium concept:
  [EXTRACTED — e.g., "Bayesian Nash Equilibrium"]
  Justification: [extracted 1-2 sentences]

★ Social planner benchmark:
  [EXTRACTED — e.g., "First-best (unconstrained optimum)"]

This choice is IRREVERSIBLE without re-running Stage 4.

Please choose one:
  CONFIRM     — Confirm the equilibrium concept; proceed to Stage 5
  CHANGE TO [concept] — Specify a different concept; I will revise Stage 4
  RESTRUCTURE — Provide structural changes to the model; I will re-run Stage 4
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### HiL-5 — Proposition Review (after Stage 6 + Gate 3)

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HiL-5 | Candidate Propositions Review
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Gate 3 result: [PASS / CONDITIONAL PASS / FAIL — one-line reason]

Candidate propositions:
  [P_1] [Proposition type] — [one-line statement]
  [P_2] [Proposition type] — [one-line statement]
  ...

VERIFICATION STATUS
  ID     Role   Status           Indep.  Entailment      Open obl.
  [P_1]  CORE   NOT VERIFIED     —       9 OK            0
  [P_2]  CORE   NOT VERIFIED     —       7 OK, 2 GAP     1  ← L5 factor positivity
  ...

  Claims with an Entailment FAIL:        [n]  ([IDs])
  Claims with a MISSING support item:    [n]  ([ID + item])
  FAIL conditions hit and downgraded:    [n]
  Open obligations from earlier gates:   [n]  ([n] blocking the manuscript)
  Checks not performed:                  [named, e.g. "counterexample search (all
                                         claims, deferred to Stage 8)"]

Please choose one:
  APPROVE ALL — Proceed to Stage 7 (Proof Sketches)
  SELECT [P_1, P_3, ...] — Keep only listed propositions; defer others
  REVISE [P_n] — Specify the revision; I will update before continuing
  SHOW EVIDENCE [P_n] — Print the verification record and any derivation for one claim
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

**The evidence block is generated from `verification_record.json`, never from memory.** Three rules govern it, and they apply at every checkpoint that renders it (HiL-5, HiL-N3, HiL-6):

1. **An empty column is printed as empty.** `—` means the field is null, which is information. A skipped check may not be rendered as a blank the eye reads as fine.
2. **`Checks not performed` is a required line.** At HiL-5 the honest value names the counterexample search and anything the gate deferred. "none" is a claim, so write it only when every applicable check ran.
3. **`SHOW EVIDENCE [P_n]` prints that claim's record entry and its derivation file**, then re-presents the checkpoint. It is read-only and repeatable, and it exists so a researcher can audit one claim without reading every gate file.

At HiL-5 every claim is at `NOT VERIFIED` and the `Indep.` column is empty for all of them, because no gate has yet seen a proof. That is the correct display and it is worth reading as the baseline: a status at this checkpoint carries no evidence yet.

**In `empirical-companion` mode**, HiL-5 runs after Stage 6 + Gate 3 + **Gate EC**, and is presented in the format below instead. It is the same checkpoint and the same `human_decisions.hil_5` slot — only the rendering changes, so the researcher answers one checkpoint, not two.

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  EMPIRICAL COMPANION CHECKPOINT  (HiL-5)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Gate 3 result:  [PASS / CONDITIONAL PASS / FAIL — one-line reason]
Gate EC result: [PASS / CONDITIONAL PASS / FAIL — one-line reason]

Baseline:
  Empirical result:  [the finding, with its table reference]
  Model mechanism:   [the channel, in words]
  Proposition:       [P_id] — [one-line statement]
  Hypothesis:        H1 — [claim about observables]

Mechanism:
  Empirical result:  [the mechanism test, with its table reference]
  Model mechanism:   [the channel]
  Proposition:       [P_id] — [one-line statement]
  Hypothesis:        H2 — [claim about observables]

Heterogeneity:
  Empirical result:  [the subgroup or interaction result]
  Model mechanism:   [the channel]
  Proposition:       [P_id] — [one-line statement]
  Hypothesis:        H3 — [claim about observables]

Deferred to scope_notes.md: [n] items
  [SN-1] [one-line title]
  [SN-2] [one-line title]

VERIFICATION STATUS
  ID     Role   Status           Indep.  Entailment      Open obl.
  [P_id] CORE   NOT VERIFIED     —       9 OK            0

  Claims with an Entailment FAIL:        [n]
  Claims with a MISSING support item:    [n]
  FAIL conditions hit and downgraded:    [n]
  Open obligations from earlier gates:   [n]
  Underived target hypotheses:           [n]  ([H labels])
  Checks not performed:                  [named]

Please choose one:
  APPROVE          — Proceed to Stage 7 (Proof Sketch)
  EDIT             — Revise the mapping; I will re-run Stage 6
  RETURN TO MODEL  — Loop back to Stage 4 (Model Primitives)
  SHOW EVIDENCE [P_n] — Print the verification record for one claim
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Log as `[HiL-5 — Empirical Companion Checkpoint] <ISO timestamp> | researcher: <choice> — <notes>`. Record the choice in `state.json` under `human_decisions.hil_5`, as in the default rendering.

### HiL-7a — Formal Verification Decision (after Stage 7 + Gate 4) — OPTIONAL MODULE ENTRY

Stage 7a never runs by default. After Stage 7 and Gate 4 complete, present this checkpoint before HiL-N1. Before the researcher answers, do NOT write Lean, run `lean_verify.py`, or choose a proposition to formalize.

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HiL-7a | Formal Verification Decision (Stage 7a — optional)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Would you like to formally verify a mathematical proposition in Lean?

Lean checks, deterministically, whether a proof of an exactly stated
proposition exists. It will not accept a proof that omits a hypothesis,
skips a case, or asserts "strictly" where only "weakly" holds.

Well suited to:
  1. comparative statics;
  2. existence or uniqueness of an optimum;
  3. parameter thresholds;
  4. concavity, convexity, monotonicity;
  5. inequalities and equilibrium conditions;
  6. welfare orderings;
  7. a "strictly" you are not sure is earned.

NOT suited to: a whole paper, or a full dynamic programme.

Lean CANNOT check that the formal statement says what your proposition
says, that the assumptions are economically reasonable, or that the
result is interesting. A formalization audit and your approval come
first, before any proof search.

Please choose:
  1. SKIP           — record NOT_ATTEMPTED and continue to Stage 7b / Stage 8.
  2. MAIN           — verify the single most important tractable proposition.
  3. SELECT <IDs>   — verify the propositions you name.

Budget (adjustable): 1 claim, 5 attempts, 120 s per Lean call, 600 s total.
Time spent awaiting your approval is not charged to that budget.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Record in `outputs/formalization_audit.md` (or a `NOT_ATTEMPTED` status file on SKIP), `logs/stage-log.md`, and `state.json → human_decisions.hil_7a`. On SKIP: log `SKIPPED BY USER`, create no Lean artifacts, and proceed to HiL-N1.

**The second checkpoint in this stage, FORMALIZATION APPROVAL, is a hard stop and is specified in `references/prompts/07a-formal-verification.md` §3.** No proof search begins before the researcher answers it, and the approval is recorded with `--approved-by "human:<name>"` and their verbatim response. An approval recorded under a non-`human:` actor caps the final status at `FORMALIZATION_REVIEW_REQUIRED`, whatever Lean reports. Do not approve on the researcher's behalf, and do not infer approval from an earlier instruction to proceed.

### HiL-N1 — Numerical Simulation Decision (after Stage 7 + Gate 4) — OPTIONAL MODULE ENTRY

Stage 7b never runs by default. After Stage 7 and Gate 4 complete, ALWAYS pause and present this checkpoint. Before the researcher answers, do NOT run code, choose parameter values, generate numerical results, or generate simulation figures.

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HiL-N1 | Numerical Simulation Decision (Stage 7b — optional)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Would you like to conduct numerical simulation and computational
illustration for the current theoretical model?

Numerical simulation can be used to:
  1. check theoretical formulas and comparative statics;
  2. illustrate equilibria, welfare functions, and relationships
     among policy variables;
  3. search for corner solutions, multiple equilibria, or potential
     counterexamples;
  4. generate simulation figures suitable for a paper.

Available simulation types (you may select more than one):
  baseline simulation / comparative statics / parameter sweep /
  regime map / counterexample search / welfare & policy figures /
  dynamic simulation (dynamic models only) / user-defined

Please choose:
  A. YES       — Run numerical simulation and generate code, results, and figures.
  B. NO        — Skip numerical simulation and proceed directly to Stage 8.
  C. PLAN ONLY — Generate a numerical simulation plan, but do not run any code.
  D. CUSTOM    — Specify the numerical tasks, variables, parameter ranges, and figures.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Record the decision in `outputs/numerical_simulation_decision.md`, `logs/stage-log.md`, and `state.json`. On NO: log `SKIPPED BY USER`, create no numerical artifacts (no code, no results, no placeholder or empty figures), and proceed directly to Stage 8.

### HiL-N2 — Simulation Plan Approval (after the Stage 7b plan is written) ★ EXECUTION HARD STOP

Reached only if HiL-N1 = YES or CUSTOM. After writing `numerical_simulation_plan.md` and `parameter_definitions.md`, pause. **No code may be executed before the researcher selects APPROVE PLAN.**

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HiL-N2 ★ EXECUTION HARD STOP | Simulation Plan Approval
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Plan summary:
  1. Propositions / mechanisms to simulate:  [list]
  2. Model-to-code mapping:                  [equation → function summary]
  3. Baseline parameter values:              [list]
  4. Parameter ranges:                       [list]
  5. Parameter source / status:              [classification per parameter]
  6. Figures to be generated:                [list with type labels]
  7. Parameter sweep:                        [YES/NO — region]
  8. Counterexample search:                  [YES/NO — strategy]
  9. Expected computational cost:            [estimate]
 10. Expected output files:                  [list]

Please choose one:
  APPROVE PLAN       — Execute the simulation as planned
  REVISE PARAMETERS  — Specify changes to baselines/ranges; I will update the plan
  REVISE FIGURES     — Specify changes to the figure list; I will update the plan
  REVISE MODEL       — The equations to implement are wrong; specify; I will revise
  CANCEL SIMULATION  — Abandon Stage 7b and proceed directly to Stage 8
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Record the approval decision in `logs/stage-log.md` and `state.json`.

### HiL-N3 — Numerical Results Review (after Stage 7b execution + Gate 4b)

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HiL-N3 | Numerical Results Review
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Gate 4b result: [PASS / CONDITIONAL PASS / CONDITIONAL PASS [MAJOR] / FAIL — one-line reason]

  1. Generated code:               [numerical_code/ file list]
  2. Baseline results:             [key numbers + epistemic label]
  3. Comparative statics:          [summary, if run]
  4. Parameter sweep:              [summary, if run]
  5. Corner solutions found:       [list or "none"]
  6. Counterexamples found:        [list or "none" — with affected propositions]
  7. PNG figures:                  [paths]
  8. PDF figures:                  [paths]
  9. Recommended for main text:    [figures]
 10. Recommended for Appendix:     [figures]
 11. NOT suitable for manuscript:  [results/figures + why]
 12. Propositions needing revision: [list or "none"]

VERIFICATION STATUS (numerical)
  ID     Role   Status                  Indep.  Usable grid  Regimes tested  Open obl.
  [P_n]  CORE   NUMERICALLY SUPPORTED   I1      0.86         6 of 6          0
  [P_m]  CORE   NOT VERIFIED            I3      0.049        3 of 6          2

  Epistemic label per result:            [label per claim]
  Constraint-status agreement:           [points compared, disagreements]
  Grid exclusions not derived from model: [n]
  FAIL conditions hit and downgraded:    [n]
  Checks not performed:                  [named, e.g. "cross-validation against a
                                         second solver (not performed)"]

Please choose one or more:
  ACCEPT RESULTS          — Accept and proceed to Stage 8 (with numerical handoff)
  REVISE PARAMETERS       — Requires a WRITTEN JUSTIFICATION (post-results change);
                            logged in the parameter change log, then re-run
  REVISE CODE             — Specify the fix; I will re-run and re-gate
  REVISE MODEL            — Loop back to the theory artifacts; specify
  WEAKEN PROPOSITION [P_n] — Narrow the claim in light of the numerics
  SPLIT INTO REGIMES [P_n] — Replace one claim with per-regime claims
  DROP PROPOSITION [P_n]  — Remove the proposition
  USE FIGURES IN MANUSCRIPT — Authorize figures for Stage 10 (required for ANY
                            numerical content to enter the manuscript). Default
                            scope: 1–2 demonstration figures in the main text
                            (the headline mechanism/welfare figure plus at most
                            one sweep/regime figure); remaining figures stay in
                            the workspace or Appendix.
  APPENDIX ONLY           — Authorize figures for the Appendix only
  DO NOT USE RESULTS      — Keep results in the workspace; exclude from manuscript
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Record every selection in `logs/stage-log.md` and `state.json` (`numerical_simulation.results_review`).

### HiL-6 — Counterexample Resolution (after Stage 8)

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HiL-6 | Counterexample Resolution
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Counterexamples found:
  [CE_1] Breaks [P_n] when [condition] — Severity: [HIGH/MED/LOW]
  [CE_2] ...

Settings a proof uses and its claim does not state (no counterexample found):
  [P_n] — [setting] — I suggest: [state it in the claim / leave it, because …]

VERIFICATION STATUS
  ID     Role   Status           Indep.  Entailment    Search            Open obl.
  [P_n]  CORE   INVALID          I1      1 FAIL (L3)   FOUND             1
  [P_m]  CORE   NOT VERIFIED     I1      9 OK          NONE FOUND        0
  [P_k]  CORE   NOT VERIFIED     —       9 OK          NOT PERFORMED     0

  CORE claims with SEARCH NOT PERFORMED: [n]  ([IDs]) — each capped below VERIFIED
  Claims at INVALID:                     [n]  ([IDs]) — HARD STOP applies
  Open obligations:                      [n]  ([n] blocking the manuscript)
  FAIL conditions hit and downgraded:    [n]
  Checks not performed:                  [named]

For each result-breaking counterexample, decide:
  MODIFY ASSUMPTION [A_n] — Narrow the scope to rule it out
  WEAKEN CLAIM [P_n]      — Reduce the claim to avoid the broken case
  ACCEPT AS BOUNDARY      — Document as a boundary condition and proceed
  DISCARD [P_n]           — Remove this proposition from the paper
  STATE SETTING [P_n]     — Write a listed setting into the claim (a revised claim)
  SHOW EVIDENCE [P_n]     — Print the verification record, the search instance,
                            and any derivation for one claim

[Researcher specifies decisions per counterexample]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

**Every resolution chosen here produces a revised claim, and a revised claim is a new claim.** State plainly at this checkpoint that `MODIFY ASSUMPTION`, `WEAKEN CLAIM` and a split each create a new ID at `NOT VERIFIED`, that nothing verified about the old text carries forward, and that **Gate 4R runs immediately after this checkpoint** on exactly those claims. The researcher is choosing a resolution and a re-check, so the cost is visible before the choice. Claims whose text did not change then go through the Gate 4 status pass, which weighs the search just done.
