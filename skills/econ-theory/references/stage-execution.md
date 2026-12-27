## Stage Execution Instructions

For each stage:
1. Print a stage banner: `[STAGE N/10] Stage Name`
2. Read the stage prompt file listed below
3. Read all specified input files
4. Execute the stage — generate output following the prompt's template
5. Write output to `outputs/<filename>.md`
6. Append a structured entry to `logs/stage-log.md`:
   `[STAGE N — Stage Name] <ISO timestamp> | completed`
7. Update `state.json`: set `current_stage`, append to `completed_stages`, update `last_checkpoint`. Fields: `references/state-fields.md`
7b. If the stage writes claim-level fields (Stages 6, 7, 7b, 8), update `verification_record.json` per `references/prompts/verification-record.md`. Stage 6 creates the entries; later stages amend them. A stage never raises a claim's `proof_status`.

8. If a gate follows: **first** read every OPEN obligation in `verification_record.json → unresolved_issues` for the claims in scope and record each as `DISCHARGED` with an evidence path or `STILL OPEN`. Then read the gate prompt file, evaluate the output, write the gate result to the matching file under `gates/` (see `references/workspace-layout.md` for exact filenames), and write `proof_status`, `entailment_ledger`, `support_checklist` and `gate_decision` back to `verification_record.json`.
   Then append to `logs/stage-log.md`, where `<id>` is the gate id (1, 1b, 2b, 2c, 2, 3, 4, 4b, 4R, 5, 6, or EC):
   - On pass: `[GATE <id> — Gate Name] <ISO timestamp> | PASS`
   - On fail: `[GATE <id> — Gate Name] <ISO timestamp> | FAIL [SEVERITY] — <one-line reason>`
   After the researcher decides, append the decision:
   - `[GATE <id> — Gate Name] <ISO timestamp> | researcher: LOOP BACK TO STAGE X`
   - `[GATE <id> — Gate Name] <ISO timestamp> | researcher: PROCEED WITH CAVEAT — <note or "no note">`
9. If a HiL follows: present the checkpoint and wait for researcher input. After receiving the response,
   append to `logs/stage-log.md`:
   `[HiL-N — Checkpoint Name] <ISO timestamp> | researcher: <choice> — <notes or "no notes">`
   Also record the decision in `state.json` under `human_decisions`.

**What the mode controls.** In `empirical-companion` mode:

- Stage 0-EC (Empirical Scope Lock) runs after Stage 0.
- Gate EC (Empirical–Theory Alignment) runs after Stage 6 and Gate 3.
- HiL-5 is presented as the EMPIRICAL COMPANION CHECKPOINT.
- Four extra artifacts are produced (`empirical_scope.md`, `minimality_check.md`, `empirical_theory_map.md`, `scope_notes.md`).
- Each stage prompt's "Empirical-Companion Mode Addendum" section applies.

Read `references/prompts/mode-empirical-companion.md` in full at Stage 0 when this mode is active. In `theory-development` mode, every EC-mode instruction in `SKILL.md`, in the files under `references/` and in the stage prompts is ignored, and behavior is exactly as it was before the mode system existed.

### Stage 0 — Intake
- Prompt: `references/prompts/00-intake.md`
- Output: `outputs/research_intake.md`
- Inputs: `initial_context/hypothesis.md`
- Gate: none | HiL: none → proceed immediately to Stage 1 (in `empirical-companion` mode, to Stage 0-EC)

### Stage 0-EC — Empirical Scope Lock (`empirical-companion` mode only)
- Prompt: `references/prompts/ec-00-empirical-scope-lock.md`
- Output: `outputs/empirical_scope.md`
- Inputs: `initial_context/hypothesis.md`, `outputs/research_intake.md`
- Gate: none | HiL: none → proceed to Stage 1
- Runs only when `state.json → mode == "empirical-companion"`. Skip it entirely in `theory-development` mode.

**Purpose:** fix in writing what the theory section has to account for, before any modeling begins. The eight fields are: empirical question, baseline result, proposed mechanism, mechanism test, heterogeneity results, key hypotheses to rationalize, preferred theoretical tradition, and scope exclusions. Fields 1, 2, and 6 are required to lock the scope.

**Questions:** this stage may ask the researcher **at most three questions, bundled into one message**, and only for required fields that are missing. Do not ask one at a time, and do not ask about fields 7 or 8 (absent means "no preference" / "no exclusions"). Everything derivable from the brief is derived before asking.

**Scope status** is `LOCKED` or `REVISE`. A locked scope is the contract for the rest of the run: later stages work inside it, and any change to it is written back into `empirical_scope.md` with the stage that requested it and the researcher's decision.

Record in `state.json` → `empirical_companion`: `scope_status`, `scope_locked`, `target_hypotheses`, `excluded_extensions`.
Log: `[STAGE 0-EC — Empirical Scope Lock] <ISO timestamp> | completed — scope <LOCKED|REVISE>, <n> target hypotheses`

### Stage 1 — Puzzle Refinement
- Prompt: `references/prompts/01-puzzle-refinement.md`
- Output: `outputs/research_puzzle.md`
- Inputs: `outputs/research_intake.md`
- Gate: none | HiL: **HiL-1**
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it. Additional input: `outputs/empirical_scope.md`.

### Stage 2 — Literature Positioning
- Prompt: `references/prompts/02-literature-positioning.md`
- Output: `outputs/literature_positioning.md`
- Inputs: `outputs/research_puzzle.md`
- Gate: **Gate 1** | HiL: none → proceed to Stage 2a
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it.

**⚠️ MANDATORY: Web-verify every citation before writing it to `literature_positioning.md`.**
For each paper identified in Stage 2, use WebSearch or WebFetch to confirm:
1. Author(s) and year are correct
2. Title is the actual published title (not a plausible-sounding variant)
3. Journal name, volume, issue, and page numbers are correct
4. The paper actually exists (search `"author year title site:scholar.google.com"` or similar)

Mark each citation as one of:
- **VERIFIED** — confirmed via web search (include the URL or source)
- **UNVERIFIED** — could not confirm; flag explicitly and DO NOT include in any manuscript bibliography

LLMs hallucinate plausible-sounding but nonexistent papers, especially for applied/empirical China literature. A citation that looks real is not the same as a citation that is real. Never include a citation in any output without web verification.

### Stage 2a — Empirical Reality Check / Institutional Context Check
- Prompt: `references/prompts/02a-empirical-reality-check.md`
- Output: `outputs/empirical_reality_check.md`
- Inputs: `outputs/research_puzzle.md`, `outputs/literature_positioning.md`
- Gate: **Gate 1b** (Reality Fit Gate — defined inside `references/prompts/02a-empirical-reality-check.md`) | HiL: **HiL-2**

**Purpose:** Before committing to a model structure, verify that the real-world context described by the researcher matches the factual requirements of the proposed model family. Use web search to check market concentration data, institutional rules, and evidence for claimed group or regional differences. This stage does NOT build a model — it only checks that the model's implicit factual assumptions are not contradicted by publicly available evidence.

**Gate 1b verdict logic:**
- **PASS**: All key factual assumptions SUPPORTED or WEAKLY SUPPORTED → proceed to HiL-2.
- **CONDITIONAL PASS (REFRAME)**: 1–2 assumptions UNSUPPORTED but not POTENTIALLY FALSE → proceed with a caveat: the paper must describe the setting as stylized, not claim to describe a specific real market. Document the reframing in `empirical_reality_check.md`.
- **FAIL (REROUTE — Stage 1)**: Any assumption POTENTIALLY FALSE, or 3+ UNSUPPORTED → stop; researcher must restate the puzzle with a corrected or explicitly hypothetical setting.
- **FAIL (REROUTE — Stage 3b)**: The proposed canonical model family is inconsistent with verified market structure → redirect Stage 3b to a different model family.

**⚠️ If Gate 1b fails, do NOT proceed to Stage 3.** Present the gate failure in the standard format and wait for the researcher to decide: loop back to Stage 1, commit to a hypothetical/stylized framing, or redirect to an alternative model family.

### Stage 3 — Theory Persona Council
- Prompt: `references/prompts/03-persona-council.md`
- Output: `outputs/persona_council.md`
- Inputs: `outputs/research_puzzle.md`, `outputs/literature_positioning.md`, `outputs/empirical_reality_check.md`
- Council format: 5 personas, 2-round council — independent assessment (Round 1) followed by cross-review and synthesis (Round 2)
- Gate: none | HiL: **HiL-3**
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it.

### Stage 3b — Canonical Model Matching
- Prompt: `references/prompts/03b-canonical-model-match.md`
- Output: `outputs/canonical_model_match.md`
- Inputs: `outputs/research_puzzle.md`, `outputs/literature_positioning.md`, `outputs/persona_council.md`, `references/model_library/` (all files)
- Gate: **Gate 2b** (Canonical Fit) then **Gate 2c** (Theory Lineage) — run both sequentially | HiL: none → proceed to Stage 4
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it. Strictness is unchanged; the addendum adds an assessment of the researcher's stated model-family preference.
- Note: if the research involves human capital, labor, automation, or AI-labor topics, the prompt explicitly requires checking `references/model_library/human_capital_and_labor/`
- Note: if the research involves market structure, pricing, platforms, or entry/competition topics, check `references/model_library/io/`
- Note: if the research involves trade patterns, trade liberalization, exporter behavior, or gains from trade, check `references/model_library/comparative-advantage-ricardian.md`, `references/model_library/heckscher-ohlin.md`, `references/model_library/new-trade-theory-krugman.md`, `references/model_library/melitz-firm-heterogeneity.md`
- Note: if the research involves regional/spatial dynamics, internal migration, regional convergence, local labor market adjustment, or the dynamic effects of trade shocks across regions, check `references/model_library/dynamic-spatial-general-equilibrium.md` and `references/model_library/trade-labor-dynamics-china-shock.md`
- Note: if the research involves admission cutoffs, threshold scores, exam ranks, school choice, or any centrally rationed assignment, check `references/model_library/matching-with-cutoffs.md` in addition to `references/model_library/matching-models.md`
- Note: if the research involves job risk, workplace violence, hours, or any non-wage job attribute, check `references/model_library/human_capital_and_labor/compensating-differentials.md`; if wages in the setting are administratively set, that file's regulated-wage extension is the relevant part
- Note: if the research involves entry into an occupation with a multi-year training pipeline (medicine, law, engineering, licensed trades), check `references/model_library/human_capital_and_labor/cobweb-supply-lags.md` for the training-lag dynamics before treating an entry decline as a permanent repricing

### Stage 4 — Model Primitives
- Prompt: `references/prompts/04-model-primitives.md`
- Output: `outputs/model_primitives.md`
- Inputs: `outputs/research_puzzle.md`, `outputs/persona_council.md`, **`outputs/canonical_model_match.md`** (NEW — must use the handoff block)
- Gate: **Gate 2** | HiL: **HiL-4 ★ HARD STOP**
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it. It enables the Minimal Model Principle and requires two extra outputs: `outputs/minimality_check.md` and the draft of `outputs/empirical_theory_map.md` (see `references/prompts/ec-empirical-theory-map.md`).
- Note: Stage 4 must explicitly adopt the "Inherit from the canonical model" elements listed in `canonical_model_match.md`; any deviation must be noted and justified

### Stage 5 — Assumption Audit
- Prompt: `references/prompts/05-assumption-audit.md`
- Output: `outputs/assumption_audit.md`
- Inputs: `outputs/model_primitives.md`
- Gate: none | HiL: none → proceed to Stage 6
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it. It adds the `ADDED-FOR-TARGET` tag and the no-assumption-laundering rule.

### Stage 6 — Proposition Generator
- Prompt: `references/prompts/06-proposition-generator.md`
- Output: `outputs/candidate_propositions.md`
- Inputs: `outputs/model_primitives.md`, `outputs/assumption_audit.md`
- Gate: **Gate 3** | HiL: **HiL-5**
- **Initializes `verification_record.json`** from `assets/templates/verification_record.json`: one entry per labelled statement, each at `proof_status: "NOT VERIFIED"`, with `role`, `tier`, `depends_on`, `source_files`, and the `assumptions` ledger (`declared`, `used`, `required_for_strength`, `undeclared_but_used`, `declared_but_unused`). See `references/prompts/verification-record.md`. `required_for_strength` is where a strict claim's real requirements are recorded, so fill it from the claim's own wording rather than from the assumption list.
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it. It relaxes the required proposition types to one per target hypothesis, defers the rest to `outputs/scope_notes.md`, and completes `outputs/empirical_theory_map.md`. **Gate EC runs after Gate 3 and before HiL-5** (`references/prompts/gate-ec-empirical-alignment.md`).
- ⚠️ Citations in the "Connection to Prior Literature" sections must be reused from the VERIFIED entries in `literature_positioning.md`. Any NEW citation introduced here requires its own web verification (same rule as Stage 2) before it is written to the file.

### Stage 7 — Proof Sketch
- Prompt: `references/prompts/07-proof-sketch.md`
- Output: `outputs/proof_sketches.md`
- Inputs: `outputs/candidate_propositions.md`, `outputs/model_primitives.md`, `outputs/assumption_audit.md`
- Gate: **Gate 4** | HiL: **HiL-7a** (Formal Verification Decision — always presented; Stage 7a runs only on explicit user opt-in), then **HiL-N1** (Numerical Simulation Decision — always presented; Stage 7b runs only on explicit user opt-in)
- Where this stage re-derives a load-bearing relation, write the working to `verification/derivations/<claim_id>.md` and record the path in `verification_record.json → independent_derivation`. A match/no-match table is not evidence; the derivation file holds the working so a third party can audit it.
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it. It requires a per-hypothesis derivability verdict and the `TARGET HYPOTHESIS NOT DERIVED` block where a target cannot be established. Gate 4 gains check EC-D.

### Stage 7a — Formal Verification in Lean (OPTIONAL — USER-CONTROLLED)
- Prompt: `references/prompts/07a-formal-verification.md` — **read it in full before writing any Lean**
- Outputs: `outputs/formalization_audit.md` and `outputs/lean_verification_report.md`; Lean sources under `lean_proofs/`; machine state under `verification/lean/`
- Inputs: `outputs/model_primitives.md`, `outputs/assumption_audit.md`, `outputs/candidate_propositions.md`, `outputs/proof_sketches.md`
- Gate: none of its own. Its status is **evidence** for Gate 4, Gate 4R and Gate 6 | HiL: **HiL-7a** (entry decision), **FORMALIZATION APPROVAL** (★ hard stop before any proof search)
- **⚠️ This stage NEVER runs by default.** Branching:

```
Stage 7 + Gate 4 complete
  → present HiL-7a
      SKIP    → `lean_verify.py skip --workspace <W> --declined-by "human:<name>"`
                writes NOT_ATTEMPTED → log → HiL-N1 (Stage 7b decision)
      MAIN    → select the single most important tractable proposition
      SELECT  → the researcher names the propositions
  → run `lean_verify.py env-check` ONCE
      ENVIRONMENT_UNAVAILABLE → record the status, report the remedy, go to HiL-N1.
                                Do NOT attempt proof repair.
  → Stage 7a.1 formalize → `lean_verify.py init`
  → Stage 7a.2 write outputs/formalization_audit.md
  → FORMALIZATION APPROVAL ★ HARD STOP
      APPROVE               → `lean_verify.py lock --approved-by "human:<name>"`
      REVISE FORMALIZATION  → amend the Lean statements, re-present
      SKIP LEAN VERIFICATION→ NOT_ATTEMPTED → HiL-N1
  → Stage 7a.3 bounded search: `lean_verify.py attempt` per attempt, Mathlib-first
      budget exhausted / no progress → VERIFICATION INCOMPLETE → stop, do not restart
  → Stage 7a.4 `lean_verify.py audit`  ← this command assigns the status
  → write outputs/lean_verification_report.md → HiL-N1
```

- **Every Lean invocation goes through `scripts/lean_verification/runner/lean_verify.py`.** It persists the attempt counter before spawning the compiler, so the budget survives an agent restart. Calling `lean` or `lake` directly bypasses the budget and is blocked by `scripts/hooks/guard-lean.sh`.
- **Compilation success is not evidence.** Lean exits 0 on a file whose theorems rest on `sorry`. The status comes from `lean_verify.py audit`, which checks elaboration, the statement lock, the type lock, the axiom closure, a source scan, and the human gate. Never report a verdict from an exit code or from your own reading of the proof.
- **A Lean `VERIFIED` does not by itself raise a claim's `proof_status`.** Only a gate assigns status, per `references/prompts/verification-record.md`. Stage 7a is strong evidence for the Entailment Ledger, especially L3 (strictness), L4 (sign arithmetic), L6 (local to global) and L8 (corner coverage).
- **If the formalization needs an assumption the proposition lacks, loop back to Stage 5 and Stage 6.** Do not add it in Lean. The revised claim is a new claim at `NOT VERIFIED`.
- Write a `lean_verification` block into `verification_record.json`; schema in `references/prompts/verification-record.md`.
- Log: `[HiL-7a — Formal Verification Decision] <ts> | researcher: <SKIP/MAIN/SELECT> — <notes>`, `[STAGE 7a — FORMALIZATION APPROVAL] <ts> | researcher: <choice> — <notes>`, `[STAGE 7a — Lean Verification] <ts> | <status> — <claim ids>`.
- **EC mode:** prefer the claim mapped to a core empirical hypothesis in `empirical_theory_map.md`. Do not widen the theoretical model to ease formalization, and do not lower the proof standard to agree with an empirical result.

### Stage 7b — Numerical Simulation and Computational Illustration (OPTIONAL — USER-CONTROLLED)
- Prompt: `references/prompts/07b-numerical-simulation.md`
- Outputs: `outputs/numerical_simulation_decision.md` (always, once HiL-N1 is answered); `outputs/numerical_simulation_plan.md` + `outputs/parameter_definitions.md` (PLAN ONLY / CUSTOM / YES); `outputs/numerical_code/`, `outputs/numerical_results/`, `outputs/numerical_figures/`, `outputs/numerical_simulation_report.md` (only after HiL-N2 APPROVE PLAN)
- Inputs: `outputs/candidate_propositions.md`, `outputs/proof_sketches.md`, `outputs/model_primitives.md`, `outputs/assumption_audit.md`
- Gate: **Gate 4b** (only if code ran) | HiL: **HiL-N1** (entry decision), **HiL-N2** (★ execution hard stop), **HiL-N3** (results review)
- **⚠️ Read `references/prompts/proof-code-independence.md` in full before writing any code.** Before implementation, derive an optimality system per optimization problem **and per model variant** into `verification/numerical/<variant>_optimality.md`, including the binding condition for every constraint and every feasibility bound. A variant's binding condition may never be inherited from another variant. Record `independence_grade`, `shared_from_author`, the regime matrix, and the grid honesty block in `verification_record.json`.
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it. It narrows the HiL-N1 *recommendation* to three triggers. The user-control rule is unchanged.

**⚠️ This stage NEVER runs by default.** The pipeline must not decide on its own whether to simulate. Full branching logic:

```
Stage 7 + Gate 4 complete
  → present HiL-N1 (ask the user whether to run numerical simulation)
      NO        → write numerical_simulation_decision.md
                  → log: [STAGE 7b — Numerical Simulation] <ts> | SKIPPED BY USER
                  → create NO other numerical artifacts (no code, no results,
                    no placeholder or empty figures) → Stage 8
      PLAN ONLY → write decision record + numerical_simulation_plan.md
                  → execute NO code; claim NO numerical results
                  → pause and wait for further user confirmation
      CUSTOM    → collect user specifications (propositions, variables, baselines,
                  ranges, axes, simulation types, figure formats, counterexample
                  search) → write plan + parameter_definitions.md → HiL-N2
      YES       → write plan + parameter_definitions.md → HiL-N2
  → HiL-N2: APPROVE PLAN required before ANY code execution
      (REVISE PARAMETERS / FIGURES / MODEL → update plan, re-present HiL-N2;
       CANCEL SIMULATION → log and proceed to Stage 8)
  → generate code → run simulation → save machine-readable CSV results
  → generate PNG and PDF figures
  → Gate 4b (Numerical Integrity Gate) → gates/gate-04b-numerical-integrity.md
  → HiL-N3 (human review of numerical results)
  → Stage 8 (with the numerical handoff block from numerical_simulation_report.md)
```

Log every decision: `[HiL-N1 — Numerical Simulation Decision] <ts> | researcher: <YES/NO/PLAN ONLY/CUSTOM> — <notes>`, `[HiL-N2 — Simulation Plan Approval] <ts> | researcher: <choice> — <notes>`, `[GATE 4b — Numerical Integrity Gate] <ts> | <verdict> — <reason>`, `[HiL-N3 — Numerical Results Review] <ts> | researcher: <choices> — <notes>`.

**⚠️ Counterexample blocking rule:** if Gate 4b records a counterexample to a core proposition, the original unmodified proposition is BLOCKED from Stage 10 (`state.json` → `numerical_simulation.blocked_propositions`) until Stage 8 + HiL-6 resolve it and the proposition text is revised.

### Stage 8 — Counterexample Finder
- Prompt: `references/prompts/08-counterexample-finder.md`
- Output: `outputs/counterexamples_and_edge_cases.md`
- Inputs: `outputs/candidate_propositions.md`, `outputs/proof_sketches.md`, `outputs/assumption_audit.md`; **plus, if Stage 7b ran:** `outputs/numerical_simulation_report.md` (the "Handoff to Stage 8" block) and `outputs/numerical_results/`
- Gate: **Gate 4R** (after HiL-6, on revised claims only), then the **Gate 4 status pass** (every other claim) | HiL: **HiL-6**
- Write one `counterexample_tests` entry per claim to `verification_record.json`, each `COUNTEREXAMPLE FOUND` (with the instance and a check that every stated hypothesis holds at it), `NO COUNTEREXAMPLE FOUND` (with the search space stated), or `SEARCH NOT PERFORMED` (with a reason). A skipped search is recorded rather than omitted. Direct the attempts at whatever the Entailment Ledger flagged: an L3 `FAIL` means construct the equality configuration; an L5 `FAIL` means set the factor to zero; a `MISSING` S1 means place a zero-density interval at the threshold; a `MISSING` S2 means insert a gap in the support.
- **⚠️ Every CORE claim gets one executable search attempt**, numeric (a script under `verification/counterexamples/<claim_id>.py` that instantiates the model, evaluates every stated hypothesis at the instance, and evaluates the conclusion) or symbolic (a written construction with the same three parts). Prose reasoning about whether a counterexample might exist does not satisfy it. The attempt is aimed at the flag the ledger raised, per the mapping table in the prompt file. `SEARCH NOT PERFORMED` on a CORE claim is a permitted and recorded outcome, and it caps that claim at `CONDITIONALLY VALID` at every later gate.
- **Every claim, whatever its role, is also tested in the settings its text leaves open** (number of agents or periods, exit, ties and the like): `references/prompts/08-counterexample-finder.md → Settings the claim leaves unstated`. Each such test is a further `counterexample_tests` entry.
- Verification code written here may not import from `outputs/numerical_code/`; see `references/prompts/proof-code-independence.md`.
- **⚠️ A claim this stage rewrites is a new claim.** Set a new ID, status `NOT VERIFIED`, and a fresh `claim_text_sha256`. A split proposition yields one claim per regime. The old claim keeps its own status and stops being used. A rewritten claim carries no verification forward from the text it replaced, and nothing between here and the manuscript re-checks it, so state its evidence gap plainly at HiL-6.
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it. The full adversarial battery still runs; findings inside the declared empirical domain are gate-failing, findings outside it go to `outputs/scope_notes.md`.
- Note: Stage 7b does not replace this stage. If numerical counterexamples or suspicious regions were handed off, Stage 8 must diagnose each one (coding error / numerical optimization error / parameter issue / assumption failure / claim failure / proposition-domain issue) and recommend the proposition's fate (retain / weaken / restrict to functional-form class / split into regimes / relabel as illustrative / drop)

### Gate 4R — Revision Re-gate (after HiL-6, before Stage 9)
- Prompt: `references/prompts/gate-04r-revision-regate.md`
- Output: `gates/gate-04r-revision-regate.md`
- Runs on revised claims only: every claim whose `claim_text_sha256` changed since its last gate decision, every claim created by a HiL-6 or HiL-N3 resolution, and every claim depending on one of those
- With an empty scope list, record `NOT RUN — no revised claims` and continue. Do not re-check claims whose text is unchanged, except those that item 4 of the gate's scope list brings in.
- Verdict is PASS or FAIL. On FAIL the loopback is Stage 8 (the resolution was wrong) or Stage 6 (the claim needs restating from the model)
- Record the verdict in `state.json → gate_results.gate_4r` and the per-claim statuses in `verification_record.json`

### Gate 4 Status Pass (after HiL-6 and Gate 4R, before Stage 9)
- Rules: `references/prompts/gate-04-proof-integrity.md → After Stage 8: Status Pass`
- Output: a `## Status pass after Stage 8` section added to `gates/gate-04-proof-integrity.md`, and the statuses in `verification_record.json`
- Why: Gate 4 ran before the counterexample search that `VERIFIED` requires, so without this pass an unchanged claim would stay at `NOT VERIFIED` however complete its evidence now is
- Log: `[GATE 4 — Status Pass] <ts> | <P_id: status>, …`. This line is the only record that the pass ran; `gate_results.gate_4` keeps its verdict. A return to HiL-6 or an earlier step voids the line

### Stage 9 — Economic Interpretation
- Prompt: `references/prompts/09-economic-interpretation.md`
- Output: `outputs/economic_interpretation.md`
- Inputs: `outputs/candidate_propositions.md`, `outputs/proof_sketches.md`, `outputs/counterexamples_and_edge_cases.md`, `outputs/model_primitives.md`
- Entry condition: **Gate 4R is not FAIL**, and the log has a current `[GATE 4 — Status Pass]` line. A claim still at `INVALID` stops the pipeline here under `SKILL.md → Two additional HARD STOPs`
- Gate: **Gate 5** | HiL: none → proceed to Stage 10
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it.
- ⚠️ Same citation rule as Stage 6: only VERIFIED citations (from `literature_positioning.md` or freshly web-verified in this session) may appear in `economic_interpretation.md`.

### Stage 10 — Manuscript Skeleton
- Prompt: `references/prompts/10-manuscript-skeleton.md`
- Output: `outputs/manuscript_skeleton.md`
- Inputs: ALL prior outputs in `outputs/`
- Gate: **Gate 6** (Mathematical Review — runs during the Completion sequence, after `manuscript.tex` is written and before pdflatex; see `references/completion.md` step 3c) | HiL: none → **PIPELINE COMPLETE**
- **EC mode:** also read the "Empirical-Companion Mode Addendum" at the end of the prompt file, and apply it. It produces an applied-paper Conceptual Framework section (3.1 Economic Environment / 3.2 Model / 3.3 Predictions) with hypotheses generated from `outputs/empirical_theory_map.md`.

**⚠️ Numerical content inclusion rule (applies to the skeleton, `manuscript.tex`, and the PDF).** Numerical results or figures from Stage 7b may enter the manuscript ONLY if the researcher explicitly selected `USE FIGURES IN MANUSCRIPT` (or `APPENDIX ONLY`, for the Appendix) at HiL-N3, AND all of:
1. code and parameters are saved under `numerical_code/` and `parameter_definitions.md`;
2. Gate 4b is not FAIL (CONDITIONAL PASS conditions resolved);
3. every included figure is fully reproducible from the scripts;
4. every included figure exists in the requested formats (both PNG and PDF by default — use the PDF in LaTeX, keep the PNG for README/slides);
5. every caption identifies the content as exactly one of: analytical result / numerical example / simulation result / computational illustration / parameter sweep / empirical calibration / counterexample;
6. relevant limitations are stated;
7. any detected counterexample is disclosed in the main text or Appendix.

Prohibited manuscript language for numerical content: "we prove" for a numerical result; "generally" for a finite parameter grid; "robust" for a single baseline example; "calibrated" for illustrative parameter values; "causal" for a purely theoretical simulation; "unique" unless numerical AND analytical evidence both justify it.

Any proposition listed in `state.json` → `numerical_simulation.blocked_propositions` must NOT appear in the manuscript in its original form — only the Stage-8/HiL-6-revised version may enter.

**⚠️ Claim status inclusion rule (applies to the skeleton, `manuscript.tex`, and the PDF).** Read `verification_record.json` and honour these three rules, which are checked again at the hard stop in `references/completion.md` step 1b:

1. A claim at `VERIFIED` or `CONDITIONALLY VALID` may appear in a `proposition`, `lemma`, `theorem`, or `corollary` environment. A `CONDITIONALLY VALID` claim appears with its `conditions` stated in the statement itself.
2. A claim at `NOT VERIFIED` may appear only as a labelled conjecture, in a `remark` or in running prose, under the word "conjecture". It may not sit in a theorem-like environment, and no `VERIFIED` or `CONDITIONALLY VALID` claim may depend on it.
3. A claim at `INVALID` may not appear.

A `NUMERICALLY SUPPORTED` label accompanies its claim wherever that claim appears, together with the grid and the usability ratio. This rule is the reason an exploratory conjecture need not be deleted: it survives, marked, and nothing provable is allowed to rest on it.

**Demonstration-figure default:** when the researcher authorizes `USE FIGURES IN MANUSCRIPT`, include **1–2 demonstration figures** in the main text — the headline mechanism/welfare figure, plus at most one parameter-sweep or regime-map figure — in a short "Numerical Illustration" subsection near the results they illustrate. Embed the PDF versions via `graphicx`; each caption must carry the type label, the baseline parameter values, a "not a proof" qualifier where applicable, and a pointer to the reproducing scripts (`numerical_code/`). All other figures remain in the workspace (or Appendix if authorized).
