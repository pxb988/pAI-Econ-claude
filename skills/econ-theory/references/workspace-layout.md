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
        └── stage-log.md                         # Running progress log
```
